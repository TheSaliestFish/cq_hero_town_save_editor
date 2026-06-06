$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$WorkspaceVenvPython = Join-Path (Split-Path -Parent $Root) '.venv\Scripts\python.exe'
$Python = if (Test-Path $WorkspaceVenvPython) { $WorkspaceVenvPython } else { 'python' }
$Source = Join-Path $Root 'src\cq_hero_town_save_editor.pyw'
$ReverseNames = Join-Path $Root 'data\reverse_names.json'
$Spec = Join-Path $Root 'cq_hero_town_save_editor.spec'
$Dist = Join-Path $Root 'dist'
$Build = Join-Path $Root 'build'

if (!(Test-Path $Source)) {
    throw "Source file not found: $Source"
}
if (!(Test-Path $ReverseNames)) {
    throw "Reverse name data not found: $ReverseNames"
}
if (!(Test-Path $Spec)) {
    throw "Spec file not found: $Spec"
}

& $Python -m pip install -r (Join-Path $Root 'requirements.txt')
if ($LASTEXITCODE -ne 0) {
    throw "pip install failed with exit code $LASTEXITCODE"
}

& $Python -m PyInstaller --noconfirm --clean --distpath $Dist --workpath $Build $Spec
if ($LASTEXITCODE -ne 0) {
    throw "PyInstaller failed with exit code $LASTEXITCODE"
}

Write-Host "Built: $(Join-Path $Dist 'cq_hero_town_save_editor.exe')"
