# Divefall installer for Windows (PowerShell 5+). Usage:
#   .\install.ps1                      # PySide6
#   .\install.ps1 -Qt pyqt6
param(
  [string]$Repo = "https://github.com/IcarusWinged/Divefall.git",
  [string]$Dir = "$HOME\Divefall",
  [ValidateSet("pyside6", "pyqt6")][string]$Qt = "pyside6"
)
$ErrorActionPreference = "Stop"
function Step($t) { Write-Host ""; Write-Host "==> $t" -ForegroundColor Cyan }

Step "Checking Python (3.10 or newer) and git"
python --version
git --version

Step "Getting Divefall"
if (-not (Test-Path $Dir)) { git clone --depth 1 $Repo $Dir } else { git -C $Dir pull --ff-only }

Step "Creating a virtual environment"
python -m venv "$Dir\.venv"
& "$Dir\.venv\Scripts\Activate.ps1"

Step "Installing the Freefall brain and Divefall ($Qt)"
python -m pip install --quiet --upgrade pip
pip install --quiet "$Dir" "$Dir\gui[$Qt]"

Step "Checking the install"
divefall --help | Select-Object -First 8

Write-Host ""
Write-Host "Done. Next:" -ForegroundColor Green
Write-Host "  `$env:GEMINI_API_KEY = '<your key>'          # the brain's model key"
Write-Host "  divefall demo                               # the GUI and buddy, no brain"
Write-Host "  divefall start --hands <path>\freefall-windows.exe --private chrome --mode background --accept-hosted"
Write-Host "Then click the buddy and type a request."
