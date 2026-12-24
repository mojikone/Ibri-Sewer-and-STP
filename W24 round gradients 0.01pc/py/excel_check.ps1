# W24: opens a finished workbook in Excel, recalculates it, and compares: the formulas of "Checks" with the values stored in the file (what a phone
# viewer shows), and 40 random rows of every other sheet, as displayed, with the SewerGEMS text. Usage: excel_check.ps1 <workbook> <case> <tables folder>
param($f, $case, $dir)
$x = New-Object -ComObject Excel.Application; $x.Visible = $false; $x.DisplayAlerts = $false; $n = 0; $bad = 0
try {
  $b = $x.Workbooks.Open($f, 0, $true); $s = $b.Worksheets.Item('Checks'); $was = @{}; foreach ($r in 2..14) { $was[$r] = $s.Cells.Item($r, 2).Value2 }; $x.CalculateFull(); $rnd = New-Object Random 5
  foreach ($r in 2..14) { $c = $s.Cells.Item($r, 2); $n++; if (-not $c.HasFormula -or $c.Value2 -isnot [double] -or [Math]::Abs($c.Value2 - $was[$r]) -gt 1e-9) { $bad++; "Checks row ${r}: $($was[$r]) -> $($c.Value2)" } }
  foreach ($s in $b.Worksheets) {
    if ($s.Name -eq 'Checks') { continue }; $k = $s.Name -split ' ', 2
    $t = if ($s.Name -like 'Not designed p*') { 'not_designed_conduits' } elseif ($s.Name -like 'Not designed m*') { 'not_designed_manholes' } elseif ($k[1] -like '2031*') { "$case-2031_analysis_$($k[0].ToLower())" } else { "${case}_design_$($k[0].ToLower())" }
    $h = @{}; foreach ($l in [IO.File]::ReadAllLines("$dir\$t.tsv", [Text.Encoding]::UTF8)) { $a = $l -split "`t"; $h[$a[0]] = $a }; $nc = $s.UsedRange.Columns.Count; $nr = $s.UsedRange.Rows.Count
    foreach ($i in 1..40) { $r = $rnd.Next(2, $nr + 1); $a = $h[$s.Cells.Item($r, 1).Text]; $n++; if (-not $a -or $s.Cells.Item($r, 2).Text -cne $a[1]) { $bad++; "$($s.Name) row $r"; continue }
      for ($c = 3; $c -le $nc; $c++) { $n++; if ($s.Cells.Item($r, $c).Text -cne $a[2 * ($c - 3) + 3]) { $bad++; "$($s.Name) row $r column ${c}: $($s.Cells.Item($r, $c).Text) / $($a[2 * ($c - 3) + 3])" } } }
  }
  "$case in Excel $($x.Version): $n cells, $bad different"; $b.Close($false)
} finally { $x.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($x) }
if ($bad) { exit 1 }
