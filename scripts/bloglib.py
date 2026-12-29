"""Shared helpers for importing and validating blog articles.

The module intentionally uses only the Python standard library so the same
checks run on a normal workstation and on GitHub-hosted runners.
"""

import json
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


class BlogError(Exception):
    """A user-facing content or import error."""


@dataclass
class ImageRef:
    kind: str
    label: str
    target: str
    target_start: int
    target_end: int
    start: int
    end: int
    line: int


_TOP_KEY_RE = re.compile(r"^([A-Za-z0-9_.-]+):(?:[ \t]*(.*))?$")
_FENCE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
_IMAGE_RE = re.compile(
    r"!\[((?:\\.|[^\]\\])*)\]\(\s*"
    r"(?:<([^>\r\n]+)>|((?:\\.|[^\s()]|\([^()\r\n]*\))+))"
    r"(?:\s+(?:\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*'|\((?:[^)\\]|\\.)*\)))?"
    r"\s*\)"
)
_HTML_IMAGE_RE = re.compile(
    r"<img\b[^>]*?\bsrc\s*=\s*(?:\"([^\"]*)\"|'([^']*)'|([^\s>]+))[^>]*>",
    re.IGNORECASE,
)
_NOTION_ID_RE = re.compile(r"\s+[0-9a-fA-F]{32}$")


def read_utf8(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise BlogError("{} 不是有效的 UTF-8 文本：{}".format(path, exc))


def split_front_matter(text: str) -> Tuple[Optional[List[str]], str, int]:
    """Return (YAML lines, body, YAML line count).

    ``None`` as the first value means the file has no front matter. A file that
    starts with ``---`` must close its front matter so ordinary horizontal
    rules at the beginning of an unsupported file are not silently accepted.
    """
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].rstrip("\r\n") != "---":
        return None, text, 0

    for index in range(1, len(lines)):
        if lines[index].rstrip("\r\n") in ("---", "..."):
            return lines[1:index], "".join(lines[index + 1 :]), index + 1
    raise BlogError("Front Matter 以 '---' 开始但没有结束标记")


def _strip_unquoted_comment(value: str) -> str:
    quote = None
    escaped = False
    for index, char in enumerate(value):
        if escaped:
            escaped = False
            continue
        if char == "\\" and quote == '"':
            escaped = True
            continue
        if quote:
            if char == quote:
                if quote == "'" and index + 1 < len(value) and value[index + 1] == "'":
                    continue
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char == "#" and (index == 0 or value[index - 1].isspace()):
            return value[:index].rstrip()
    return value.rstrip()


def _split_inline_list(raw: str) -> List[str]:
    items = []
    start = 0
    quote = None
    escaped = False
    depth = 0
    for index, char in enumerate(raw):
        if escaped:
            escaped = False
            continue
        if char == "\\" and quote == '"':
            escaped = True
            continue
        if quote:
            if char == quote:
                if quote == "'" and index + 1 < len(raw) and raw[index + 1] == "'":
                    continue
                quote = None
            continue
        if char in ("'", '"'):
            quote = char
        elif char in "[{":
            depth += 1
        elif char in "]}":
            depth -= 1
        elif char == "," and depth == 0:
            items.append(raw[start:index].strip())
            start = index + 1
    if quote or depth != 0:
        raise BlogError("YAML 行内列表的引号或括号未闭合")
    tail = raw[start:].strip()
    if tail:
        items.append(tail)
    return items


def _parse_scalar(raw: str):
    value = _strip_unquoted_comment(raw.strip())
    if value == "":
        return None
    if value[0] in ('"', "'"):
        quote = value[0]
        if len(value) < 2 or value[-1] != quote:
            raise BlogError("YAML 引号未闭合：{}".format(raw.strip()))
        if quote == '"':
            try:
                return json.loads(value)
            except (ValueError, json.JSONDecodeError):
                # YAML supports a few escapes beyond JSON. The check below
                # still catches an unescaped closing quote in the common case.
                inner = value[1:-1]
                if re.search(r"(?<!\\)\"", inner):
                    raise BlogError("YAML 双引号字符串格式错误：{}".format(raw.strip()))
                return inner
        return value[1:-1].replace("''", "'")
    if value.startswith("["):
        if not value.endswith("]"):
            raise BlogError("YAML 行内列表未闭合：{}".format(raw.strip()))
        inner = value[1:-1].strip()
        if not inner:
            return []
        return [_parse_scalar(item) for item in _split_inline_list(inner)]
    if value.startswith("{") and not value.endswith("}"):
        raise BlogError("YAML 行内对象未闭合：{}".format(raw.strip()))
    lowered = value.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if lowered in ("null", "~"):
        return None
    return value


