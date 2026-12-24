# W23: the single SewerGEMS file of the 12 concept designs (tree approved by the engineer, 2026-12-24), from R4 (the year
# loads and the modeller's network; nothing kept from R3): the re-spaced layout, lifts and joins once, in the base physical
# alternative; plot loads of 2031/2051/2056/2061 and under each the added flows of SC1-SC4; physical SC1-SC4, each with its
# three design years; 28 scenarios; everything else deleted; opened again and every case read back. No analysis here.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$in = '\\VBOXSVR\VBOX\bridge\in\w23'; $out = '\\VBOXSVR\VBOX\bridge\out\w23'; $dst = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4.stsw'
$scen = [string[]]('SC1', 'SC2', 'SC3', 'SC4'); $years = '2051', '2056', '2061'; $YA = [ordered]@{ '2031' = 279769; '2051' = 279770; '2056' = 279771; '2061' = 279772 }
$log = New-Object IO.StringWriter; $T0 = Get-Date
function Say($x) { $log.WriteLine(('[{0,4:n0} s] {1}' -f ((Get-Date) - $T0).TotalSeconds, $x)); [IO.File]::WriteAllText("$out\log_109.txt", $log.ToString()) }
function Dict($h) { $d = New-Object 'System.Collections.Generic.Dictionary[string,int]'; foreach ($k in $h.Keys) { $d[$k] = [int]$h[$k] }; , $d }
Get-ChildItem 'C:\IbriWork\W23' -File | Where-Object { $_.Name -match '^(probe|par[12]|IBRI_Concept_SC1-SC4)\.' } | Remove-Item -Force
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open('C:\IbriWork\W18\IBRI_W18_R4.stsw'); $m.SaveAs($dst)
  $dds = $m.DomainDataSet; $dt = $dds.DomainDataSetType(); $sm = $dds.ScenarioManager; $none = New-Object 'System.Collections.Generic.List[int]'
  $pm = $dds.AlternativeManager($dt.AlternativeType('Physical').Id); $am = $dds.AlternativeManager($dt.AlternativeType('SanitaryLoading').Id)
  $B = 279744; $AN = 279786; $DE = 31; $m.SetActiveScenario($m.Scenarios.Element($B))
  Say '== layout, lifts and joins (sizes and levels of SC1-2056)'
  $c0 = "$in\SC1-2056"; $map = [W23Single]::Layout($m, $c0, "$in\superseded_manholes.csv", $log); Say 'layout in'
  $mi = [W22Build]::Remap($c0, $map, $log); Copy-Item "$in\no_joins.csv" "$mi\joins.csv" -Force
  [FinalBuild]::Apply($m, $mi, $log)
  [W23Single]::RemapFile("$in\joins_full.csv", "$mi\joins_full.csv", [string[]]('outfall_id', 'receiver_id', 'template_conduit', 'template_manhole'), $map)
  [W22Joins]::Apply($m, "$mi\joins_full.csv", $none, $log); [void][W22Infil]::Apply($m, $B, $log); $m.Save(); Say 'stations in, saved'; [void][W23Single]::SwitchOffLoose($m, $log)
  Say '== loads'
  $yl = New-Object 'System.Collections.Generic.List[int]'; foreach ($y in $YA.Keys) { [YearLoads]::SetYear($m, $YA[$y], 279741, "$in\manhole_loads.csv", "Q_$y", $log); $am.Element($YA[$y]).Label = $y; $yl.Add($YA[$y]) }
  [W22Clean]::Run($m, $B, $yl, $log); $L = @{}
  foreach ($y in $YA.Keys) { $r = [W23Single]::AddedFlows($m, $YA[$y], $y, $scen, "$in\added_flows.csv", $log); foreach ($s in $scen) { $L["$s-$y"] = $r[$s] } }
  $sm.CalculationOptionsManager('DelawareProductEngine').Element($AN).Label = 'Analysis'; $sm.CalculationOptionsManager('DelawareProductEngine').Element($DE).Label = 'Design'
  $m.Save(); Say 'loads in, saved'
  Say '== physical alternatives and scenarios'
  $P = @{ 'SC1' = 6 }; $R = @{ 'SC1' = $B }
  foreach ($s in 'SC2', 'SC3', 'SC4') { $P[$s] = [int]$pm.Copy(6); $R[$s] = [int]$sm.Copy($B) }
  foreach ($s in $scen) { $pm.Element($P[$s]).Label = $s; $e = $sm.Element($R[$s]); $e.Label = $s; $e.AlternativeID('Physical', $P[$s]); $e.AlternativeID('SanitaryLoading', $L["$s-2056"]); $e.CalculationOptionsID('DelawareProductEngine', $AN) }
  $keep = New-Object 'System.Collections.Generic.List[int]'; $D = [ordered]@{}
  foreach ($s in $scen) {
    $keep.Add($R[$s]); if ($s -ne 'SC1') { $m.SetActiveScenario($m.Scenarios.Element($R[$s])); [W23Single]::SetCase($m, $in, "$s-2056", $log) }
    $first = 0
    foreach ($y in $years) {
      $c = "$s-$y"; if ($first) { $pa = [int]$pm.Copy($first) } else { $pa = [int]$pm.Add($P[$s]); $first = $pa }; $pm.Element($pa).Label = $c
      $D[$c] = [Scen]::ChildScenario($m, $R[$s], "$c design", (Dict @{ Physical = $pa; SanitaryLoading = $L[$c] }), $AN, $log); $keep.Add($D[$c])
      $m.SetActiveScenario($m.Scenarios.Element($D[$c])); [W23Single]::SetCase($m, $in, $c, $log)
      $keep.Add([Scen]::ChildScenario($m, $D[$c], "$c-2031 analysis", (Dict @{ SanitaryLoading = $L["$s-2031"] }), $AN, $log))
    }
    $m.Save(); Say "$s in, saved"
  }
  Say '== tidy'
  $kc = New-Object 'System.Collections.Generic.List[int]'; $kc.Add($AN); $kc.Add($DE); [W22Tidy]::Tidy($m, $keep, $kc, $log)
  $m.SetActiveScenario($m.Scenarios.Element($D['SC1-2056'])); $m.Save(); $m.Close(); Say 'saved, closed'
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($dst); Say '== opened again'; [W22Tidy]::Inventory($m, $log)
  foreach ($c in $D.Keys) { $m.SetActiveScenario($m.Scenarios.Element($D[$c])); [W23Single]::CheckCase($m, $in, $c, $log); [FinalBuild]::Check($m, "$out\readback_$c.csv", $log) }
  foreach ($y in $YA.Keys) { $r = New-Object 'System.Collections.Generic.Dictionary[string,int]'; foreach ($s in $scen) { $r[$s] = $L["$s-$y"] }; [W23Single]::ReadBack($m, $YA[$y], $y, $r, "$in\added_flows.csv", $log) }
  ($m.Network.Manholes.Elements() | ForEach-Object { '{0},{1},{2}' -f $_.Id, $_.Label, $_.Input.IsActive }) | Set-Content "$out\manholes_in_model.csv"
  $m.Close(); Say 'BUILD OK'
} catch { Say ('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.ToString()
