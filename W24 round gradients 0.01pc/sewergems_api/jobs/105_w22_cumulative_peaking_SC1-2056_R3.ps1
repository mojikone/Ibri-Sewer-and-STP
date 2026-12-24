# W22 (M23, engineer 2026-12-24 "rerun as this is the right action"): the engine now peaks across the gravity joins;
# its new sizes and inverts set on R2 (FinalBuild.Apply on in\final\SC1-2056\update_cp: conduits, manholes, outfalls,
# the five join manholes and sewers; no lifts or joins created), saved as R3; the four scenarios run and exported
$case = 'SC1-2056'; $src = 'C:\IbriWork\W22\IBRI_SC1-2056_R2.stsw'; $dst = 'C:\IbriWork\W22\IBRI_SC1-2056_R3.stsw'
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$out = "\\VBOXSVR\VBOX\bridge\out\w22\$case\R3"; New-Item -ItemType Directory -Force $out | Out-Null
$log = New-Object IO.StringWriter
Get-ChildItem 'C:\IbriWork\W22' -Filter 'IBRI_SC1-2056_R3*' -ErrorAction SilentlyContinue | Remove-Item -Force
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($src); $m.SaveAs($dst)
  $m.SetActiveScenario($m.Scenarios.Element(279818))
  [FinalBuild]::Apply($m, '\\VBOXSVR\VBOX\bridge\in\final\SC1-2056\update_cp', $log)
  $m.Save()
  foreach ($k in @(@(279744, "$case-base"), @(279818, $case), @(283226, "$case-at-2031"), @(283227, "$case-at-2036"))) { [Scen]::Run($m, $k[0], $log); [Scen]::Export($m, $out, $k[1], $log) }
  $m.SetActiveScenario($m.Scenarios.Element(279818)); $m.Save(); $log.WriteLine('  saved ' + $dst); $m.Close()
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("$out\log_update.txt", $log.ToString())
$log.ToString()
