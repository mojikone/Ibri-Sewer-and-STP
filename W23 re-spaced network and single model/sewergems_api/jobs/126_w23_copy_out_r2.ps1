# W23: R2 with its 24 result sets to a new folder on the model share, checked by hash; then a scratch copy of the delivered file is opened
# and two scenarios are exported again, to compare on the host with the tables the workbooks were made from. Nothing on the share is changed.
if (-not ((Get-Content '\\VBOXSVR\VBOX\bridge\out\125_w23_export_tables_r2.txt') -match 'EXPORT OK')) { 'STOP: 125_w23_export_tables_r2 did not finish well'; exit 1 }
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$b = 'IBRI_Concept_SC1-SC4_R2.stsw'; $src = 'C:\IbriWork\W23'; $d = '\\VBOXSVR\Win10_shared_folder\IBRI Sewer\18 IBRI single model SC1-SC4 R2'; $t = "$src\check_share_r2"; $o = '\\VBOXSVR\VBOX\bridge\out\w23\tables_share_r2'
if (Test-Path "$d\$b") { 'STOP: the file is already there'; exit 1 }
New-Item -ItemType Directory -Force $d, $t, $o | Out-Null; $log = New-Object IO.StringWriter
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open("$src\$b"); $ids = @($m.Scenarios.Elements() | Where-Object { $_.HasResults } | ForEach-Object { $_.Id }); $m.Close(); "scenarios with results: $($ids.Count)"
  $files = Get-ChildItem $src -File -Filter "$b*" | Where-Object { $_.Name -eq $b -or $_.Name -eq "$b.sqlite" -or ($_.Name -match '_1_(\d+)[-.]' -and $ids -contains [int]$Matches[1]) }
  $n = 0; $bad = 0; $mb = 0
  foreach ($f in $files) { Copy-Item $f.FullName $d; $n++; $mb += $f.Length / 1MB; if ((Get-FileHash $f.FullName).Hash -ne (Get-FileHash (Join-Path $d $f.Name)).Hash) { $bad++; "DIFFERENT $($f.Name)" } }
  "{0} files, {1:n0} MB, {2} different" -f $n, $mb, $bad
  $left = Get-ChildItem $src -File -Filter "$b*" | Where-Object { $files.Name -notcontains $_.Name } | ForEach-Object { $_.Name }; 'left in the guest: ' + ($left -join ', ')
  Copy-Item "$d\$b*" $t; $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open("$t\$b"); $all = @($m.Scenarios.Elements()); $ok = @($all | Where-Object { $_.HasResults })
  "delivered file: scenarios $($all.Count), with results $($ok.Count)"
  foreach ($s in 'SC1-2056 design', 'SC4-2061-2031 analysis') { [FlexOut]::ExportScenario($m, "$t\$b", $s, $o, $log) }; $m.Close(); 'COPY OK'
} catch { 'FAILED: ' + $_.Exception.ToString() } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.ToString(); Remove-Item $t -Recurse -Force
