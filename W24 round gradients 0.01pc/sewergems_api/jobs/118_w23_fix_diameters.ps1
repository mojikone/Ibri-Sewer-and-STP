# W23: revision R1 of the single model. The diameter kept in the pipe record beside the catalogue size was an old one on about 1,800
# pipes per design; the engine uses the catalogue size, but the tables showed the old diameter, capacity and depth/rise.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $W = 'C:\IbriWork\W23'; $f = "$W\IBRI_Concept_SC1-SC4_R1.stsw"; $o = '\\VBOXSVR\VBOX\bridge\out\w23\flextables'; $t = Get-Date
Get-ChildItem $W -File -Filter 'IBRI_Concept_SC1-SC4.stsw*' | Where-Object { $_.Name -notlike '*.bak' } | ForEach-Object { Copy-Item $_.FullName (Join-Path $W ($_.Name -replace '^IBRI_Concept_SC1-SC4\.stsw', 'IBRI_Concept_SC1-SC4_R1.stsw')) -Force }
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $am = $m.DomainDataSet.AlternativeManager($m.DomainDataSet.DomainDataSetType().AlternativeType('Physical').Id); $left = 0
  foreach ($a in (@($am.Elements()) | Sort-Object { [int]$_.ParentID }, { [int]$_.Id })) { $log.WriteLine("$($a.Label)"); $left += [FlexOut]::FixDiameters($m, [int]$a.Id, $log) }
  $log.WriteLine(("[{0:n0} s] pipes still different in all alternatives: {1}" -f ((Get-Date) - $t).TotalSeconds, $left)); if ($left) { throw "diameters left" }; $m.Save()
  $s = $m.DomainDataSet.ScenarioManager.Elements() | Where-Object { $_.Label -eq 'SC1-2056 design' }
  $m.SetActiveScenario($m.Scenarios.Element([int]$s.Id)); $log.WriteLine("results still there after the change: $($m.Scenarios.Element([int]$s.Id).HasResults)"); $x = New-Object FlexOut $m, ([int]$s.Id), $f; $c = @(); $h = @()
  foreach ($e in $m.Network.Conduits.Elements()) { if ('P1-P111', 'P1-P112', 'P1-P4667' -contains $e.Label) { $c += [int]$e.Id; $log.WriteLine("$($e.Id) $($e.Label)") } }
  foreach ($e in $m.Network.Manholes.Elements()) { if ('P1-M112', 'P1-M100' -contains $e.Label) { $h += [int]$e.Id; $log.WriteLine("$($e.Id) $($e.Label)") } }
  $xml = [string[]]("$o\factory_predefined.xml", "$o\factory_attribute.xml"); $x.Probe(3, [int[]]$c, "$o\conduit_fields.csv", $xml, $log); $x.Probe(1, [int[]]$h, "$o\manhole_fields.csv", $xml, $log); $m.Close(); $log.WriteLine('FIX OK')
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.WriteLine(("total {0:n0} s" -f ((Get-Date) - $t).TotalSeconds)); $log.ToString()
