# Run from PowerShell 7. Files under public/ are regenerated.
param([string]$Blender = '../JSNU_DIGITAL_CAMPUS/09_Animations/TASK07_2/work/blender-5.0.1-windows-x64/blender.exe')
$ErrorActionPreference = 'Stop'
$env:PYTHONUTF8 = '1'
Set-Location -LiteralPath (Split-Path -Parent $PSScriptRoot)
$source = '../JSNU_DIGITAL_CAMPUS/03_Model/JSNU_Campus_TASK06_2.blend'
$hash = (Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash
function Invoke-CampusStage {
    param([string]$Program, [string[]]$Params)
    & $Program @Params
    if ($LASTEXITCODE -ne 0) { throw "Failed $Program $Params" }
}
foreach ($dir in '.cache','reports','public/data','public/models','public/textures','public/basis') {
    New-Item -ItemType Directory -Path $dir -Force | Out-Null
}
if (!(Test-Path node_modules/vite)) { Invoke-CampusStage npm.cmd @('ci','--no-fund','--no-audit') }
if (!(Test-Path .cache/node_modules/basisu/bin/win/x64/basisu.exe)) {
    Invoke-CampusStage npm.cmd @('install','--prefix','.cache','--ignore-scripts','basisu@1.16.3','--no-fund','--no-audit')
}
Copy-Item node_modules/three/examples/jsm/libs/basis/basis_transcoder.* public/basis
foreach ($stage in 'extract','bake') {
    Invoke-CampusStage $Blender @('--factory-startup','--disable-autoexec','-b',$source,'--python-exit-code','1','-P',"scripts/$stage.py")
}
Invoke-CampusStage python @('scripts/prepare.py')
Invoke-CampusStage python @('scripts/convert.py','site')
Invoke-CampusStage python @('scripts/convert.py','architecture')
Invoke-CampusStage python @('scripts/plants.py')
Invoke-CampusStage node @('scripts/pack.mjs')
Invoke-CampusStage npm.cmd @('run','verify')
Invoke-CampusStage npm.cmd @('run','build')
if ((Get-FileHash -LiteralPath $source -Algorithm SHA256).Hash -ne $hash) { throw 'Source checksum mismatch' }

