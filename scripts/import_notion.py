#!/usr/bin/env python3
"""Import Notion Markdown/ZIP exports as Hugo leaf bundles."""

import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import uuid
import zipfile
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import unquote, urlsplit

from bloglib import (
    BlogError,
    ImageRef,
    clean_notion_stem,
    image_refs,
    image_signature_ok,
    is_external_target,
    mask_markdown,
    parse_front_matter,
    read_utf8,
    slugify,
)


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONTENT = ROOT / "content" / "posts"
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".avif"}
MAX_ZIP_FILES = 10000
MAX_ZIP_BYTES = 500 * 1024 * 1024
_H1_RE = re.compile(r"^#\s+(.+?)(?:\s+#+)?\s*$")


@dataclass
class Bundle:
    source: Path
    slug: str
    target: Path
    index_text: str
    images: Dict[str, Path]
    warnings: List[str]


def _today_iso() -> str:
    # Keep an explicit UTC offset so Hugo never interprets today as UTC midnight
    # and temporarily hides the post as a future-dated article.
    return datetime.now().astimezone().replace(microsecond=0).isoformat()


def _validate_date(value: str) -> str:
    value = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        try:
            datetime.strptime(value, "%Y-%m-%d")
            return value
        except ValueError as exc:
            raise BlogError("日期无效：{}".format(value)) from exc
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise BlogError("日期必须为 YYYY-MM-DD 或 ISO 8601：{}".format(value)) from exc
    return value


def _extract_zip_safely(archive: Path, destination: Path) -> None:
    try:
        zipped = zipfile.ZipFile(str(archive))
    except (OSError, zipfile.BadZipFile) as exc:
        raise BlogError("无法读取 ZIP '{}'：{}".format(archive, exc)) from exc

    with zipped:
        members = zipped.infolist()
        if len(members) > MAX_ZIP_FILES:
            raise BlogError("ZIP 文件数量过多（上限 {}）".format(MAX_ZIP_FILES))
        declared_size = sum(member.file_size for member in members)
        if declared_size > MAX_ZIP_BYTES:
            raise BlogError("ZIP 解压后大小超过 500 MiB")

        for member in members:
            raw_name = member.filename.replace("\\", "/")
            posix_path = PurePosixPath(raw_name)
            if (
                posix_path.is_absolute()
                or ".." in posix_path.parts
                or ":" in raw_name
                or not raw_name
            ):
                raise BlogError("ZIP 含有不安全路径：{}".format(member.filename))
            mode = (member.external_attr >> 16) & 0o170000
            if mode == stat.S_IFLNK:
                raise BlogError("ZIP 不允许包含符号链接：{}".format(member.filename))
            destination_path = destination / Path(*posix_path.parts)
            resolved_parent = destination_path.parent.resolve()
            if destination.resolve() not in (resolved_parent, *resolved_parent.parents):
                raise BlogError("ZIP 含有越界路径：{}".format(member.filename))
            if member.is_dir():
                destination_path.mkdir(parents=True, exist_ok=True)
                continue
            destination_path.parent.mkdir(parents=True, exist_ok=True)
            try:
                with zipped.open(member) as source_file, destination_path.open("wb") as target_file:
                    shutil.copyfileobj(source_file, target_file)
            except (OSError, zipfile.BadZipFile) as exc:
                raise BlogError("解压 '{}' 失败：{}".format(member.filename, exc)) from exc


def _markdown_files(base: Path) -> List[Path]:
    files = []
    for path in sorted(base.rglob("*.md")):
        relative_parts = path.relative_to(base).parts
        if any(part.startswith(".") or part in ("__MACOSX", "_processed") for part in relative_parts):
            continue
        files.append(path)
    return files


def _plain_heading(value: str) -> str:
    value = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", value)
    value = re.sub(r"[*_`~]", "", value)
    return value.strip()


