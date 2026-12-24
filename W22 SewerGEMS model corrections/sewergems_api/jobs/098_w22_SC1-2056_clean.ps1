# W22: SC1-2056 model clean-up (lib/W22Clean.cs): 4 % slope limit, lift stubs at 1 %, zero-unit load rows; three analyses
$case = 'SC1-2056'; $dst = 'C:\IbriWork\W22\IBRI_SC1-2056_W22.stsw'
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$out = "\\VBOXSVR\VBOX\bridge\out\w22\$case"; $log = New-Object IO.StringWriter
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($dst)
  $sm = $m.DomainDataSet.ScenarioManager; $sc = @{}; foreach ($s in $sm.Elements()) { $sc[$s.Label] = $s }
  $keys = @(@("$case design", $case), @("$case design at the 2031 peak", "$case-at-2031"), @("$case design at the 2036 peak", "$case-at-2036"))
  $san = New-Object 'System.Collections.Generic.List[int]'; foreach ($k in $keys) { $san.Add($sc[$k[0]].AlternativeID('SanitaryLoading')) }
  $sd = $sc["$case design"].Id; $m.SetActiveScenario($m.Scenarios.Element($sd))
  [W22Clean]::Run($m, $sd, $san, $log)
  $m.Save()
  foreach ($k in $keys) { [Scen]::Run($m, $sc[$k[0]].Id, $log); [Scen]::Export($m, $out, $k[1], $log) }
  [FinalBuild]::Check($m, "$out\readback_$case.csv", $log)
  $m.SetActiveScenario($m.Scenarios.Element($sd)); $m.Save(); $log.WriteLine('  saved ' + $dst); $m.Close()
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("$out\log_${case}_098.txt", $log.ToString())
$log.ToString()