def parse_simple_yaml(lines: Sequence[str]) -> Dict[str, object]:
    """Parse the conservative YAML subset used by Hugo front matter.

    Scalars, inline lists, block lists and indented nested mappings are
    accepted. This is deliberately not a general YAML implementation; it is
    strict enough to identify the malformed front matter that affects a blog.
    """
    result = {}  # type: Dict[str, object]
    index = 0
    while index < len(lines):
        line = lines[index].rstrip("\r\n")
        index += 1
        if "\t" in line[: len(line) - len(line.lstrip())]:
            raise BlogError("YAML 第 {} 行使用了制表符缩进".format(index))
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line[0].isspace():
            raise BlogError("YAML 第 {} 行的缩进没有对应的父字段".format(index))
        match = _TOP_KEY_RE.match(line)
        if not match:
            raise BlogError("YAML 第 {} 行不是有效的 'key: value'：{}".format(index, line))
        key, raw_value = match.group(1), match.group(2) or ""
        if key in result:
            raise BlogError("YAML 字段 '{}' 重复".format(key))

        if re.fullmatch(r"[|>][+-]?[1-9]?", raw_value.strip()):
            folded = raw_value.strip().startswith(">")
            block_lines = []
            while index < len(lines):
                candidate = lines[index].rstrip("\r\n")
                if not candidate.strip():
                    block_lines.append("")
                    index += 1
                    continue
                if not candidate[0].isspace():
                    break
                if "\t" in candidate[: len(candidate) - len(candidate.lstrip())]:
                    raise BlogError("YAML 第 {} 行使用了制表符缩进".format(index + 1))
                block_lines.append(candidate)
                index += 1
            nonblank = [item for item in block_lines if item.strip()]
            if nonblank:
                indent = min(len(item) - len(item.lstrip(" ")) for item in nonblank)
                values = [item[indent:] if item.strip() else "" for item in block_lines]
                result[key] = (" " if folded else "\n").join(values).strip()
            else:
                result[key] = ""
            continue

        if raw_value.strip():
            result[key] = _parse_scalar(raw_value)
            continue

        nested = []
        while index < len(lines):
            candidate = lines[index].rstrip("\r\n")
            if not candidate.strip():
                nested.append("")
                index += 1
                continue
            if not candidate[0].isspace():
                break
            if "\t" in candidate[: len(candidate) - len(candidate.lstrip())]:
                raise BlogError("YAML 第 {} 行使用了制表符缩进".format(index + 1))
            nested.append(candidate)
            index += 1

        meaningful = [item.strip() for item in nested if item.strip()]
        if not meaningful:
            result[key] = None
        elif all(item.startswith("-") for item in meaningful):
            values = []
            for item in meaningful:
                item_value = item[1:].strip()
                if not item_value:
                    values.append(None)
                elif re.match(r"^[A-Za-z0-9_.-]+:\s", item_value):
                    # A compact mapping in a sequence; validate its first value.
                    map_key, map_value = item_value.split(":", 1)
                    values.append({map_key: _parse_scalar(map_value.strip())})
                else:
                    values.append(_parse_scalar(item_value))
            result[key] = values
        else:
            nested_match = _TOP_KEY_RE.match(meaningful[0])
            if not nested_match:
                raise BlogError("YAML 字段 '{}' 的嵌套内容格式错误".format(key))
            nested_values = {}
            for offset, item in enumerate(nested, start=1):
                if not item.strip() or item.lstrip().startswith("#"):
                    continue
                stripped = item.strip()
                item_match = _TOP_KEY_RE.match(stripped)
                if not item_match:
                    raise BlogError("YAML 第 {} 行嵌套内容格式错误".format(index - len(nested) + offset))
                nested_key = item_match.group(1)
                if nested_key in nested_values:
                    raise BlogError("YAML 字段 '{}' 中的 '{}' 重复".format(key, nested_key))
                nested_values[nested_key] = _parse_scalar(item_match.group(2) or "")
            result[key] = nested_values
    return result


def parse_front_matter(text: str) -> Tuple[Dict[str, object], str]:
    lines, body, _ = split_front_matter(text)
    if lines is None:
        return {}, body
    try:
        data = parse_simple_yaml(lines)
    except BlogError as exc:
        raise BlogError("Front Matter 格式错误：{}".format(exc))
    return data, body


def _mask_range(chars: List[str], start: int, end: int) -> None:
    for position in range(start, end):
        if chars[position] not in "\r\n":
            chars[position] = " "


