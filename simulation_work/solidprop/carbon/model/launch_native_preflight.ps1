param([Parameter(Mandatory=$true)][string]$RunId)
$ErrorActionPreference='Stop'
if ($RunId -notmatch '^mapdl_probe_[0-9]{3}$') {throw 'Unexpected run identifier'}
$active=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -match '^(ACP|ANSYS[0-9]*|MAPDL)\.exe$'})
if ($active.Count) {throw 'Native ANSYS process active; reconcile before dispatch'}
$study='\\Mac\Home\Developer\MIT-RT-26_27-Work\simulation_work\solidprop\carbon'
$run=Join-Path $study ('.runtime\'+$RunId)
if (Test-Path $run) {throw 'Preserve existing run directory'}
if ((Get-PSDrive C).Free -lt 20e9) {throw 'Less than 20 GB guest reserve'}
$exe='C:\Program Files\ANSYS Inc\v261\ansys\bin\winx64\ANSYS261.exe'
if (!(Test-Path $exe)) {throw 'Native executable missing'}
New-Item -ItemType Directory -Path $run | Out-Null
Copy-Item (Join-Path $study 'model\native_preflight.inp') (Join-Path $run 'model.inp')
$receipt=@{run_id=$RunId;start_utc=(Get-Date).ToUniversalTime().ToString('o');kind='synthetic thermal benchmark and reference mesh';source_sha256=(Get-FileHash (Join-Path $run 'model.inp')).Hash;state='launch-intent'}
$receipt | ConvertTo-Json | Set-Content (Join-Path $run 'launch.json')
$env:ANS_CONSEC='YES'
$p=Start-Process -FilePath $exe -ArgumentList @('-b','-smp','-np','2','-j','probe','-i','model.inp','-o','probe.out') -WorkingDirectory $run -PassThru -RedirectStandardOutput (Join-Path $run 'stdout.txt') -RedirectStandardError (Join-Path $run 'stderr.txt')
$null=$p.Handle
$receipt.pid=$p.Id
$receipt.state='dispatched'
$receipt | ConvertTo-Json | Set-Content (Join-Path $run 'launch.json')
$p.WaitForExit()
$p.Refresh()
$receipt.exit_code=$p.ExitCode
$receipt.state='exited'
$receipt.end_utc=(Get-Date).ToUniversalTime().ToString('o')
$receipt | ConvertTo-Json | Set-Content (Join-Path $run 'terminal.json')
$receipt | ConvertTo-Json
