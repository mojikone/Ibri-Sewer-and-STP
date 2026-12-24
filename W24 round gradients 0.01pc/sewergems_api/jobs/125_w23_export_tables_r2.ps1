# W23: conduit and manhole tables of the 24 scenarios of R2, each value with the text SewerGEMS shows. Read-only on the model.
if (-not ((Get-Content '\\VBOXSVR\VBOX\bridge\out\124_w23_run_24_r2.txt') -match '24 of 24 scenarios read')) { 'STOP: 124_w23_run_24_r2 did not finish well'; exit 1 }
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $f = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4_R2.stsw'; $o = '\\VBOXSVR\VBOX\bridge\out\w23\tables_r2'; New-Item -ItemType Directory -Force $o | Out-Null; $t = Get-Date
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f)
  foreach ($c in 'SC1-2056', 'SC1-2051', 'SC1-2061', 'SC2-2051', 'SC2-2056', 'SC2-2061', 'SC3-2051', 'SC3-2056', 'SC3-2061', 'SC4-2051', 'SC4-2056', 'SC4-2061') {
    foreach ($s in "$c design", "$c-2031 analysis") { [FlexOut]::ExportScenario($m, $f, $s, $o, $log); [IO.File]::WriteAllText("$o\log.txt", $log.ToString()) } }
  $m.Close(); $log.WriteLine('EXPORT OK')
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.WriteLine(("total {0:n0} s" -f ((Get-Date) - $t).TotalSeconds)); $log.ToString()
