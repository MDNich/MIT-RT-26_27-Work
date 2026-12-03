param([Parameter(Mandatory=$true)][string]$RunId)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if ($RunId -notmatch '^acp_probe_[0-9]{3}$') { throw 'Unexpected run identifier' }
$active=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -match '^(ACP|ANSYS[0-9]*|MAPDL)\.exe$'})
if ($active.Count) { throw 'A native ANSYS process is already active; reconcile it before dispatch' }
$study='\\Mac\Home\Developer\MIT-RT-26_27-Work\simulation_work\solidprop\carbon'
$run=Join-Path $study ('.runtime\'+$RunId)
if (Test-Path $run) { throw 'Run already exists; preserve it and reconcile before retrying' }
$exe='C:\Program Files\ANSYS Inc\v261\ACP\ACP.exe'
if (!(Test-Path $exe)) { throw 'ACP executable missing' }
New-Item -ItemType Directory -Path $run | Out-Null
Copy-Item (Join-Path $study 'model\acp_runtime_probe.py') (Join-Path $run 'probe.py')
Copy-Item (Join-Path $study 'runs\mapdl_probe_002\booster_reference.cdb') (Join-Path $run 'booster_reference.cdb')
$receipt=@{run_id=$RunId;start_utc=(Get-Date).ToUniversalTime().ToString('o');engineering_solve=$false;source_sha256=(Get-FileHash (Join-Path $run 'probe.py')).Hash;state='launch-intent'}
$receipt | ConvertTo-Json | Set-Content (Join-Path $run 'launch.json')
$p=Start-Process -FilePath $exe -ArgumentList @('-b','1','-t','2','-o',('"'+$run+'\acp.log"'),('"'+$run+'\probe.py"')) -WorkingDirectory $run -PassThru -RedirectStandardOutput (Join-Path $run 'stdout.txt') -RedirectStandardError (Join-Path $run 'stderr.txt')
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
