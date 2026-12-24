# W22: copy the corrected SC1-2056 model R3, cumulative peaking (job 105) to the bridge for review. Copy only; nothing in C:\IbriWork changes.
$out = '\\VBOXSVR\VBOX\bridge\out\w22\models'; New-Item -ItemType Directory -Force $out | Out-Null
Get-ChildItem 'C:\IbriWork\W22' -Filter 'IBRI_SC1-2056_R3*' | Where-Object { $_.Name -notlike '*.bak' } | ForEach-Object {
  Copy-Item $_.FullName $out -Force; '  {0}  {1:n1} MB' -f $_.Name, ($_.Length / 1MB) }
