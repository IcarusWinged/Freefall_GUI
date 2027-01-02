# Shown in the install recording: types each command like a person would, then runs it.
param([string]$Repo, [string]$Dir)
$ErrorActionPreference = "Continue"
function Type-Run($cmd) {
  Write-Host -NoNewline "PS> " -ForegroundColor Green
  foreach ($ch in $cmd.ToCharArray()) { Write-Host -NoNewline $ch; Start-Sleep -Milliseconds 45 }
  Write-Host ""
  Start-Sleep -Milliseconds 400
  Invoke-Expression $cmd
}
$Host.UI.RawUI.WindowTitle = "Divefall install"
Write-Host "Install Divefall on Windows" -ForegroundColor Cyan
Start-Sleep 2
Type-Run ".\install.ps1 -Repo '$Repo' -Dir '$Dir'"
Start-Sleep 2
Type-Run "& '$Dir\.venv\Scripts\Activate.ps1'"
Type-Run "divefall --help | Select-Object -First 5"
Start-Sleep 2
Type-Run "divefall demo --qt pyside6"
