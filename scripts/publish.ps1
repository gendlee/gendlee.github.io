[CmdletBinding()]
param(
    [switch]$Push,
    [switch]$Force,
    [string]$Message = ""
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $projectRoot

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
if ($null -eq $pythonCommand) {
    throw "未找到 Python 3。请先安装 Python 3.8 或更高版本，并重新打开终端。"
}
$python = $pythonCommand.Source

$inbox = Join-Path $projectRoot "inbox"
$importArgs = @("scripts/import_notion.py", $inbox, "--publish")
if ($Force) {
    $importArgs += "--force"
}

Write-Host "[1/3] 整理 inbox/ 中的 Notion 导出..." -ForegroundColor Cyan
& $python @importArgs
if ($LASTEXITCODE -ne 0) {
    throw "Notion 导出的文章整理失败。inbox/ 中的源文件被保留，请按上面的错误修正后重试。"
}

Write-Host "[2/3] 发布前检查..." -ForegroundColor Cyan
& $python "scripts/check_posts.py" --strict
if ($LASTEXITCODE -ne 0) {
    throw "发布前检查失败。inbox/ 中的源文件被保留，请修正错误或草稿状态后重试。"
}

# Once both checks pass, move raw exports out of inbox so tomorrow's run does
# not try to create a second date for the same source files.
$processedRoot = Join-Path $inbox "_processed"
$itemsToArchive = @(Get-ChildItem -LiteralPath $inbox -Force | Where-Object {
    $_.Name -ne ".gitkeep" -and $_.Name -ne "_processed"
})
if ($itemsToArchive.Count -gt 0) {
    $archiveDir = Join-Path $processedRoot (Get-Date -Format "yyyyMMdd-HHmmss")
    New-Item -ItemType Directory -Path $archiveDir -Force | Out-Null
    foreach ($item in $itemsToArchive) {
        Move-Item -LiteralPath $item.FullName -Destination $archiveDir
    }
    Write-Host "已把原始导出移入 inbox/_processed/ 以便重试和留档。"
}

Write-Host "[3/3] 发布准备..." -ForegroundColor Cyan
if (-not $Push) {
    Write-Host "检查通过，文章已准备就绪。加上 -Push 可在提交后推送到 GitHub：" -ForegroundColor Green
    Write-Host "  .\scripts\publish.ps1 -Push"
    exit 0
}

$insideGit = & git rev-parse --is-inside-work-tree 2>$null
if ($LASTEXITCODE -ne 0 -or $insideGit.Trim() -ne "true") {
    throw "当前目录不是 Git 仓库。请先初始化 Git 仓库并配置 origin。"
}

& git add -- content/posts
if ($LASTEXITCODE -ne 0) {
    throw "git add 失败。"
}

& git diff --cached --quiet -- content/posts
$hasContentChanges = ($LASTEXITCODE -ne 0)
if ($hasContentChanges) {
    if ([string]::IsNullOrWhiteSpace($Message)) {
        $Message = "publish: update blog posts " + (Get-Date -Format "yyyy-MM-dd HH:mm")
    }
    & git commit -m $Message -- content/posts
    if ($LASTEXITCODE -ne 0) {
        throw "git commit 失败。请先检查上面的 Git 信息。"
    }
} else {
    Write-Host "content/posts 没有新的变化，将继续检查并推送已有本地提交。" -ForegroundColor Yellow
}

& git push
if ($LASTEXITCODE -ne 0) {
    throw "git push 失败。请检查网络、GitHub 登录凭据以及 origin 远程仓库。"
}

Write-Host "已推送。GitHub Actions 将自动检查、构建并部署博客。" -ForegroundColor Green
