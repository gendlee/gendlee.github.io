[CmdletBinding()]
param()

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $projectRoot

$insideGit = & git rev-parse --is-inside-work-tree 2>$null
if ($LASTEXITCODE -ne 0 -or $insideGit.Trim() -ne "true") {
    throw "当前目录不是 Git 仓库。"
}

Write-Host "正在初始化和更新 PaperMod 主题..." -ForegroundColor Cyan
& git submodule update --init --recursive
if ($LASTEXITCODE -ne 0) {
    throw "主题下载失败。请检查网络后重试。"
}

$hugo = Get-Command hugo -ErrorAction SilentlyContinue
if ($null -eq $hugo) {
    Write-Warning "主题已就绪，但本机未安装 Hugo。请安装 Hugo 后运行 .\scripts\preview.ps1。"
} else {
    & $hugo.Source version
}
