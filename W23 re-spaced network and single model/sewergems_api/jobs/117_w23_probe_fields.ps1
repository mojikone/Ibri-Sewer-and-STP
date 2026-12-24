# read-only: every conduit and manhole field of one scenario, with the text SewerGEMS shows
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $f = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4.stsw'; $o = '\\VBOXSVR\VBOX\bridge\out\w23\flextables'
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $s = $m.DomainDataSet.ScenarioManager.Elements() | Where-Object { $_.Label -eq 'SC1-2056 design' }
  $m.SetActiveScenario($m.Scenarios.Element([int]$s.Id)); $x = New-Object FlexOut $m, ([int]$s.Id), $f; $c = @(); $h = @()
  foreach ($e in $m.Network.Conduits.Elements()) { if ('P1-P111', 'P1-P112', 'P1-P4667' -contains $e.Label) { $c += [int]$e.Id; $log.WriteLine("$($e.Id) $($e.Label)") } }
  foreach ($e in $m.Network.Manholes.Elements()) { if ('P1-M112', 'P1-M100' -contains $e.Label) { $h += [int]$e.Id; $log.WriteLine("$($e.Id) $($e.Label)") } }
  $x.Probe(3, [int[]]$c, "$o\conduit_fields.csv", $log); $x.Probe(1, [int[]]$h, "$o\manhole_fields.csv", $log); $m.Close()
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.ToString()
