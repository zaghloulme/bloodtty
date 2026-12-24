param(
    [string]$Version = "",
    [string]$BuildNumber = $(if ($env:BLOODTTY_BUILD_NUMBER) { $env:BLOODTTY_BUILD_NUMBER } else { "1" }),
    [string]$OutDir = "target\release",
    [string]$Blood = $(if ($env:BLOOD) { $env:BLOOD } else { "blood" })
)

$ErrorActionPreference = "Stop"

$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
if (-not $Version) {
    $manifest = Get-Content -LiteralPath (Join-Path $repoRoot "package.blood") -Raw
    if ($manifest -match 'version:\s*"([^"]+)"') { $Version = $Matches[1] }
}
if (-not $Version) { throw "package-windows.ps1: could not determine version" }
if (-not [IO.Path]::IsPathRooted($OutDir)) { $OutDir = Join-Path (Get-Location).Path $OutDir }
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

$stageName = "Bloodtty-$Version-windows-x86_64"
$stage = Join-Path $OutDir $stageName
if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
New-Item -ItemType Directory -Force -Path $stage | Out-Null
$buildDir = Join-Path $OutDir "build-windows"
New-Item -ItemType Directory -Force -Path $buildDir | Out-Null
$dbDir = if ($env:BLOODTTY_DB) { $env:BLOODTTY_DB } else { Join-Path $buildDir "db" }

Push-Location $repoRoot
try {
    & $Blood pkg fetch
    if ($LASTEXITCODE -ne 0) { throw "blood pkg fetch failed" }
    if (-not (Test-Path -LiteralPath $dbDir)) {
        & $Blood "--db=$dbDir" load --stage-only .
        if ($LASTEXITCODE -ne 0) { throw "blood load failed" }
    }
    & $Blood "--db=$dbDir" build --opt=z --lto=full --strip-blame bloodtty.cli.main -o (Join-Path $stage "bloodtty.exe")
    if ($LASTEXITCODE -ne 0) { throw "blood build (CLI) failed" }
    & $Blood "--db=$dbDir" build --opt=z --lto=full --strip-blame bloodtty.main -o (Join-Path $stage "bloodtty-gui.exe")
    if ($LASTEXITCODE -ne 0) { throw "blood build (GUI) failed" }
} finally {
    Pop-Location
}

Copy-Item -LiteralPath (Join-Path $repoRoot "assets\ghostty_docs.z") -Destination (Join-Path $stage "ghostty_docs.z")
Copy-Item -LiteralPath (Join-Path $repoRoot "assets\windows\bloodtty.ico") -Destination (Join-Path $stage "bloodtty.ico")
Copy-Item -LiteralPath (Join-Path $repoRoot "LICENSE") -Destination (Join-Path $stage "LICENSE")
Copy-Item -LiteralPath (Join-Path $repoRoot "THIRD_PARTY_NOTICES.md") -Destination (Join-Path $stage "THIRD_PARTY_NOTICES.md")
Copy-Item -LiteralPath (Join-Path $repoRoot "README.md") -Destination (Join-Path $stage "README.md")
Copy-Item -LiteralPath (Join-Path $repoRoot "licenses") -Destination (Join-Path $stage "licenses") -Recurse

$cliOut = (& (Join-Path $stage "bloodtty.exe") +version) -join "`n"
if ($LASTEXITCODE -ne 0 -or $cliOut -notmatch [regex]::Escape($Version)) {
    throw "CLI version check failed: $cliOut"
}
$docOut = (& (Join-Path $stage "bloodtty.exe") +explain-config --option=background-opacity) -join "`n"
if ($LASTEXITCODE -ne 0 -or $docOut -notmatch "[Oo]pacity") {
    throw "bundled docs lookup failed"
}
$shot = Join-Path $OutDir "smoke-windows.png"
Remove-Item -LiteralPath $shot -Force -ErrorAction SilentlyContinue
$gui = Start-Process -FilePath (Join-Path $stage "bloodtty-gui.exe") -ArgumentList @("--demo", "--headless-mode", "terminal", "--screenshot", $shot) -PassThru
if (-not $gui.WaitForExit(45000)) {
    try { $gui.Kill() } catch {}
    throw "GUI headless screenshot smoke test timed out"
}
if ($gui.ExitCode -ne 0) { throw "GUI headless screenshot smoke test exited with $($gui.ExitCode)" }
if (-not (Test-Path -LiteralPath $shot) -or (Get-Item -LiteralPath $shot).Length -le 0) {
    throw "GUI headless screenshot smoke test produced no file"
}

$zip = Join-Path $OutDir "$stageName.zip"
Remove-Item -LiteralPath $zip -Force -ErrorAction SilentlyContinue
Compress-Archive -Path $stage -DestinationPath $zip -CompressionLevel Optimal
Write-Output "windows zip: $zip"
