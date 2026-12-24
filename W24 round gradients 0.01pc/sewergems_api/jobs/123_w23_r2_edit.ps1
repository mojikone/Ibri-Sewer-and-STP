# W23: revision R2 = R1 with SewerGEMS's tractive stress check off and a note on the sewers laid out but not designed. No results are copied: job 124 runs them again.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $W = 'C:\IbriWork\W23'; $a = "$W\IBRI_Concept_SC1-SC4_R1.stsw"; $f = "$W\IBRI_Concept_SC1-SC4_R2.stsw"; $t = Get-Date
if (Test-Path "\\VBOXSVR\Win10_shared_folder\IBRI Sewer\18 IBRI single model SC1-SC4 R2\IBRI_Concept_SC1-SC4_R2.stsw") { 'STOP: R2 is already delivered'; exit 1 }
Copy-Item $a $f -Force; Copy-Item "$a.sqlite" "$f.sqlite" -Force
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $s = @($m.Scenarios.Elements() | Where-Object { $_.Label -eq 'SC1-2056 design' })[0]; $m.SetActiveScenario($s)
  [W23R2]::StressCheckOff($m, $log); [W23R2]::NotDesigned($m, '\\VBOXSVR\VBOX\bridge\out\w23\not_designed.csv', $log); $m.Save(); $m.Close()
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $n = @($m.Network.Conduits.Elements() | Where-Object { "$($_.Notes)".StartsWith([W23R2]::Reason) }).Count; $k = @($m.Network.Manholes.Elements() | Where-Object { "$($_.Notes)".StartsWith([W23R2]::Reason) }).Count
  $log.WriteLine("  read back after reopening: $n pipes and $k manholes carry the note"); $m.Close(); $log.WriteLine('EDIT OK')
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.WriteLine(("free on C: {0:n1} GB; total {1:n0} s" -f ((Get-PSDrive C).Free / 1GB), ((Get-Date) - $t).TotalSeconds)); $log.ToString()
