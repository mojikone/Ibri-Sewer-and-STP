# W22: SC1-2056 corrected (register _BRAIN/MODEL_FIXES_12_MODELS.md), built from R4 like job 081 with the new layout
$free = (Get-PSDrive C).Free / 1GB; if ($free -lt 2) { "C: has only $([math]::Round($free,1)) GB free"; exit 1 }
$case = 'SC1-2056'; $name = 'SC1'; $dy = '2056'; $checks = @('2031', '2036')
$src = 'C:\IbriWork\W18\IBRI_W18_R4.stsw'; $dst = 'C:\IbriWork\W22\IBRI_SC1-2056_W22.stsw'
$in = '\\VBOXSVR\VBOX\bridge\in\final\SC1-2056'
. \\VBOXSVR\VBOX\bridge\lib\build_w22.ps1
