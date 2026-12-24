# W24: second trial, only the sewers not designed (drawn length) of the new export (outfalls, sewers not designed) on R2, read-only, to a scratch folder
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $f = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4_R2.stsw'; $o = '\\VBOXSVR\VBOX\bridge\out\w24\trial_tables'; New-Item -ItemType Directory -Force $o | Out-Null
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $m.SetActiveScenario(@($m.Scenarios.Elements() | Where-Object { $_.Label -eq 'SC1-2056 design' })[0])
  [FlexOut]::ExportNotDesigned($m, $f, $o, $log); $m.Close(); $log.WriteLine('EXPORT OK')
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.WriteLine(("free on C: {0:n1} GB" -f ((Get-PSDrive C).Free / 1GB))); $log.ToString()
