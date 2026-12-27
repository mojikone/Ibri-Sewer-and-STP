# W24: R4 (material HDPE) with its 24 result sets to a new folder on the model share, checked by hash; then a scratch copy of the delivered file is opened
# and one scenario is exported again. Nothing already on the share is changed.
if (-not ((Get-Content '\\VBOXSVR\VBOX\bridge\out\141_w24_material_r4.txt') -match 'MATERIAL OK')) { 'STOP: 141_w24_material_r4 did not finish well'; exit 1 }
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$b = 'IBRI_Concept_SC1-SC4_R4.stsw'; $src = 'C:\IbriWork\W24\R4'; $d = '\\VBOXSVR\Win10_shared_folder\IBRI Sewer\20 IBRI single model SC1-SC4 R4'; $t = "$src\check_share"; $o = '\\VBOXSVR\VBOX\bridge\out\w24\r4_share'
if (Test-Path "$d\$b") { 'STOP: the file is already there'; exit 1 }
New-Item -ItemType Directory -Force $d, $t, $o | Out-Null; $log = New-Object IO.StringWriter; $n = 0; $bad = 0
foreach ($f in Get-ChildItem $src -File -Filter "$b*" | Where-Object { $_.Name -eq $b -or $_.Name -eq "$b.sqlite" -or $_.Name -match '_1_\d+(\.cop|-swrc-gvf\.out)$' }) { Copy-Item $f.FullName $d; $n++; if ((Get-FileHash $f.FullName).Hash -ne (Get-FileHash (Join-Path $d $f.Name)).Hash) { $bad++; "DIFFERENT $($f.Name)" } }
"$n files, $bad different; left in the guest: " + ((Get-ChildItem $src -File | Where-Object { -not (Test-Path (Join-Path $d $_.Name)) } | ForEach-Object { $_.Name }) -join ', ')
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  Copy-Item "$d\$b*" $t; $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open("$t\$b"); $all = @($m.Scenarios.Elements())
  "delivered file: scenarios $($all.Count), with results $(@($all | Where-Object { $_.HasResults }).Count)"
  $am = $m.DomainDataSet.AlternativeManager($m.DomainDataSet.DomainDataSetType().AlternativeType('Physical').Id); foreach ($e in $am.Elements()) { [void][W24Material]::Pipes($m, [int]$e.Id, $e.Label, 'no such material', 'x', $log) }
  [FlexOut]::ExportScenario($m, "$t\$b", 'SC1-2056 design', $o, $log); $m.Close(); if ($bad -eq 0 -and $n -eq 50) { 'COPY OK' }
} catch { 'FAILED: ' + $_.Exception.ToString() } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.ToString(); Remove-Item $t -Recurse -Force
