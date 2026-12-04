$ErrorActionPreference='Stop'
$study='\\Mac\Home\Developer\MIT-RT-26_27-Work\simulation_work\solidprop\carbon'
$run=Join-Path $study '.runtime\ring_cad_export_004'
New-Item -ItemType Directory -Path $run -ErrorAction Stop | Out-Null
@{state='starting';utc=(Get-Date).ToUniversalTime().ToString('o');pid=$PID}|ConvertTo-Json|Set-Content (Join-Path $run 'state.json')
try {
 $dll='C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS (4)\api\redist\SolidWorks.Interop.sldworks.dll'
 $exe=Join-Path $run 'export.exe'
 & 'C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe' /nologo /platform:x64 /target:exe "/out:$exe" "/reference:$dll" /reference:System.Web.Extensions.dll (Join-Path $study 'configs\ring_revision_20261204\cad_export_004\export.cs') 2>&1 | Set-Content (Join-Path $run 'compile.txt')
 if($LASTEXITCODE -ne 0){throw 'Compile failed'}
 Copy-Item $dll $run
 & $exe (Join-Path $study 'inputs\geometry\end_rings_20261204') $run
 if($LASTEXITCODE -ne 0){throw 'x64 export failed; inspect native_error.txt'}
 @{state='complete';utc=(Get-Date).ToUniversalTime().ToString('o');pid=$PID}|ConvertTo-Json|Set-Content (Join-Path $run 'state.json')
} catch {
 ($_.Exception.ToString()+[Environment]::NewLine+($_|Out-String))|Set-Content (Join-Path $run 'error.txt')
 @{state='failed';utc=(Get-Date).ToUniversalTime().ToString('o');pid=$PID;error=$_.Exception.Message}|ConvertTo-Json|Set-Content (Join-Path $run 'state.json')
 exit 1
}