def _extract_title(body: str, fallback: str, declared_title: str) -> Tuple[str, str]:
    lines = body.splitlines(keepends=True)
    first_content = 0
    while first_content < len(lines) and not lines[first_content].strip():
        first_content += 1
    heading_title = None
    if first_content < len(lines):
        match = _H1_RE.match(lines[first_content].rstrip("\r\n"))
        if match:
            heading_title = _plain_heading(match.group(1))

    if declared_title:
        title = declared_title.strip()
        if heading_title and heading_title == title:
            del lines[first_content]
        return title, "".join(lines).lstrip("\r\n")
    if heading_title:
        del lines[first_content]
        return heading_title, "".join(lines).lstrip("\r\n")
    return clean_notion_stem(fallback) or "Untitled", body.lstrip("\r\n")


def _string_list(value: object) -> List[str]:
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    if isinstance(value, str) and value.strip():
        return [item.strip() for item in value.split(",") if item.strip()]
    return []


_NOTION_PROPERTY_RE = re.compile(r"^([A-Za-z][A-Za-z ]{0,24}):[ \t]*(.*?)\s*$")
_NOTION_PROPERTY_KEYS = {
    "date",
    "summary",
    "status",
    "tags",
    "type",
    "slug",
    "category",
    "categories",
}


def _split_notion_values(value: str) -> List[str]:
    return [item.strip() for item in re.split(r"[,，、;；]", value) if item.strip()]


def _normalize_notion_date(value: str) -> str:
    match = re.fullmatch(r"(\d{4})/(\d{1,2})/(\d{1,2})", value.strip())
    if match:
        return "{:04d}-{:02d}-{:02d}".format(
            int(match.group(1)), int(match.group(2)), int(match.group(3))
        )
    return value.strip()


def _extract_notion_properties(body: str) -> Tuple[str, Dict[str, object]]:
    """Detect a Notion database property block at the start of the body.

    Notion's Markdown & CSV export places database properties immediately
    after the page title as 'key: value' lines. They are metadata, not
    article content, so convert the fixed set into Hugo front matter fields.
    """
    lines = body.splitlines(keepends=True)
    index = 0
    while index < len(lines) and not lines[index].strip():
        index += 1

    raw_properties = {}  # type: Dict[str, str]
    while index < len(lines):
        match = _NOTION_PROPERTY_RE.match(lines[index].rstrip("\r\n"))
        if not match:
            break
        key = match.group(1).strip().lower()
        if key not in _NOTION_PROPERTY_KEYS:
            break
        if key not in raw_properties:
            raw_properties[key] = match.group(2).strip()
        index += 1

    supporting_keys = {
        "summary",
        "status",
        "tags",
        "type",
        "slug",
        "category",
        "categories",
    }
    detected = (
        "date" in raw_properties
        and len(supporting_keys.intersection(raw_properties)) >= 2
    )
    if not detected:
        return body, {}

    properties = {}  # type: Dict[str, object]
    properties["date"] = _normalize_notion_date(raw_properties.get("date", ""))
    if raw_properties.get("summary"):
        properties["summary"] = raw_properties["summary"]
    if raw_properties.get("slug"):
        properties["slug"] = raw_properties["slug"]

    status = raw_properties.get("status", "").strip().lower()
    if status:
        properties["draft"] = status not in ("published", "public", "发布", "已发布")

    tags = _split_notion_values(raw_properties.get("tags", ""))
    if tags:
        properties["tags"] = tags

    categories = _split_notion_values(raw_properties.get("category", ""))
    for category in _split_notion_values(raw_properties.get("categories", "")):
        if category not in categories:
            categories.append(category)
    if categories:
        properties["categories"] = categories

    remaining_body = "".join(lines[index:]).lstrip("\r\n")
    return remaining_body, properties


