param([Parameter(Mandatory=$true)][string]$RunId,[ValidateSet('mapdl','acp')][string]$Kind='mapdl')
$ErrorActionPreference='Stop'
$study='\\Mac\Home\Developer\MIT-RT-26_27-Work\simulation_work\solidprop\carbon'
if ($RunId -notmatch '^[a-z][a-z0-9_]+$') {throw 'Invalid run ID'}
$inputDir=Join-Path $study ('configs\ring_revision_20261204\'+$RunId)
$run=Join-Path $study ('.runtime\'+$RunId)
if (!(Test-Path $inputDir)) {throw 'Missing sealed inputs'}
if (Test-Path $run) {throw 'Existing run: reconcile, never duplicate'}
$lockPath=Join-Path $study '.runtime\first_run_dispatch.lock'
$lock=[System.IO.File]::Open($lockPath,[System.IO.FileMode]::OpenOrCreate,[System.IO.FileAccess]::ReadWrite,[System.IO.FileShare]::None)
try {
 $active=@(Get-CimInstance Win32_Process | Where-Object {$_.Name -match '^(ACP|ANSYS[0-9]*|MAPDL)\.exe$'})
 if ($active.Count) {throw 'Active native process: reconcile before dispatch'}
 if ((Get-PSDrive C).Free -lt 20e9) {throw 'Guest reserve below 20 GB'}
 New-Item -ItemType Directory -Path $run | Out-Null
 Copy-Item (Join-Path $inputDir '*') $run -Recurse
 $record=@{run_id=$RunId;kind=$Kind;state='launch-intent';start_utc=(Get-Date).ToUniversalTime().ToString('o');guest_free_bytes=(Get-PSDrive C).Free;inputs=@(Get-ChildItem $inputDir -File | ForEach-Object {@{name=$_.Name;sha256=(Get-FileHash $_.FullName).Hash}})}
 $record | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $run 'launch.json')
 if ($Kind -eq 'acp') {
  $exe='C:\Program Files\ANSYS Inc\v261\ACP\ACP.exe'
  $arguments=@('-b','1','-t','2','-o',('"'+$run+'\acp.log"'),('"'+$run+'\model.py"'))
 } else {
  $exe='C:\Program Files\ANSYS Inc\v261\ansys\bin\winx64\ANSYS261.exe'
  $arguments=@('-b','-smp','-np','2','-j','case','-i','model.inp','-o','case.out')
  $env:ANS_CONSEC='YES'
 }
 $p=Start-Process -FilePath $exe -WorkingDirectory $run -ArgumentList $arguments -PassThru -RedirectStandardOutput (Join-Path $run 'stdout.txt') -RedirectStandardError (Join-Path $run 'stderr.txt')
 $null=$p.Handle
 $record.pid=$p.Id; $record.state='dispatched'
 $record | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $run 'launch.json')
 $p.WaitForExit(); $p.Refresh()
 $record.exit_code=$p.ExitCode; $record.state='exited'; $record.end_utc=(Get-Date).ToUniversalTime().ToString('o')
 $record | ConvertTo-Json -Depth 5 | Set-Content (Join-Path $run 'terminal.json')
 $record | ConvertTo-Json -Depth 5
} finally {$lock.Dispose()}
