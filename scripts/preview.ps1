[CmdletBinding()]
param(
    [int]$Port = 1313,
    [switch]$IncludeDrafts
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $projectRoot

$hugoExe = $null
$hugoCommand = Get-Command hugo -ErrorAction SilentlyContinue
if ($null -ne $hugoCommand) {
    $hugoExe = $hugoCommand.Source
} else {
    Write-Host "未检测到全局 Hugo，正在准备项目便携版..." -ForegroundColor Yellow
    $installer = Join-Path $PSScriptRoot "install-hugo.ps1"
    $hugoExe = & $installer -Version "0.173.2"
}

if (-not (Test-Path -LiteralPath $hugoExe)) {
    throw "未能找到可用的 hugo.exe：$hugoExe"
}

$themeDir = Join-Path $projectRoot "themes\PaperMod"
if (-not (Test-Path -LiteralPath (Join-Path $themeDir "theme.toml"))) {
    Write-Host "正在初始化 PaperMod 主题..." -ForegroundColor Cyan
    & git submodule update --init --recursive
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path -LiteralPath (Join-Path $themeDir "theme.toml"))) {
        throw "PaperMod 主题下载失败。请检查网络后运行：git submodule update --init --recursive"
    }
}

$inbox = Join-Path $projectRoot "inbox"
$pendingExports = @(Get-ChildItem -LiteralPath $inbox -Force | Where-Object {
    $_.Name -ne ".gitkeep" -and $_.Name -ne "_processed"
})
if ($pendingExports.Count -gt 0) {
    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($null -eq $pythonCommand) {
        throw "inbox 中有待导入文章，但未找到 Python 3。"
    }
    Write-Host "检测到 inbox 中的 Notion 导出，开始整理..." -ForegroundColor Cyan
    & $pythonCommand.Source (Join-Path $PSScriptRoot "import_notion.py") $inbox --publish
    if ($LASTEXITCODE -ne 0) {
        throw "Notion 导出整理失败，请按上面的错误修正后重试。"
    }

    $processedRoot = Join-Path $inbox "_processed"
    $archiveDir = Join-Path $processedRoot (Get-Date -Format "yyyyMMdd-HHmmss")
    New-Item -ItemType Directory -Path $archiveDir -Force | Out-Null
    foreach ($item in $pendingExports) {
        Move-Item -LiteralPath $item.FullName -Destination $archiveDir
    }
    Write-Host "文章已导入 content/posts，原始导出已移入 inbox/_processed/。" -ForegroundColor Green
}

$serverArgs = @("server", "--bind", "127.0.0.1", "--port", "$Port")
if ($IncludeDrafts) {
    $serverArgs += "-D"
}

Write-Host "本地预览：http://localhost:$Port（按 Ctrl+C 停止）" -ForegroundColor Cyan
& $hugoExe @serverArgs
exit $LASTEXITCODE
