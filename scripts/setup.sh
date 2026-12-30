#!/usr/bin/env bash

set -euo pipefail

script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
project_root="$(cd "$script_dir/.." && pwd)"
cd "$project_root"

if ! command -v git >/dev/null 2>&1; then
    echo "未找到 Git。macOS 可执行 brew install git，然后重新打开终端。" >&2
    exit 1
fi

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    echo "当前目录不是 Git 仓库。" >&2
    exit 1
fi

if ! command -v python3 >/dev/null 2>&1; then
    echo "未找到 Python 3。macOS 可执行 brew install python，然后重新打开终端。" >&2
    exit 1
fi

if ! python3 -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 8) else 1)'; then
    echo "需要 Python 3.8 或更高版本。请升级后重试。" >&2
    exit 1
fi

if ! command -v hugo >/dev/null 2>&1; then
    cat >&2 <<'EOF'
未找到 Hugo。macOS 可以先安装 Homebrew，再执行：
  brew install hugo

也可以从 https://github.com/gohugoio/hugo/releases 安装，并确保 hugo 已加入 PATH。
EOF
    exit 1
fi

echo "正在初始化和更新 PaperMod 主题..."
if ! git submodule update --init --recursive; then
    echo "主题下载失败。请检查网络后重试。" >&2
    exit 1
fi

if [[ ! -f "themes/PaperMod/theme.toml" ]]; then
    echo "未找到 themes/PaperMod/theme.toml。请检查主题子模块。" >&2
    exit 1
fi

if ! hugo version; then
    echo "Hugo 无法启动，请检查安装是否完整。" >&2
    exit 1
fi

python3 --version
echo "环境准备完成。"
