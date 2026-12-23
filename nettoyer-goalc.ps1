# Ferme les compilateurs goalc de CE prototype dont le lanceur n'existe plus (ils gardent le port 8189).
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
foreach ($g in @(Get-CimInstance Win32_Process -Filter "Name='goalc.exe'")) {
  if (-not $g.CommandLine -or -not $g.CommandLine.Contains($root)) { continue }
  $parent = Get-CimInstance Win32_Process -Filter "ProcessId=$($g.ParentProcessId)"
  if ($parent -and $parent.CommandLine -match 'launch\.py') { continue }
  Write-Output "goalc orphelin ferme : $($g.ProcessId)"
  Stop-Process -Id $g.ProcessId -Force
}
exit 0
