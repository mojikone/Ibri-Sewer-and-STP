# W23 R1: how the manhole load input is displayed (unit, decimals). Read-only.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$f = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4_R1.stsw'
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $s = @($m.Scenarios.Elements() | Where-Object { $_.Label -eq 'SC1-2056 design' })[0]; $m.SetActiveScenario($s)
  $x = New-Object FlexOut $m, $s.Id, $f; $ids = New-Object 'System.Collections.Generic.List[int]'; $m.Network.Manholes.Elements() | Where-Object { $_.Input.IsActive } | Select-Object -First 40 | ForEach-Object { $ids.Add($_.Id) }
  $x.LoadInput($ids, 6); $m.Close()
} catch { 'FAILED: ' + $_.Exception.ToString() } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
