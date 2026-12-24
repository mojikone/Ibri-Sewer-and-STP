# W23 probe, on a copy of R4 (nothing kept): the tree of alternatives as it stands; whether Copy() of the base physical
# alternative makes a second base; the four added-flow children of two years with the real flows (lib/W23Single.cs), read
# back after saving and opening again
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$out = '\\VBOXSVR\VBOX\bridge\out\w23'; $dst = 'C:\IbriWork\W23\probe.stsw'; New-Item -ItemType Directory -Force 'C:\IbriWork\W23' | Out-Null
Get-ChildItem 'C:\IbriWork\W23' -Filter 'probe*' -ErrorAction SilentlyContinue | Remove-Item -Force
$log = New-Object IO.StringWriter; $csv = '\\VBOXSVR\VBOX\bridge\in\w23\added_flows.csv'; $scen = [string[]]('SC1', 'SC2', 'SC3', 'SC4')
$log.WriteLine(("free on C: {0:n0} GB; R4 files {1:n0} MB; cores {2}" -f ((Get-PSDrive C).Free / 1GB), ((Get-ChildItem 'C:\IbriWork\W18' -Filter 'IBRI_W18_R4.stsw*' | Measure-Object Length -Sum).Sum / 1MB), $env:NUMBER_OF_PROCESSORS))
function T($t0) { '{0:n0} s' -f ((Get-Date) - $t0).TotalSeconds }
[void][OpenFlows.StormSewer.OpenFlowsStormSewer]::StartSession([OpenFlows.StormSewer.StormSewerProductLicenseType]::SewerGEMS)
try {
  $t = Get-Date; $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open('C:\IbriWork\W18\IBRI_W18_R4.stsw'); $m.SaveAs($dst); $log.WriteLine("opened and saved in $(T $t)")
  [W22Tidy]::Inventory($m, $log)
  $dds = $m.DomainDataSet; $dst2 = $dds.DomainDataSetType()
  $pm = $dds.AlternativeManager($dst2.AlternativeType('Physical').Id)
  $t = Get-Date; $c = [int]$pm.Copy(6); $pm.Element($c).Label = 'copy of base'; $log.WriteLine("physical Copy(6) = $c, parent $($pm.Element($c).ParentID), $(T $t)")
  $ch = [int]$pm.Add($c); $log.WriteLine("child of the copy = $ch, parent $($pm.Element($ch).ParentID)")
  $sm = $dds.AlternativeManager($dst2.AlternativeType('SanitaryLoading').Id); $keep = @{}
  foreach ($y in @(@('2031', 279769), @('2056', 279771))) { $t = Get-Date; $keep[$y[0]] = [W23Single]::AddedFlows($m, $y[1], $y[0], $scen, $csv, $log); $log.WriteLine("  $(T $t)") }
  $m.Save(); $m.Close()
  $m = [OpenFlows.StormSewer.OpenFlowsStormSewer]::Open($dst); $log.WriteLine('== opened again')
  foreach ($y in @(@('2031', 279769), @('2056', 279771))) { [W23Single]::ReadBack($m, $y[1], $y[0], $keep[$y[0]], $csv, $log) }
  $m.Close()
} catch { $log.WriteLine('FAILED: ' + $_.Exception.ToString()) } finally { [OpenFlows.StormSewer.OpenFlowsStormSewer]::EndSession() }
[IO.File]::WriteAllText("$out\log_107.txt", $log.ToString())
$log.ToString()
