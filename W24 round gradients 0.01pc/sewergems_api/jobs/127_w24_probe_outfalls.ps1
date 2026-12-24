# W24: read-only on R2: every field SewerGEMS can show for an outfall, with its text, to choose the outfall table of the workbook
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $f = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4_R2.stsw'; $o = '\\VBOXSVR\VBOX\bridge\out\w24'; $x0 = '\\VBOXSVR\VBOX\bridge\out\w23\flextables'
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $s = @($m.DomainDataSet.ScenarioManager.Elements() | Where-Object { $_.Label -eq 'SC1-2056 design' })[0]
  $m.SetActiveScenario($m.Scenarios.Element([int]$s.Id)); $x = New-Object FlexOut $m, ([int]$s.Id), $f; $h = @()
  foreach ($e in $m.Network.Outfalls.Elements()) { $log.WriteLine("$($e.Id) '$($e.Label)' active $($e.Input.IsActive) notes '$($e.Notes)'"); if ('P1', 'P2', 'P1L1-OUT' -contains $e.Label) { $h += [int]$e.Id } }
  $ty = 0; foreach ($k in 1..200) { try { if ($m.DomainDataSet.DomainElementManager($k).ElementIDs().Contains($h[0])) { $ty = $k; break } } catch { } }; $log.WriteLine("outfall element type $ty")
  $x.Probe($ty, [int[]]$h, "$o\outfall_fields.csv", [string[]]("$x0\factory_predefined.xml", "$x0\factory_attribute.xml"), $log); $m.Close(); $log.WriteLine('PROBE OK')
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.ToString()
