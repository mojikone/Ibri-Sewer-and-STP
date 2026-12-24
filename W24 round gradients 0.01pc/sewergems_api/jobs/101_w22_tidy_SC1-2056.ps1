# W22: the SC1-2056 model tidied for handover, saved as a new file IBRI_SC1-2056_R1 (engineer 2026-12-24: "remove all
# redundant scenarios, alternatives, etc."): only the base and the three SC1-2056 scenarios kept; the design's physical
# alternative merged into the base (lib/Flatten.cs, as W17 R1); the base scenario set to the design's loads and the
# ANALYSIS options; every unused alternative and calculation option deleted (lib/W22Tidy.cs); labels without internal
# tags; the four scenarios run and exported.
$src = 'C:\IbriWork\W22\IBRI_SC1-2056_W22.stsw'; $dst = 'C:\IbriWork\W22\IBRI_SC1-2056_R1.stsw'; $case = 'SC1-2056'
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$out = "\\VBOXSVR\VBOX\bridge\out\w22\$case\R1"; New-Item -ItemType Directory -Force $out | Out-Null
$log = New-Object IO.StringWriter
Get-ChildItem 'C:\IbriWork\W22' -Filter 'IBRI_SC1-2056_R1*' -ErrorAction SilentlyContinue | Remove-Item -Force
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($src); $m.SaveAs($dst)
  $dds = $m.DomainDataSet; $sm = $dds.ScenarioManager; $dst_ = $dds.DomainDataSetType()
  $keep = New-Object 'System.Collections.Generic.List[int]'; foreach ($i in 279818, 283226, 283227) { $keep.Add($i) }
  $m.SetActiveScenario($m.Scenarios.Element(279818))
  $log.WriteLine('== scenarios'); [W22Tidy]::Tidy($m, $keep, $log)
  $root = [Haestad.Domain.IScenario]$sm.Element(279744)
  $root.AlternativeID($dst_.AlternativeType('SanitaryLoading').Id, 279815)
  $root.CalculationOptionsID('DelawareProductEngine', 279786)
  $log.WriteLine('== physical merged into the base'); [Flatten]::MergeChain($m, 279814, $log)
  $log.WriteLine('== unused alternatives and options'); [W22Tidy]::Tidy($m, $keep, $log)
  $log.WriteLine('== labels')
  [Housekeeping]::RenameScenario($m, 279744, 'SC1-2056 base (2056 design flow)', $log)
  [Housekeeping]::RenameScenario($m, 279818, 'SC1-2056 design (2056 peak flow)', $log)
  [Housekeeping]::RenameScenario($m, 283226, 'SC1-2056 check at the 2031 peak flow', $log)
  [Housekeeping]::RenameScenario($m, 283227, 'SC1-2056 check at the 2036 peak flow', $log)
  [Housekeeping]::RenameAlternative($m, 'Physical', 6, 'SC1-2056 network', $log)
  foreach ($p in @(@(279771, '2056 loads'), @(279769, '2031 loads'), @(279800, '2036 loads'),
                   @(279815, 'SC1-2056 loads and transfers'), @(279816, 'SC1-2031 loads and transfers'), @(279817, 'SC1-2036 loads and transfers'))) {
    try { [Housekeeping]::RenameAlternative($m, 'SanitaryLoading', $p[0], $p[1], $log) } catch { $log.WriteLine('  rename ' + $p[0] + ': ' + $_.Exception.Message) } }
  [Housekeeping]::RenameCalcOptions($m, 'DelawareProductEngine', 279786, 'Analysis', $log)
  $m.Save()
  $log.WriteLine('== inventory after'); [W22Tidy]::Inventory($m, $log)
  $log.WriteLine('== analyses')
  foreach ($k in @(@(279744, "$case-base"), @(279818, $case), @(283226, "$case-at-2031"), @(283227, "$case-at-2036"))) { [Scen]::Run($m, $k[0], $log); [Scen]::Export($m, $out, $k[1], $log) }
  $m.SetActiveScenario($m.Scenarios.Element(279818)); $m.Save(); $log.WriteLine('  saved ' + $dst); $m.Close()
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("$out\log_tidy.txt", $log.ToString())
$log.ToString()
