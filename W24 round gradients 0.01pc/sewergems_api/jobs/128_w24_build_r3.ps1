# W24: revision R3 = R2 with the levels of the designs whose gradients are whole steps of 0.01 % (DN900 and larger keep 0.075 %). Only sizes and levels
# are set, by element name, in the 4 scenario alternatives and the 12 design-year ones; then the file is opened again and the 12 are read back.
if (Test-Path "\\VBOXSVR\Win10_shared_folder\IBRI Sewer\19 IBRI single model SC1-SC4 R3\IBRI_Concept_SC1-SC4_R3.stsw") { 'STOP: R3 is already delivered'; exit 1 }
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $in = '\\VBOXSVR\VBOX\bridge\in\w24'; $out = '\\VBOXSVR\VBOX\bridge\out\w24'; $W = 'C:\IbriWork\W24'; $a = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4_R2.stsw'; $f = "$W\IBRI_Concept_SC1-SC4_R3.stsw"; $t = Get-Date
function Say($x) { $log.WriteLine(('[{0,4:n0} s] {1}' -f ((Get-Date) - $t).TotalSeconds, $x)); [IO.File]::WriteAllText("$out\log_128.txt", $log.ToString()) }
New-Item -ItemType Directory -Force $W | Out-Null; Copy-Item $a $f -Force; Copy-Item "$a.sqlite" "$f.sqlite" -Force
$cases = foreach ($s in 1..4) { foreach ($y in 2051, 2056, 2061) { "SC$s-$y" } }
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $by = @{}; foreach ($s in $m.DomainDataSet.ScenarioManager.Elements()) { $by[$s.Label] = [int]$s.Id }
  foreach ($s in 'SC1', 'SC2', 'SC3', 'SC4') { $m.SetActiveScenario($m.Scenarios.Element($by[$s])); [W23Single]::SetCase($m, $in, "$s-2056", $log) }; Say 'scenario alternatives set'
  foreach ($c in $cases) { $m.SetActiveScenario($m.Scenarios.Element($by["$c design"])); [W23Single]::SetCase($m, $in, $c, $log); Say $c }
  $am = $m.DomainDataSet.AlternativeManager($m.DomainDataSet.DomainDataSetType().AlternativeType('Physical').Id); $left = 0
  foreach ($e in (@($am.Elements()) | Sort-Object { [int]$_.ParentID }, { [int]$_.Id })) { $left += [FlexOut]::FixDiameters($m, [int]$e.Id, $log) }; if ($left) { throw 'diameters left' }
  $m.SetActiveScenario($m.Scenarios.Element($by['SC1-2056 design'])); $m.Save(); $m.Close(); Say 'saved, closed'
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); Say 'opened again'
  foreach ($c in $cases) { $m.SetActiveScenario($m.Scenarios.Element($by["$c design"])); [W23Single]::CheckCase($m, $in, $c, $log) }
  $m.Close(); Say 'BUILD OK'
} catch { Say ('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
Say ("free on C: {0:n1} GB" -f ((Get-PSDrive C).Free / 1GB)); $log.ToString()
