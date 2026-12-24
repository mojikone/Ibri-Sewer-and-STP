# W22: read-only inventory of the SC1-2056 model (scenarios, alternatives, calculation options); nothing saved
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try { $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open('C:\IbriWork\W22\IBRI_SC1-2056_W22.stsw'); [W22Tidy]::Inventory($m, $log); $m.Close() }
catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText('\\VBOXSVR\VBOX\bridge\out\w22\inventory_SC1-2056.txt', $log.ToString())
