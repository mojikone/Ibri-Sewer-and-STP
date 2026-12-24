# W23: the file as delivered on the share, copied to a scratch folder in the guest and opened there: tree and results. The share is only read.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$s = '\\VBOXSVR\Win10_shared_folder\IBRI Sewer\16 IBRI single model SC1-SC4'; $t = 'C:\IbriWork\W23\check_share'
New-Item -ItemType Directory -Force $t | Out-Null; Copy-Item "$s\IBRI_Concept_SC1-SC4.stsw*" $t
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open("$t\IBRI_Concept_SC1-SC4.stsw"); $all = @($m.Scenarios.Elements()); $ok = @($all | Where-Object { $_.HasResults })
  "scenarios $($all.Count), with results $($ok.Count)"; 'without results: ' + (($all | Where-Object { -not $_.HasResults } | ForEach-Object { $_.Label }) -join ', '); $m.Close()
} catch { 'FAILED: ' + $_.Exception.ToString() } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
Remove-Item 'C:\IbriWork\W23\check_share' -Recurse -Force