def mask_markdown(text: str) -> Tuple[str, List[Tuple[int, str]]]:
    """Blank fenced code, inline code and HTML comments while preserving offsets."""
    chars = list(text)
    errors = []  # type: List[Tuple[int, str]]
    lines = text.splitlines(keepends=True)
    offset = 0
    fence_char = None
    fence_length = 0
    fence_line = 0
    for number, line in enumerate(lines, start=1):
        content = line.rstrip("\r\n")
        match = _FENCE_RE.match(content)
        if fence_char is None and match:
            marker, remainder = match.group(1), match.group(2)
            if marker[0] == "`" and "`" in remainder:
                pass
            else:
                fence_char, fence_length, fence_line = marker[0], len(marker), number
                _mask_range(chars, offset, offset + len(line))
        elif fence_char is not None:
            stripped = content.strip()
            if (
                stripped
                and set(stripped) == {fence_char}
                and len(stripped) >= fence_length
            ):
                _mask_range(chars, offset, offset + len(line))
                fence_char, fence_length = None, 0
            else:
                _mask_range(chars, offset, offset + len(line))
        offset += len(line)
    if fence_char is not None:
        errors.append((fence_line, "代码围栏没有闭合"))

    masked = "".join(chars)
    masked = re.sub(
        r"<!--.*?-->",
        lambda match: re.sub(r"[^\r\n]", " ", match.group(0)),
        masked,
        flags=re.DOTALL,
    )

    output_lines = []
    inline_re = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)")
    for line in masked.splitlines(keepends=True):
        output_lines.append(inline_re.sub(lambda match: re.sub(r"[^\r\n]", " ", match.group(0)), line))
    return "".join(output_lines), errors


def image_refs(masked_body: str, body_offset_lines: int = 0) -> List[ImageRef]:
    refs = []  # type: List[ImageRef]
    for match in _IMAGE_RE.finditer(masked_body):
        if match.group(2) is not None:
            target_group = 2
        else:
            target_group = 3
        refs.append(
            ImageRef(
                kind="markdown",
                label=match.group(1),
                target=match.group(target_group),
                target_start=match.start(target_group),
                target_end=match.end(target_group),
                start=match.start(),
                end=match.end(),
                line=masked_body.count("\n", 0, match.start()) + 1 + body_offset_lines,
            )
        )

    for match in _HTML_IMAGE_RE.finditer(masked_body):
        target_group = next(group for group in (1, 2, 3) if match.group(group) is not None)
        refs.append(
            ImageRef(
                kind="html",
                label="",
                target=match.group(target_group),
                target_start=match.start(target_group),
                target_end=match.end(target_group),
                start=match.start(),
                end=match.end(),
                line=masked_body.count("\n", 0, match.start()) + 1 + body_offset_lines,
            )
        )
    return sorted(refs, key=lambda ref: ref.target_start)


def malformed_image_errors(masked_body: str, body_offset_lines: int = 0) -> List[Tuple[int, str]]:
    valid = list(_IMAGE_RE.finditer(masked_body))
    errors = []
    for candidate in re.finditer(r"!\[[^\]\r\n]*\]\(", masked_body):
        if not any(match.start() <= candidate.start() < match.end() for match in valid):
            line = masked_body.count("\n", 0, candidate.start()) + 1 + body_offset_lines
            errors.append((line, "图片 Markdown 语法未闭合或格式错误"))
    return errors


def is_external_target(target: str) -> bool:
    lowered = target.strip().lower()
    return lowered.startswith(("http://", "https://", "//", "data:"))


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).strip().lower()
    result = []
    previous_dash = False
    for char in value:
        if char.isalnum() or char == "_":
            result.append(char)
            previous_dash = False
        elif not previous_dash:
            result.append("-")
            previous_dash = True
    slug = "".join(result).strip("-")
    return slug[:80].rstrip("-")


def clean_notion_stem(stem: str) -> str:
    return _NOTION_ID_RE.sub("", stem).strip()


def image_signature_ok(path: Path, extension: Optional[str] = None) -> bool:
    try:
        data = path.read_bytes()
    except OSError:
        return False
    if not data:
        return False
    ext = (extension or path.suffix).lower()
    if ext == ".png":
        return data.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in (".jpg", ".jpeg"):
        return data.startswith(b"\xff\xd8\xff")
    if ext == ".gif":
        return data.startswith((b"GIF87a", b"GIF89a"))
    if ext == ".webp":
        return len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP"
    if ext == ".bmp":
        return data.startswith(b"BM")
    if ext == ".avif":
        return len(data) >= 12 and data[4:8] == b"ftyp" and b"avif" in data[8:32]
    if ext == ".svg":
        prefix = data[:2048].decode("utf-8", errors="ignore").lstrip("\ufeff \t\r\n").lower()
        return prefix.startswith(("<svg", "<?xml")) and "<svg" in data[:8192].decode("utf-8", errors="ignore").lower()
    return False
