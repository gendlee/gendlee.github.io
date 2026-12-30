#!/usr/bin/env bash

set -euo pipefail

usage() {
    cat <<'EOF'
用法：bash scripts/preview.sh [选项]

选项：
  --include-drafts   在本地预览中包含草稿
  --port <端口>      指定预览端口，默认 1313
  -h, --help         显示这份帮助
EOF
}

port="1313"
include_drafts=0

while [[ $# -gt 0 ]]; do
    case "$1" in
        --include-drafts)
            include_drafts=1
            shift
            ;;
        --port)
            if [[ $# -lt 2 ]]; then
                echo "--port 后需要填写端口号。" >&2
                exit 2
            fi
            port="$2"
            shift 2
            ;;
        --port=*)
            port="${1#*=}"
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            echo "未知参数：$1" >&2
            usage >&2
            exit 2
            ;;
    esac
done

if ! [[ "$port" =~ ^[0-9]+$ ]]; then
    echo "端口号必须是数字：$port" >&2
    exit 2
fi

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
cd "$project_root"

if ! command -v hugo >/dev/null 2>&1; then
    echo "未找到 Hugo。请先运行 bash scripts/setup.sh，或执行 brew install hugo。" >&2
    exit 1
fi

theme_dir="$project_root/themes/PaperMod"
if [[ ! -f "$theme_dir/theme.toml" ]]; then
    echo "正在初始化 PaperMod 主题..."
    if ! git submodule update --init --recursive || [[ ! -f "$theme_dir/theme.toml" ]]; then
        echo "PaperMod 主题下载失败。请检查网络后运行：git submodule update --init --recursive" >&2
        exit 1
    fi
fi

inbox="$project_root/inbox"
pending_exports=()
if [[ -d "$inbox" ]]; then
    while IFS= read -r -d '' item; do
        pending_exports+=("$item")
    done < <(find "$inbox" -mindepth 1 -maxdepth 1 ! -name '.gitkeep' ! -name '_processed' -print0)
fi

if [[ ${#pending_exports[@]} -gt 0 ]]; then
    if ! command -v python3 >/dev/null 2>&1; then
        echo "inbox 中有待导入文章，但未找到 Python 3。请执行 brew install python。" >&2
        exit 1
    fi

    echo "检测到 inbox 中的 Notion 导出，开始整理..."
    if ! python3 "$script_dir/import_notion.py" "$inbox" --publish; then
        echo "Notion 导出整理失败，请按上面的错误修正后重试。" >&2
        exit 1
    fi

    archive_dir="$inbox/_processed/$(date '+%Y%m%d-%H%M%S')"
    mkdir -p "$archive_dir"
    for item in "${pending_exports[@]}"; do
        mv "$item" "$archive_dir/"
    done
    echo "文章已导入 content/posts，原始导出已移入 inbox/_processed/。"
fi

server_args=(server --bind 127.0.0.1 --port "$port")
if [[ "$include_drafts" -eq 1 ]]; then
    server_args+=(-D)
fi

echo "本地预览：http://localhost:$port（按 Ctrl+C 停止）"
exec hugo "${server_args[@]}"
