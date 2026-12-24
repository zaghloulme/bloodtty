[CmdletBinding()]
param(
    [string]$InstallRoot = $(if ($env:BLOODTTY_INSTALL_ROOT) { $env:BLOODTTY_INSTALL_ROOT } else { "" }),
    [switch]$NoPathUpdate
)

$ErrorActionPreference = "Stop"
if (-not $InstallRoot) {
    $InstallRoot = Join-Path $env:LOCALAPPDATA "Programs\Bloodtty"
}
if (Test-Path -LiteralPath $InstallRoot) {
    Remove-Item -LiteralPath $InstallRoot -Recurse -Force
}
$startMenu = [Environment]::GetFolderPath("Programs")
if ($startMenu) {
    $lnk = Join-Path $startMenu "Bloodtty.lnk"
    if (Test-Path -LiteralPath $lnk) { Remove-Item -LiteralPath $lnk -Force }
}
if (-not $NoPathUpdate) {
    $oldPath = [Environment]::GetEnvironmentVariable("Path", "User")
    if ($oldPath) {
        $kept = @($oldPath -split ';' | Where-Object { $_ -ne "" -and $_.TrimEnd('\') -ine $InstallRoot.TrimEnd('\') })
        [Environment]::SetEnvironmentVariable("Path", ($kept -join ';'), "User")
    }
}
Write-Output "Removed Bloodtty from $InstallRoot"
