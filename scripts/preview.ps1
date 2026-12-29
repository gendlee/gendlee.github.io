[CmdletBinding()]
param(
    [int]$Port = 1313,
    [switch]$IncludeDrafts
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location -LiteralPath $projectRoot

$hugoCommand = Get-Command hugo -ErrorAction SilentlyContinue
if ($null -eq $hugoCommand) {
    throw "未找到 hugo。请安装 Hugo 0.146.0 或更高版本，然后重新打开终端。下载地址：https://github.com/gohugoio/hugo/releases"
}

$themeDir = Join-Path $projectRoot "themes\PaperMod"
if (-not (Test-Path -LiteralPath (Join-Path $themeDir "theme.toml"))) {
    throw "PaperMod 主题尚未初始化。请先运行：git submodule update --init --recursive"
}

$serverArgs = @("server", "--bind", "127.0.0.1", "--port", "$Port")
if ($IncludeDrafts) {
    $serverArgs += "-D"
}

Write-Host "本地预览：http://localhost:$Port（按 Ctrl+C 停止）" -ForegroundColor Cyan
& $hugoCommand.Source @serverArgs
exit $LASTEXITCODE
