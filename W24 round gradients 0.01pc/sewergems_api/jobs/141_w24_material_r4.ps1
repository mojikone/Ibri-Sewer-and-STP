# W24: revision R4 = R3 with the pipe material HDPE instead of Concrete (the catalogue entry and every pipe). Made from the delivered R3 on the share with
# its 24 result sets, in its own guest folder; saved, opened again, results looked for. Nothing on the share is changed here.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $t = Get-Date; $s = '\\VBOXSVR\Win10_shared_folder\IBRI Sewer\19 IBRI single model SC1-SC4 R3'; $W = 'C:\IbriWork\W24\R4'; $o = '\\VBOXSVR\VBOX\bridge\out\w24\r4'
$b3 = 'IBRI_Concept_SC1-SC4_R3.stsw'; $b4 = 'IBRI_Concept_SC1-SC4_R4.stsw'; $f = "$W\$b4"
function Say($x) { $log.WriteLine(('[{0,4:n0} s] {1}' -f ((Get-Date) - $t).TotalSeconds, $x)); [IO.File]::WriteAllText("$o\log_141.txt", $log.ToString()) }
New-Item -ItemType Directory -Force $W, $o | Out-Null; Get-ChildItem $W -File | Remove-Item -Force
Get-ChildItem $s -File -Filter "$b3*" | ForEach-Object { Copy-Item $_.FullName (Join-Path $W $_.Name.Replace($b3, $b4)) }; Say ("copied {0} files" -f @(Get-ChildItem $W -File).Count)
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); Say ("opened; scenarios with results {0}" -f @($m.Scenarios.Elements() | Where-Object { $_.HasResults }).Count)
  if ([W24Material]::Catalogue($m, 'Concrete', 'HDPE', $log) -ne 1) { throw 'not one catalogue entry' }
  $am = $m.DomainDataSet.AlternativeManager($m.DomainDataSet.DomainDataSetType().AlternativeType('Physical').Id); $left = 0
  foreach ($e in (@($am.Elements()) | Sort-Object { [int]$_.ParentID }, { [int]$_.Id })) { $left += [W24Material]::Pipes($m, [int]$e.Id, $e.Label, 'Concrete', 'HDPE', $log); Say $e.Label }
  if ($left) { throw "$left pipes are still Concrete" }
  $m.Save(); $m.Close(); Say 'saved, closed'
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); $all = @($m.Scenarios.Elements()); Say ("opened again; scenarios {0}, with results {1}" -f $all.Count, @($all | Where-Object { $_.HasResults }).Count)
  Say ('scenario members: ' + (($all[0] | Get-Member | Where-Object { $_.Name -match 'Result|Date|Stale|Valid|Comput' } | ForEach-Object { $_.Name }) -join ', '))
  foreach ($x in 'SC1-2056 design', 'SC4-2061-2031 analysis') { [FlexOut]::ExportScenario($m, $f, $x, $o, $log); Say "exported $x" }
  $m.Close(); Say 'MATERIAL OK'
} catch { Say ('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$bad = 0; $n = 0; foreach ($q in Get-ChildItem $s -File -Filter "$b3`_1_*") { $n++; if ((Get-FileHash $q.FullName).Hash -ne (Get-FileHash (Join-Path $W $q.Name.Replace($b3, $b4))).Hash) { $bad++ } }; Say "result files $n, different from R3: $bad"
Copy-Item "$f.sqlite" "$o\r4_check.sqlite" -Force; Say 'database copied out for the check'
$log.ToString()