def _yaml_string(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def _render_index(
    title: str,
    date_value: str,
    draft: bool,
    slug: str,
    tags: Sequence[str],
    categories: Sequence[str],
    summary: str,
    body: str,
) -> str:
    lines = [
        "---",
        "title: {}".format(_yaml_string(title)),
        "date: {}".format(date_value),
        "draft: {}".format("true" if draft else "false"),
        "slug: {}".format(_yaml_string(slug)),
        "tags: [{}]".format(", ".join(_yaml_string(tag) for tag in tags)),
        "categories: [{}]".format(", ".join(_yaml_string(item) for item in categories)),
        "summary: {}".format(_yaml_string(summary)),
        "showToc: true",
        "TocOpen: false",
        "---",
        "",
        body.replace("\r\n", "\n").replace("\r", "\n").rstrip() + "\n",
    ]
    return "\n".join(lines)


def _display_path(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


def _fragmented_target(ref: ImageRef, export_root: Path, source_file: Path) -> Tuple[Path, str]:
    parsed = urlsplit(ref.target)
    if parsed.scheme or parsed.netloc:
        raise BlogError("相对图片引用格式错误：{}".format(ref.target))
    decoded_path = unquote(parsed.path).replace("\\", "/")
    if not decoded_path or decoded_path.startswith("/"):
        raise BlogError("图片路径必须相对于导出文件：{}".format(ref.target))
    candidate = (source_file.parent / Path(*PurePosixPath(decoded_path).parts)).resolve()
    try:
        candidate.relative_to(export_root.resolve())
    except ValueError as exc:
        raise BlogError("图片路径越出导出目录：{}".format(ref.target)) from exc
    if not candidate.is_file():
        raise BlogError("找不到图片：{}".format(ref.target))
    return candidate, parsed.fragment


def build_bundle(
    source_file: Path,
    export_root: Path,
    content_root: Path,
    cli_date: Optional[str],
    cli_slug: Optional[str],
    draft_override: Optional[bool],
    tags_override: Optional[List[str]],
    categories_override: Optional[List[str]],
) -> Bundle:
    raw = read_utf8(source_file)
    try:
        front_matter, raw_body = parse_front_matter(raw)
    except BlogError as exc:
        raise BlogError("{}：{}".format(source_file, exc))

    declared_title = str(front_matter.get("title") or "").strip()
    title, body = _extract_title(raw_body, source_file.stem, declared_title)
    if not title:
        raise BlogError("{} 缺少标题".format(source_file))

    body, notion_properties = _extract_notion_properties(body)
    effective_front_matter = dict(notion_properties)
    effective_front_matter.update(front_matter)

    slug_source = cli_slug or str(effective_front_matter.get("slug") or "").strip() or title
    slug = slugify(slug_source)
    if not slug:
        slug = "post-" + hashlib.sha1(title.encode("utf-8")).hexdigest()[:8]

    date_source = cli_date or effective_front_matter.get("date") or _today_iso()
    date_value = _validate_date(str(date_source))

    if draft_override is not None:
        draft = draft_override
    elif isinstance(effective_front_matter.get("draft"), bool):
        draft = bool(effective_front_matter["draft"])
    else:
        draft = True

    tags = tags_override if tags_override is not None else _string_list(effective_front_matter.get("tags"))
    categories = (
        categories_override
        if categories_override is not None
        else _string_list(effective_front_matter.get("categories"))
    )
    summary = str(effective_front_matter.get("summary") or effective_front_matter.get("description") or "").strip()

    masked_body, fence_errors = mask_markdown(body)
    if fence_errors:
        line, message = fence_errors[0]
        raise BlogError("{} 第 {} 行：{}".format(source_file, line, message))

    refs = image_refs(masked_body)
    replacements = []  # type: List[Tuple[int, int, str]]
    image_map = {}  # type: Dict[Path, str]
    images = {}  # type: Dict[str, Path]
    warnings = []

    for ref in refs:
        if is_external_target(ref.target):
            warnings.append("第 {} 行使用外部图片，离线检查无法确认其可用性：{}".format(ref.line, ref.target))
            continue
        image_path, fragment = _fragmented_target(ref, export_root, source_file)
        if image_path not in image_map:
            extension = image_path.suffix.lower()
            if extension not in ALLOWED_IMAGE_EXTENSIONS:
                raise BlogError("不支持的图片格式：{}（{}）".format(image_path.name, source_file))
            if not image_signature_ok(image_path, extension):
                raise BlogError("图片内容损坏或扩展名与实际格式不符：{}".format(image_path))
            original_stem = clean_notion_stem(image_path.stem)
            usable_stem = slugify(original_stem)
            if not usable_stem or usable_stem == "image" or re.fullmatch(r"[0-9a-f]{16,}", usable_stem):
                usable_stem = "image"
            filename = "{:02d}-{}.{}".format(len(image_map) + 1, usable_stem, extension.lstrip("."))
            if filename in images:
                raise BlogError("图片归档名称冲突：{}".format(filename))
            images[filename] = image_path
            image_map[image_path] = filename
        output_target = "images/{}".format(image_map[image_path])
        if fragment:
            output_target += "#" + fragment
        replacements.append((ref.target_start, ref.target_end, output_target))

    for start, end, replacement in reversed(replacements):
        body = body[:start] + replacement + body[end:]

    index_text = _render_index(title, date_value, draft, slug, tags, categories, summary, body)
    return Bundle(
        source=source_file,
        slug=slug,
        target=content_root / slug,
        index_text=index_text,
        images=images,
        warnings=warnings,
    )


def _bundles_equal(left: Bundle, right: Bundle) -> bool:
    if left.index_text != right.index_text or set(left.images) != set(right.images):
        return False
    return all(
        left.images[name].read_bytes() == right.images[name].read_bytes()
        for name in left.images
    )


def _bundle_matches(bundle: Bundle) -> bool:
    if not bundle.target.is_dir():
        return False
    index_path = bundle.target / "index.md"
    if not index_path.is_file() or index_path.read_bytes() != bundle.index_text.encode("utf-8"):
        return False
    images_dir = bundle.target / "images"
    actual_files = set()
    if images_dir.exists():
        actual_files = {
            path.relative_to(images_dir).as_posix()
            for path in images_dir.rglob("*")
            if path.is_file()
        }
    if actual_files != set(bundle.images):
        return False
    return all(
        (images_dir / filename).read_bytes() == source.read_bytes()
        for filename, source in bundle.images.items()
    )


def _write_bundle(bundle: Bundle) -> None:
    bundle.target.parent.mkdir(parents=True, exist_ok=True)
    token = uuid.uuid4().hex
    staging = bundle.target.parent / ".{}.tmp-{}".format(bundle.slug, token)
    backup = bundle.target.parent / ".{}.old-{}".format(bundle.slug, token)
    try:
        staging.mkdir()
        (staging / "index.md").write_bytes(bundle.index_text.encode("utf-8"))
        if bundle.images:
            image_dir = staging / "images"
            image_dir.mkdir()
            for filename, source in bundle.images.items():
                shutil.copyfile(str(source), str(image_dir / filename))
        if bundle.target.exists():
            os.replace(str(bundle.target), str(backup))
            try:
                os.replace(str(staging), str(bundle.target))
            except Exception:
                os.replace(str(backup), str(bundle.target))
                raise
            shutil.rmtree(str(backup))
        else:
            os.replace(str(staging), str(bundle.target))
    finally:
        if staging.exists():
            shutil.rmtree(str(staging), ignore_errors=True)


def _zip_files(base: Path) -> List[Path]:
    archives = []
    for path in sorted(base.rglob("*.zip")):
        relative_parts = path.relative_to(base).parts
        if any(part.startswith(".") or part in ("__MACOSX", "_processed") for part in relative_parts):
            continue
        archives.append(path)
    return archives


def import_source(args: argparse.Namespace) -> int:
    source = Path(args.source).resolve()
    content_root = Path(args.content_dir).resolve()
    if not source.exists():
        raise BlogError("导入源不存在：{}".format(source))

    with tempfile.TemporaryDirectory(prefix="notion-import-") as temp_name:
        temp = Path(temp_name)
        import_items = []  # type: List[Tuple[Path, Path]]
        archive_count = 0

        if source.suffix.lower() == ".zip":
            export_root = temp / "export"
            export_root.mkdir()
            _extract_zip_safely(source, export_root)
            archive_count = 1
            import_items.extend((path, export_root) for path in _markdown_files(export_root))
        elif source.is_dir():
            import_items.extend((path, source) for path in _markdown_files(source))
            for archive_index, archive_path in enumerate(_zip_files(source), start=1):
                export_root = temp / "export-{:04d}".format(archive_index)
                export_root.mkdir()
                _extract_zip_safely(archive_path, export_root)
                archive_count += 1
                import_items.extend(
                    (path, export_root) for path in _markdown_files(export_root)
                )
        elif source.suffix.lower() == ".md":
            # A single pasted Markdown file can reference images next to it.
            import_items.append((source, source.parent))
        else:
            raise BlogError("导入源必须是 Markdown 文件、目录或 ZIP：{}".format(source))

        files = [item[0] for item in import_items]
        if not files:
            if archive_count:
                print("错误：在 {} 个 ZIP 中没有发现 Markdown 文件。".format(archive_count), file=sys.stderr)
                return 2
            print("没有在 {} 中发现 Markdown 文件。".format(source))
            return 0
        if args.slug and len(files) != 1:
            raise BlogError("--slug 只能用于单个 Markdown 文件")

        tags = args.tags.split(",") if args.tags is not None else None
        categories = args.categories.split(",") if args.categories is not None else None
        if tags is not None:
            tags = [item.strip() for item in tags if item.strip()]
        if categories is not None:
            categories = [item.strip() for item in categories if item.strip()]

        bundles = []
        seen_bundles = {}
        for file_path, export_root in import_items:
            bundle = build_bundle(
                file_path,
                export_root,
                content_root,
                args.date,
                args.slug,
                draft_override=args.draft,
                tags_override=tags,
                categories_override=categories,
            )
            if bundle.slug in seen_bundles:
                previous_bundle = seen_bundles[bundle.slug]
                if _bundles_equal(previous_bundle, bundle):
                    print("提示：忽略内容完全相同的重复导出：{}".format(bundle.source.name))
                    continue
                raise BlogError(
                    "两次导出得到相同文章 URL '{}' 且内容不同：{} 与 {}".format(
                        bundle.slug, previous_bundle.source.name, file_path
                    )
                )
            seen_bundles[bundle.slug] = bundle
            if bundle.target.exists() and not _bundle_matches(bundle) and not args.force:
                raise BlogError(
                    "文章已存在且内容不同：{}\n确认要覆盖时重新运行并加 --force，或用 --slug 指定新地址。".format(
                        bundle.target
                    )
                )
            bundles.append(bundle)

        imported = 0
        skipped = 0
        for bundle in bundles:
            if bundle.target.exists() and _bundle_matches(bundle):
                print("未变化：{} -> {}".format(bundle.source.name, _display_path(bundle.target)))
                skipped += 1
        for bundle in bundles:
            if bundle.target.exists() and _bundle_matches(bundle):
                for warning in bundle.warnings:
                    print("  提示：{}".format(warning))
                continue
            _write_bundle(bundle)
            display_target = _display_path(bundle.target)
            print("已归档：{} -> {}（{} 张图片）".format(bundle.source.name, display_target, len(bundle.images)))
            for warning in bundle.warnings:
                print("  提示：{}".format(warning))
            imported += 1

        print(
            "完成：新写入/覆盖 {} 篇，未变化 {} 篇，共发现 {} 篇（{} 个 ZIP）。".format(
                imported, skipped, len(bundles), archive_count
            )
        )
        return 0


def _parse_args(argv: Optional[Sequence[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="将 Notion 导出的 Markdown/ZIP 整理为 Hugo 文章目录")
    parser.add_argument("source", nargs="?", default=str(ROOT / "inbox"), help="Markdown、导出目录或 ZIP，默认 inbox/")
    parser.add_argument("--content-dir", default=str(DEFAULT_CONTENT), help=argparse.SUPPRESS)
    parser.add_argument("--date", help="指定文章日期（YYYY-MM-DD 或 ISO 8601）；默认使用 Front Matter 日期或当前时间")
    parser.add_argument("--slug", help="覆盖 URL 路径；仅处理单个 Markdown 时可用")
    draft_group = parser.add_mutually_exclusive_group()
    draft_group.add_argument("--publish", dest="draft", action="store_false", help="导入为可发布文章（draft: false）")
    draft_group.add_argument("--draft", dest="draft", action="store_true", help="导入为草稿（默认）")
    parser.set_defaults(draft=None)
    parser.add_argument("--tags", help="覆盖标签，使用英文逗号分隔")
    parser.add_argument("--categories", help="覆盖分类，使用英文逗号分隔")
    parser.add_argument("--force", action="store_true", help="覆盖内容已发生变化的已有文章")
    return parser.parse_args(argv)


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    args = _parse_args(argv)
    try:
        return import_source(args)
    except BlogError as exc:
        print("错误：{}".format(exc), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
