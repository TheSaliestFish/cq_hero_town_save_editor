$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$WorkspaceVenvPython = Join-Path (Split-Path -Parent $Root) '.venv\Scripts\python.exe'
$Python = if (Test-Path $WorkspaceVenvPython) { $WorkspaceVenvPython } else { 'python' }
$Source = Join-Path $Root 'src\cq_hero_town_save_editor.pyw'
$Dist = Join-Path $Root 'dist'
$Build = Join-Path $Root 'build'

if (!(Test-Path $Source)) {
    throw "Source file not found: $Source"
}

& $Python -m pip install -r (Join-Path $Root 'requirements.txt')
& $Python -m PyInstaller --noconfirm --clean --onefile --windowed --name cq_hero_town_save_editor --distpath $Dist --workpath $Build --specpath $Root $Source

Write-Host "Built: $(Join-Path $Dist 'cq_hero_town_save_editor.exe')"
