$ErrorActionPreference='Stop'
$study='\\Mac\Home\Developer\MIT-RT-26_27-Work\simulation_work\solidprop\carbon'
$run=Join-Path $study '.runtime\ring_cad_export_003'
New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
@{state='starting';utc=(Get-Date).ToUniversalTime().ToString('o');pid=$PID}|ConvertTo-Json|Set-Content (Join-Path $run 'state.json')
try {
 $dll='C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS (4)\api\redist\SolidWorks.Interop.sldworks.dll'
 Add-Type -Path $dll
 Add-Type -Path (Join-Path $study 'configs\ring_revision_20261204\cad_export_003\export.cs') -ReferencedAssemblies $dll
 $local=Join-Path $env:TEMP 'carbon_ring_cad_export_003'
 New-Item -ItemType Directory -Path $local -ErrorAction Stop | Out-Null
 Copy-Item (Join-Path $study 'inputs\geometry\end_rings_20261204\*.SLDPRT') $local
 $result=[RingExport]::Run($local,$local)
 Copy-Item (Join-Path $local '*.STEP') $run
 Copy-Item (Join-Path $local 'stages.txt') $run
 $result|ConvertTo-Json -Depth 12|Set-Content (Join-Path $run 'cad_export.json')
 @{state='complete';utc=(Get-Date).ToUniversalTime().ToString('o');pid=$PID}|ConvertTo-Json|Set-Content (Join-Path $run 'state.json')
} catch {
 ($_.Exception.ToString()+[Environment]::NewLine+($_|Out-String))|Set-Content (Join-Path $run 'error.txt')
 @{state='failed';utc=(Get-Date).ToUniversalTime().ToString('o');pid=$PID;error=$_.Exception.Message}|ConvertTo-Json|Set-Content (Join-Path $run 'state.json')
 exit 1
}
