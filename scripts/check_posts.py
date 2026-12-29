#!/usr/bin/env python3
"""Preflight checks for Hugo posts. No third-party packages are required."""

import argparse
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path, PurePosixPath
from typing import Dict, List, Optional, Sequence, Tuple
from urllib.parse import unquote, urlsplit

from bloglib import (
    BlogError,
    image_refs,
    image_signature_ok,
    is_external_target,
    malformed_image_errors,
    mask_markdown,
    parse_front_matter,
    read_utf8,
    split_front_matter,
)


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_POSTS = ROOT / "content" / "posts"
STATIC_ROOT = ROOT / "static"
ALLOWED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg", ".bmp", ".avif"}


class Report:
    def __init__(self) -> None:
        self.errors = []  # type: List[str]
        self.warnings = []  # type: List[str]
        self.posts = 0
        self.images = 0

    def error(self, path: Path, message: str, line: Optional[int] = None) -> None:
        location = _relative(path)
        if line is not None:
            location += ":{}".format(line)
        self.errors.append("{}: {}".format(location, message))

    def warning(self, path: Path, message: str, line: Optional[int] = None) -> None:
        location = _relative(path)
        if line is not None:
            location += ":{}".format(line)
        self.warnings.append("{}: {}".format(location, message))


def _relative(path: Path) -> str:
    try:
        return path.relative_to(ROOT).as_posix()
    except ValueError:
        return str(path)


def _valid_date(value: str) -> bool:
    try:
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            datetime.strptime(value, "%Y-%m-%d")
        else:
            datetime.fromisoformat(value.replace("Z", "+00:00"))
        return True
    except ValueError:
        return False


def _normal_url(raw: str) -> str:
    decoded = unquote(raw.strip()).replace("\\", "/")
    if not decoded:
        return "/"
    segments = []
    for segment in decoded.split("/"):
        if not segment or segment == ".":
            continue
        if segment == "..":
            if segments:
                segments.pop()
            continue
        segments.append(segment)
    return "/" + "/".join(segments) + ("/" if decoded.endswith("/") and segments else "")


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except (OSError, ValueError):
        return False


def _check_local_image(
    report: Report,
    article_path: Path,
    target: str,
    line: Optional[int],
    mode: str = "markdown",
) -> None:
    if is_external_target(target):
        report.warning(article_path, "图片使用外部地址，离线检查无法确认其可用性：{}".format(target), line)
        return
    parsed = urlsplit(target)
    if parsed.scheme or parsed.netloc:
        report.error(article_path, "图片引用使用了不支持的协议：{}".format(target), line)
        return
    if "\\" in parsed.path:
        report.error(article_path, "图片路径请使用 '/'，不要使用反斜杠：{}".format(target), line)
        return
    decoded = unquote(parsed.path)
    if not decoded:
        report.error(article_path, "图片路径为空", line)
        return

    if decoded.startswith("/"):
        relative_parts = [part for part in PurePosixPath(decoded.lstrip("/")).parts if part not in (".", "")]
        candidate = (STATIC_ROOT / Path(*relative_parts)).resolve()
        if not _is_within(candidate, STATIC_ROOT):
            report.error(article_path, "静态图片路径越出 static 目录：{}".format(target), line)
            return
    else:
        parts = PurePosixPath(decoded).parts
        candidate = (article_path.parent / Path(*parts)).resolve()
        if not _is_within(candidate, article_path.parent):
            report.error(article_path, "图片路径越出当前文章目录（请使用 './images/...'）：{}".format(target), line)
            return
        if mode == "cover" and not candidate.is_file():
            static_candidate = (STATIC_ROOT / Path(*parts)).resolve()
            if _is_within(static_candidate, STATIC_ROOT):
                candidate = static_candidate

    if not candidate.is_file():
        report.error(article_path, "找不到图片：{}".format(target), line)
        return
    extension = candidate.suffix.lower()
    if extension not in ALLOWED_IMAGE_EXTENSIONS:
        report.error(article_path, "图片扩展名不受支持：{}".format(candidate.name), line)
        return
    if not image_signature_ok(candidate, extension):
        report.error(article_path, "图片文件为空、损坏，或扩展名与实际格式不符：{}".format(candidate.name), line)
        return
    report.images += 1


def _effective_url(front_matter: Dict[str, object], article_dir: Path) -> str:
    explicit = front_matter.get("url")
    if isinstance(explicit, str) and explicit.strip():
        return _normal_url(explicit)
    slug = front_matter.get("slug")
    segment = str(slug).strip() if isinstance(slug, str) and slug.strip() else article_dir.name
    return _normal_url("/{}/".format(segment))


