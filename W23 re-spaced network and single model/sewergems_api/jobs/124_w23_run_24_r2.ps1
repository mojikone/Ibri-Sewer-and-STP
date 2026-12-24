# W23: the 24 analyses of revision R2 (tractive stress check off), eight at a time, each worker on its own copy (lib\w23_worker.ps1); each
# scenario's result files (<model>_1_<scenario id>*) then go next to the single model, which is opened to confirm it reads
# them. The two SC1-2056 runs come first in their worker.
if (-not ((Get-Content '\\VBOXSVR\VBOX\bridge\out\123_w23_r2_edit.txt') -match 'EDIT OK')) { 'STOP: 123_w23_r2_edit did not finish well'; exit 1 }
$W = 'C:\IbriWork\W23'; $f = "$W\IBRI_Concept_SC1-SC4_R2.stsw"; $out = '\\VBOXSVR\VBOX\bridge\out\w23\runs_r2'; New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem $out -File | Remove-Item -Force; $t = Get-Date
"free on C: {0:n1} GB; model {1:n0} MB" -f ((Get-PSDrive C).Free / 1GB), ((Get-ChildItem "$f*" | Measure-Object Length -Sum).Sum / 1MB)
$G = [ordered]@{ w1 = 'SC1-2056 design', 'SC1-2056-2031 analysis', 'SC3-2061-2031 analysis'; w2 = 'SC1-2051 design', 'SC1-2051-2031 analysis', 'SC4-2056-2031 analysis'; w3 = 'SC1-2061 design', 'SC1-2061-2031 analysis', 'SC4-2051-2031 analysis'; w4 = 'SC2-2056 design', 'SC2-2056-2031 analysis', 'SC4-2061-2031 analysis'; w5 = 'SC2-2051 design', 'SC2-2051-2031 analysis', 'SC3-2061 design'; w6 = 'SC2-2061 design', 'SC2-2061-2031 analysis', 'SC4-2056 design'; w7 = 'SC3-2056 design', 'SC3-2056-2031 analysis', 'SC4-2051 design'; w8 = 'SC3-2051 design', 'SC3-2051-2031 analysis', 'SC4-2061 design' }
$ps = foreach ($s in $G.Keys) {
  Copy-Item $f "$W\run_$s.stsw" -Force; Copy-Item "$f.sqlite" "$W\run_$s.stsw.sqlite" -Force
  $l = $G[$s] -join ';'
  Start-Process powershell -PassThru -WindowStyle Hidden -ArgumentList '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', '\\VBOXSVR\VBOX\bridge\lib\w23_worker.ps1', '-model', "$W\run_$s.stsw", '-labels', "`"$l`"", '-out', $out, '-tag', $s
}
for ($i = 0; $i -lt 48 -and ($ps | Where-Object { -not $_.HasExited }); $i++) { Start-Sleep 5 }
'memory per worker, GB: ' + (($ps | ForEach-Object { '{0:n1}' -f ((Get-Process -Id $_.Id -ErrorAction SilentlyContinue).WorkingSet64 / 1GB) }) -join ', ')
$ps | Wait-Process -ErrorAction SilentlyContinue; "workers finished in {0:n0} s" -f ((Get-Date) - $t).TotalSeconds
foreach ($s in $G.Keys) {
  if (-not ((Get-Content "$out\log_$s.txt") -match 'WORKER OK')) { "worker $s FAILED"; continue }
  Get-ChildItem $W -Filter "run_$s.stsw_1_*" | ForEach-Object { Copy-Item $_.FullName (Join-Path $W ($_.Name -replace "^run_$s\.stsw", 'IBRI_Concept_SC1-SC4_R2.stsw')) -Force }
  Get-ChildItem $W -Filter "run_$s.stsw*" | Remove-Item -Force
}
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $n = 0
  foreach ($s in $m.DomainDataSet.ScenarioManager.Elements()) {
    if ($s.Label -notmatch 'design|analysis') { continue }
    $e = $m.Scenarios.Element($s.Id); $m.SetActiveScenario($e); $q = 0; foreach ($c in $m.Network.Conduits.Elements()) { $v = $c.Results.Flow(); if ($v -gt $q) { $q = $v } }
    '  {0}: has results {1}, largest flow {2:n0} m3/d' -f $s.Label, $e.HasResults, $q; if ($e.HasResults -and $q -gt 0) { $n++ }
  }
  "$n of 24 scenarios read their results in the single model"; $m.Close()
} catch { 'FAILED: ' + $_.Exception.ToString() } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
"total {0:n0} s" -f ((Get-Date) - $t).TotalSeconds
