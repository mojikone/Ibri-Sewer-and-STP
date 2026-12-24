# W23: runs the listed scenarios of one copy of the single model and exports them (a worker process of w23_run.ps1)
param([string]$model, [string]$labels, [string]$out, [string]$tag)
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($model); $by = @{}
  foreach ($s in $m.DomainDataSet.ScenarioManager.Elements()) { $by[$s.Label] = [int]$s.Id }
  foreach ($l in $labels.Split(';')) {
    $id = $by[$l]; $m.SetActiveScenario($m.Scenarios.Element($id)); $a = [Scen]::Sizes($m)
    [Scen]::Run($m, $id, $log); if (-not $m.Scenarios.Element($id).HasResults) { throw "no results for '$l'" }; $b = [Scen]::Sizes($m); $n = 0; foreach ($k in $a.Keys) { if ($a[$k] -ne $b[$k]) { $n++ } }
    $log.WriteLine("  sizes changed by the run: $n"); if ($n) { throw "the run of '$l' changed $n sizes" }
    [Scen]::Export($m, $out, $l.Replace(' ', '_'), $log); $log.WriteLine("  DONE $l = $id"); [IO.File]::WriteAllText("$out\log_$tag.txt", $log.ToString())
  }
  $m.Save(); $m.Close(); $log.WriteLine('WORKER OK')
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("$out\log_$tag.txt", $log.ToString())
