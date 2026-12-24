# W23: the single model as built by job 109 has three active manholes no active pipe touches (kept because a pipe the
# modeller had switched off ends there); they stop the engine. Switched off here; job 109 now does it itself.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open('C:\IbriWork\W23\IBRI_Concept_SC1-SC4.stsw'); $n = [W23Single]::SwitchOffLoose($m, $log); $m.Save(); $m.Close(); $log.WriteLine("$n manholes switched off, saved")
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
$log.ToString()
