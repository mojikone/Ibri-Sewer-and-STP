# W23: the single model with its 24 result sets to a new folder on the model share; copy only, checked by hash
$d = '\\VBOXSVR\Win10_shared_folder\IBRI Sewer\16 IBRI single model SC1-SC4'
if (Test-Path "$d\IBRI_Concept_SC1-SC4.stsw") { 'STOP: the file is already there'; exit 1 }
New-Item -ItemType Directory -Force $d | Out-Null; $n = 0; $bad = 0; $mb = 0
Get-ChildItem 'C:\IbriWork\W23' -File -Filter 'IBRI_Concept_SC1-SC4.stsw*' | Where-Object { $_.Name -notlike '*.bak' } | ForEach-Object {
  Copy-Item $_.FullName $d; $n++; $mb += $_.Length / 1MB; if ((Get-FileHash $_.FullName).Hash -ne (Get-FileHash (Join-Path $d $_.Name)).Hash) { $bad++; "DIFFERENT $($_.Name)" } }
"{0} files, {1:n0} MB, {2} different" -f $n, $mb, $bad
