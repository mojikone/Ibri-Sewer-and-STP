# W22: SC1-2056 after job 095 - infiltration on the created conduits (lib/W22Infil.cs), the three analyses again, exports
$case = 'SC1-2056'; $dst = 'C:\IbriWork\W22\IBRI_SC1-2056_W22.stsw'
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$out = "\\VBOXSVR\VBOX\bridge\out\w22\$case"; $log = New-Object IO.StringWriter
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($dst)
  $sc = @{}; foreach ($s in $m.Scenarios.Elements()) { $sc[$s.Label] = $s.Id }
  $sd = $sc["$case design"]; $log.WriteLine("design scenario $sd")
  [void][W22Infil]::Apply($m, $sd, $log)
  $m.Save()
  foreach ($k in @(@("$case design", $case), @("$case design at the 2031 peak", "$case-at-2031"), @("$case design at the 2036 peak", "$case-at-2036"))) {
    [Scen]::Run($m, $sc[$k[0]], $log); [Scen]::Export($m, $out, $k[1], $log) }
  $m.SetActiveScenario($m.Scenarios.Element($sd)); $m.Save(); $log.WriteLine('  saved ' + $dst); $m.Close()
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("$out\log_${case}_096.txt", $log.ToString())
$log.ToString()
