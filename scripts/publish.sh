#!/usr/bin/env bash

set -euo pipefail

usage() {
    cat <<'EOF'
用法：bash scripts/publish.sh [选项]

选项：
  --push             检查通过后提交 content/posts 并推送到 GitHub
  --force            用 inbox 中的新导出覆盖内容已变化的同名文章
  --message <说明>   指定提交说明，默认自动生成
  -h, --help         显示这份帮助
EOF
}

push=0
force=0
message=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --push)
            push=1
            shift
            ;;
        --force)
            force=1
            shift
            ;;
        --message)
            if [[ $# -lt 2 ]]; then
                echo "--message 后需要填写提交说明。" >&2
                exit 2
            fi
            message="$2"
            shift 2
            ;;
        --message=*)
            message="${1#*=}"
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

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
cd "$project_root"

if ! command -v python3 >/dev/null 2>&1; then
    echo "未找到 Python 3。请先安装 Python 3.8 或更高版本，并重新打开终端。" >&2
    exit 1
fi

inbox="$project_root/inbox"
import_args=("$script_dir/import_notion.py" "$inbox" --publish)
if [[ "$force" -eq 1 ]]; then
    import_args+=(--force)
fi

echo "[1/3] 整理 inbox/ 中的 Notion 导出..."
if ! python3 "${import_args[@]}"; then
    echo "Notion 导出的文章整理失败。inbox/ 中的源文件被保留，请按上面的错误修正后重试。" >&2
    exit 1
fi

echo "[2/3] 发布前检查..."
if ! python3 "$script_dir/check_posts.py" --strict; then
    echo "发布前检查失败。inbox/ 中的源文件被保留，请修正错误或草稿状态后重试。" >&2
    exit 1
fi

pending_exports=()
if [[ -d "$inbox" ]]; then
    while IFS= read -r -d '' item; do
        pending_exports+=("$item")
    done < <(find "$inbox" -mindepth 1 -maxdepth 1 ! -name '.gitkeep' ! -name '_processed' -print0)
fi

if [[ ${#pending_exports[@]} -gt 0 ]]; then
    archive_dir="$inbox/_processed/$(date '+%Y%m%d-%H%M%S')"
    mkdir -p "$archive_dir"
    for item in "${pending_exports[@]}"; do
        mv "$item" "$archive_dir/"
    done
    echo "已把原始导出移入 inbox/_processed/ 以便重试和留档。"
fi

echo "[3/3] 发布准备..."
if [[ "$push" -ne 1 ]]; then
    echo "检查通过，文章已准备就绪。加上 --push 可在提交后推送到 GitHub："
    echo "  bash scripts/publish.sh --push"
    exit 0
fi

if ! command -v git >/dev/null 2>&1; then
    echo "未找到 Git。macOS 可执行 brew install git。" >&2
    exit 1
fi

inside_git="$(git rev-parse --is-inside-work-tree 2>/dev/null || true)"
if [[ "$inside_git" != "true" ]]; then
    echo "当前目录不是 Git 仓库。请先初始化 Git 仓库并配置 origin。" >&2
    exit 1
fi

if ! git add -- content/posts; then
    echo "git add 失败。" >&2
    exit 1
fi

if git diff --cached --quiet -- content/posts; then
    echo "content/posts 没有新的变化，将继续检查并推送已有本地提交。"
else
    if [[ -z "$message" ]]; then
        message="publish: update blog posts $(date '+%Y-%m-%d %H:%M')"
    fi
    if ! git commit -m "$message" -- content/posts; then
        echo "git commit 失败。请先检查上面的 Git 信息。" >&2
        exit 1
    fi
fi

if ! git push; then
    echo "git push 失败。请检查网络、GitHub 登录凭据以及 origin 远程仓库。" >&2
    exit 1
fi

echo "已推送。GitHub Actions 将自动检查、构建并部署博客。"