def _validate_article(path: Path, report: Report) -> str:
    try:
        text = read_utf8(path)
    except BlogError as exc:
        report.error(path, str(exc))
        return "/unknown/{}/".format(path.parent.name)

    try:
        front_matter, body = parse_front_matter(text)
    except BlogError as exc:
        report.error(path, str(exc))
        return "/unknown/{}/".format(path.parent.name)
    if not front_matter:
        report.error(path, "缺少 YAML Front Matter（文件必须以 --- 开始）")
        return "/unknown/{}/".format(path.parent.name)

    title = front_matter.get("title")
    if not isinstance(title, str) or not title.strip():
        report.error(path, "Front Matter 缺少非空 title")

    date = front_matter.get("date")
    if not isinstance(date, str) or not date.strip():
        report.error(path, "Front Matter 缺少 date")
    elif not _valid_date(date):
        report.error(path, "date 不是有效的 YYYY-MM-DD 或 ISO 8601 日期：{}".format(date))

    draft = front_matter.get("draft", False)
    if not isinstance(draft, bool):
        report.error(path, "draft 必须是 true 或 false")
        draft = False

    slug = front_matter.get("slug")
    if slug is not None and (not isinstance(slug, str) or not slug.strip()):
        report.error(path, "slug 必须是非空字符串")

    url = front_matter.get("url")
    if url is not None and (not isinstance(url, str) or not url.strip()):
        report.error(path, "url 必须是非空字符串")

    for field in ("tags", "categories", "aliases"):
        value = front_matter.get(field)
        if value is not None and not isinstance(value, list):
            report.error(path, "{} 必须是列表".format(field))

    masked_body, fence_errors = mask_markdown(body)
    _, _, front_matter_offset = split_front_matter(text)
    for line, message in fence_errors:
        report.error(path, message, line + front_matter_offset)
    for line, message in malformed_image_errors(masked_body):
        report.error(path, message, line + front_matter_offset)

    for ref in image_refs(masked_body):
        _check_local_image(report, path, ref.target, ref.line + front_matter_offset)

    cover = front_matter.get("cover")
    if isinstance(cover, dict):
        cover_image = cover.get("image")
        if cover_image is not None:
            if not isinstance(cover_image, str) or not cover_image.strip():
                report.error(path, "cover.image 必须是非空字符串")
            else:
                _check_local_image(report, path, cover_image, None, mode="cover")

    if draft:
        report.warning(path, "文章仍是草稿（draft: true），不会进入正式站点")
    return _effective_url(front_matter, path.parent)


def run_checks(posts_root: Path) -> Report:
    report = Report()
    if not posts_root.is_dir():
        report.error(posts_root, "文章目录不存在")
        return report

    markdown_files = sorted(posts_root.rglob("*.md"))
    urls = defaultdict(list)  # type: Dict[str, List[Path]]
    for markdown in markdown_files:
        relative = markdown.relative_to(posts_root)
        if len(relative.parts) != 2 or relative.name != "index.md":
            report.error(markdown, "文章必须使用 content/posts/<slug>/index.md 的目录结构")
            continue
        report.posts += 1
        effective_url = _validate_article(markdown, report)
        urls[effective_url.casefold()].append(markdown)

    for normalized_url, articles in sorted(urls.items()):
        if len(articles) > 1:
            names = "、".join(_relative(item) for item in articles)
            report.errors.append("文章 URL 重复（{}）：{}".format(normalized_url, names))
    return report


def main(argv: Optional[Sequence[str]] = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="检查 Hugo 文章、Front Matter、URL 和图片引用")
    parser.add_argument("--posts-dir", default=str(DEFAULT_POSTS), help=argparse.SUPPRESS)
    parser.add_argument("--strict", action="store_true", help="发布前严格模式：警告和草稿也会导致失败")
    args = parser.parse_args(argv)
    report = run_checks(Path(args.posts_dir).resolve())

    for warning in report.warnings:
        print("警告：{}".format(warning))
    for error in report.errors:
        print("错误：{}".format(error))

    print(
        "检查完成：{} 篇文章，{} 处本地图片引用，{} 个错误，{} 个警告。".format(
            report.posts, report.images, len(report.errors), len(report.warnings)
        )
    )
    if report.errors or (args.strict and report.warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
