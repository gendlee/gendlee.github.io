[CmdletBinding()]
param(
    [string]$Version = "0.173.2"
)

$ErrorActionPreference = "Stop"
$projectRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$installDir = Join-Path $projectRoot ".tools\hugo"
$hugoExe = Join-Path $installDir "hugo.exe"

if (Test-Path -LiteralPath $hugoExe) {
    return $hugoExe
}

$architecture = [System.Runtime.InteropServices.RuntimeInformation]::OSArchitecture.ToString()
if ($architecture -ne "X64") {
    throw "自动安装目前只支持 64 位 Windows（当前架构：$architecture）。"
}

$archiveName = "hugo_$Version_windows-amd64.zip"
$checksumsName = "hugo_$($Version)_checksums.txt"
$baseUrl = "https://github.com/gohugoio/hugo/releases/download/v$Version"
$workDir = Join-Path ([System.IO.Path]::GetTempPath()) ("hugo-install-" + [Guid]::NewGuid().ToString("N"))
$archivePath = Join-Path $workDir $archiveName
$checksumsPath = Join-Path $workDir $checksumsName
$extractDir = Join-Path $workDir "extract"

try {
    New-Item -ItemType Directory -Path $workDir -Force | Out-Null
    Write-Host "正在下载 Hugo $Version 便携版..." -ForegroundColor Cyan
    Invoke-WebRequest -UseBasicParsing -Uri "$baseUrl/$checksumsName" -OutFile $checksumsPath
    Invoke-WebRequest -UseBasicParsing -Uri "$baseUrl/$archiveName" -OutFile $archivePath

    $checksumLine = Get-Content -LiteralPath $checksumsPath | Where-Object {
        $_.Trim().EndsWith($archiveName, [System.StringComparison]::Ordinal)
    } | Select-Object -First 1
    if ([string]::IsNullOrWhiteSpace($checksumLine)) {
        throw "官方校验文件中没有找到 $archiveName。"
    }
    $expectedHash = ($checksumLine -split "\s+")[0].ToLowerInvariant()
    $actualHash = (Get-FileHash -LiteralPath $archivePath -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($actualHash -ne $expectedHash) {
        throw "Hugo 压缩包 SHA-256 校验失败，已停止安装。"
    }

    Expand-Archive -LiteralPath $archivePath -DestinationPath $extractDir -Force
    $downloadedExe = Get-ChildItem -LiteralPath $extractDir -Filter "hugo.exe" -File -Recurse |
        Select-Object -First 1
    if ($null -eq $downloadedExe) {
        throw "下载的压缩包中未找到 hugo.exe。"
    }

    New-Item -ItemType Directory -Path $installDir -Force | Out-Null
    Copy-Item -LiteralPath $downloadedExe.FullName -Destination $hugoExe -Force
    Write-Host "Hugo 已安装到：$hugoExe" -ForegroundColor Green
    return $hugoExe
}
catch {
    throw "Hugo 自动安装失败：$($_.Exception.Message) 请检查能否访问 github.com，或手动将 Hugo 加入 PATH。"
}
finally {
    if (Test-Path -LiteralPath $workDir) {
        Remove-Item -LiteralPath $workDir -Recurse -Force -ErrorAction SilentlyContinue
    }
}
