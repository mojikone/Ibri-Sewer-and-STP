# W22: the five gravity joins of SC1-2056 built as sewers (lib/W22Joins.cs, engineer 2026-12-24), from R1 to a new file R2;
# infiltration on the new sewers (W22Infil); the four scenarios run and exported
$case = 'SC1-2056'; $src = 'C:\IbriWork\W22\IBRI_SC1-2056_R1.stsw'; $dst = 'C:\IbriWork\W22\IBRI_SC1-2056_R2.stsw'
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$out = "\\VBOXSVR\VBOX\bridge\out\w22\$case\R2"; New-Item -ItemType Directory -Force $out | Out-Null
$log = New-Object IO.StringWriter
Get-ChildItem 'C:\IbriWork\W22' -Filter 'IBRI_SC1-2056_R2*' -ErrorAction SilentlyContinue | Remove-Item -Force
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($src); $m.SaveAs($dst)
  $m.SetActiveScenario($m.Scenarios.Element(279818))
  $san = New-Object 'System.Collections.Generic.List[int]'; foreach ($i in 279815, 279816, 279817) { $san.Add($i) }
  [W22Joins]::Apply($m, '\\VBOXSVR\VBOX\bridge\in\final\SC1-2056\w22_joins.csv', $san, $log)
  [void][W22Infil]::Apply($m, 279818, $log)
  $m.Save()
  foreach ($k in @(@(279744, "$case-base"), @(279818, $case), @(283226, "$case-at-2031"), @(283227, "$case-at-2036"))) { [Scen]::Run($m, $k[0], $log); [Scen]::Export($m, $out, $k[1], $log) }
  [FinalBuild]::Check($m, "$out\readback_$case.csv", $log)
  $m.SetActiveScenario($m.Scenarios.Element(279818)); $m.Save(); $log.WriteLine('  saved ' + $dst); $m.Close()
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("$out\log_joins.txt", $log.ToString())
$log.ToString()
