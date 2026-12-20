<#
.SYNOPSIS
  Launch a persistent real desktop Google Chrome instance with CDP debugging enabled on port 9222.
  Run in background / daemon mode so Chrome stays open across interactive pre-launch audit checks.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File launch_chrome_cdp.ps1 -ProfileDir "$env:USERPROFILE\.prelaunch_auditor_chrome" -StartUrl "about:blank"
#>
param(
    [int]$Port = 9222,
    [string]$ProfileDir = "$env:USERPROFILE\.prelaunch_auditor_chrome",
    [string]$StartUrl = "about:blank"
)

$candidates = @(
    "C:\Program Files\Google\Chrome\Application\chrome.exe",
    "C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    "$env:LOCALAPPDATA\Google\Chrome\Application\chrome.exe"
)

$chrome = $candidates | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $chrome) {
    Write-Error "Google Chrome executable not found in standard Windows paths."
    exit 1
}

New-Item -ItemType Directory -Force -Path $ProfileDir | Out-Null
Write-Host "Launching Google Chrome ($chrome) on CDP port $Port with profile $ProfileDir ..."

Start-Process -FilePath $chrome -ArgumentList `
    "--remote-debugging-port=$Port", `
    "--user-data-dir=$ProfileDir", `
    "--no-first-run", `
    "--no-default-browser-check", `
    "--new-window", `
    $StartUrl -Wait
