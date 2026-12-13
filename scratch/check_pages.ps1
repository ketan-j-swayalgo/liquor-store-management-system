$word = New-Object -ComObject Word.Application
$word.Visible = $false
$docPath = (Resolve-Path "Liquor_Store_Management_System_Synopsis_Report.docx").Path
$doc = $word.Documents.Open($docPath)
$pages = $doc.ComputeStatistics(2)
$doc.Close(0)
$word.Quit()
[System.Runtime.Interopservices.Marshal]::ReleaseComObject($word) | Out-Null
Write-Output "ACTUAL_PAGE_COUNT: $pages"
