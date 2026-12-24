# W23 probe: two analyses at the same time, each process on its own copy of R4 (one alone takes 250 to 320 s)
$W = 'C:\IbriWork\W23'; $out = '\\VBOXSVR\VBOX\bridge\out\w23'
$code = @'
param($k)
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$log = New-Object IO.StringWriter; $f = "C:\IbriWork\W23\par$k.stsw"
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try { $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($f); [Scen]::Run($m, 279744, $log); $d = [Transfer]::OutfallFlows($m); $log.WriteLine(($d.Values | Measure-Object -Sum).Sum); $m.Close() }
catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("\\VBOXSVR\VBOX\bridge\out\w23\par$k.txt", $log.ToString())
'@
Set-Content "$W\par.ps1" $code -Encoding UTF8; $t = Get-Date
foreach ($k in 1, 2) { foreach ($e in '.stsw', '.stsw.sqlite') { if (Test-Path "C:\IbriWork\W18\IBRI_W18_R4$e") { Copy-Item "C:\IbriWork\W18\IBRI_W18_R4$e" "$W\par$k$e" -Force } } }
$p = 1, 2 | ForEach-Object { Start-Process powershell -ArgumentList '-ExecutionPolicy', 'Bypass', '-File', "$W\par.ps1", $_ -PassThru -WindowStyle Hidden }
$p | Wait-Process -Timeout 1500; "both done in $([int]((Get-Date) - $t).TotalSeconds) s"; 1, 2 | ForEach-Object { Get-Content "$out\par$_.txt" }
