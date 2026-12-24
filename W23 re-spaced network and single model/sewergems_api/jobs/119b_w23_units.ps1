# W23: R1 shows flow in L/s and slope in % (engineer, 2026-12-24). Two display settings in the project file; no stored value changes.
. \\VBOXSVR\VBOX\bridge\lib\load.ps1
$f = 'C:\IbriWork\W23\IBRI_Concept_SC1-SC4_R1.stsw'; $e = New-Object Text.UTF8Encoding $true; $s = [IO.File]::ReadAllText($f, $e); Copy-Item $f "$f.before_units" -Force
$want = @{ flow = 'flow:litersPerSecond'; slope = 'slope:percentSlope' }
foreach ($n in $want.Keys) {
  $u = [Haestad.Support.Units.Unit]::FromSerializedString($want[$n]); if (-not $u) { "STOP: unknown unit $($want[$n])"; exit 1 }; "$n -> $($u.Name), label '$($u.Label)'"
  $r = [regex]('<NumericFormatter [^>]*\bName="' + $n + '"[^>]*/>'); $k = $r.Matches($s); if ($k.Count -ne 1) { "STOP: $($k.Count) settings called $n"; exit 1 }
  $new = $k[0].Value -replace 'DisplayUnit="[^"]*"', ('DisplayUnit="' + $want[$n] + '"') -replace 'DecimalDigits="\d+"', 'DecimalDigits="3"'; "  was $($k[0].Value)"; "  now $new"; $s = $s.Replace($k[0].Value, $new)
}
[IO.File]::WriteAllText($f, $s, $e)
$d = Compare-Object (Get-Content "$f.before_units") (Get-Content $f); "lines changed: $($d.Count / 2)"
try { $p = [Haestad.Framework.Manager.XmlNumericPresentationManager]::FromPath($f); foreach ($n in 'flow', 'slope', 'elevation') { "read by SewerGEMS's own class: $n = $($p.Item($n).DisplayUnit.Label), $($p.Item($n).DecimalDigits) decimals" } } catch { 'own class: ' + $_.Exception.InnerException.Message }
