# DOCX·PPTX → PDF (Microsoft Office COM). LibreOffice가 없는 Windows용.
# 사용: pwsh -File office_to_pdf.ps1 <파일 경로>
#   DOCX: 목차·필드(쪽 번호)를 갱신해 DOCX에 다시 저장한 뒤, 제목 책갈피·글꼴 포함 PDF로 내보낸다.
#   PPTX: 발표자료를 PDF로 내보낸다(글꼴 포함).
param([Parameter(Mandatory = $true)][string]$Path)
$full = (Resolve-Path $Path).Path
$pdf = [IO.Path]::ChangeExtension($full, '.pdf')
$ext = [IO.Path]::GetExtension($full).ToLower()

if ($ext -eq '.docx') {
  $word = New-Object -ComObject Word.Application
  $word.Visible = $false
  $word.DisplayAlerts = 0
  try {
    $doc = $word.Documents.Open($full, $false, $false)
    foreach ($toc in $doc.TablesOfContents) { $toc.Update() }
    $doc.Fields.Update() | Out-Null
    $doc.Repaginate()
    foreach ($toc in $doc.TablesOfContents) { $toc.UpdatePageNumbers() }
    $doc.Save()
    # ExportAsFixedFormat(경로, 17=PDF, 열기X, 0=인쇄 품질, 0=전체, 1,1, 0=내용, 속성 포함, IRM, 1=제목 책갈피, 문서 구조 태그, 비트맵 대체 안 함, ISO19005 아님)
    $doc.ExportAsFixedFormat($pdf, 17, $false, 0, 0, 1, 1, 0, $true, $true, 1, $true, $true, $false)
    $pages = $doc.ComputeStatistics(2)
    $doc.Close($false)
    "PDF $pdf pages=$pages"
  } finally { $word.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($word) }
} elseif ($ext -eq '.pptx') {
  $ppt = New-Object -ComObject PowerPoint.Application
  try {
    $pres = $ppt.Presentations.Open($full, $true, $false, $false)
    # SaveAs(경로, 32=ppSaveAsPDF, 글꼴 포함)
    $pres.SaveAs($pdf, 32, $true)
    $n = $pres.Slides.Count
    $pres.Close()
    "PDF $pdf slides=$n"
  } finally { $ppt.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) }
} else { throw "지원하지 않는 형식: $ext" }
