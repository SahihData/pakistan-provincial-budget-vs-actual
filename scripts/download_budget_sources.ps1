# Sahih Data - dataset 2: provincial budget vs actual spending, FY2017-FY2026
# Downloads each province's yearly budget summary, 2016-17 to 2026-27.
# Each one gives the new year's budget estimate, the old year's revised estimate and,
# in most, the actual for the year before that, which is what the revision archive needs.
# Actual spending from the Finance Division (Fiscal Operations, July-June) you already sent, so it is not downloaded.
#
# Run in PowerShell:  powershell -ExecutionPolicy Bypass -File .\download_budget_sources.ps1
# Files that already exist are skipped, so you can run it again after a failure.
# Links checked 29 Dec 2026: Sindh, KP and Balochistan pages. Punjab's site does not open from outside Pakistan,
# so that part searches its page for White Paper links and writes what it found to punjab_links.txt.

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'
$root = Join-Path $HOME "Downloads\SahihData\budget-vs-actual"
New-Item -ItemType Directory -Force -Path $root | Out-Null
$failed = New-Object System.Collections.ArrayList

function Get-File($url, $folder, $name) {
    $dir = Join-Path $root $folder
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $out = Join-Path $dir $name
    if (Test-Path $out) { Write-Host "skip  $folder\$name"; return }
    try {
        Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing -TimeoutSec 300
        # Make sure the site sent a PDF and not an error page
        $fs = [IO.File]::OpenRead($out); $buf = New-Object byte[] 4; [void]$fs.Read($buf, 0, 4); $fs.Close()
        if ([Text.Encoding]::ASCII.GetString($buf) -ne '%PDF') { Remove-Item $out; throw "not a PDF" }
        Write-Host "ok    $folder\$name"
    } catch {
        if (Test-Path $out) { Remove-Item $out -ErrorAction SilentlyContinue }
        Write-Host "FAIL  $folder\$name"
        [void]$script:failed.Add("$folder\$name  $url")
    }
}

$years = @("2016-17","2017-18","2018-19","2019-20","2020-21","2021-22","2022-23","2023-24","2024-25","2025-26","2026-27")

# ---------- Sindh: Budget at a Glance (links from finance.gos.pk/Budget/BudgetGlance) ----------
$sindh = [ordered]@{
 "2016-17"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetAtAGlance%5C2016-17.pdf"
 "2017-18"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetAtAGlance%5C2017-18.pdf"
 "2018-19"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetAtAGlance%5C2018-19.pdf"
 "2019-20"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetAtAGlance%5C2019-20.pdf"
 "2020-21"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetAtAGlance%5C2020-21.pdf"
 "2021-22"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetAtAGlance%5C2021-22.pdf"
 "2022-23"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetAtAGlance%5C2022-23.pdf"
 "2023-24"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetBooks%5CFY-23-24%5CBUDGET%20AT%20A%20GLANCE%202023-24.pdf"
 "2024-25"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetBooks%5CFY-24-25%5CBudget%20at%20a%20Glance%202024-25.pdf"
 "2025-26"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetBooks%5CFY-25-26%5CBUDGET%20AT%20GLANCE%202025-26.pdf"
 "2026-27"="https://finance.gos.pk/Home/Download?path=Budget%5CBudgetBooks%5CFY-26-27%5CBUDGET%20AT%20GLANCE%202026-27.pdf"
}
foreach ($y in $sindh.Keys) { Get-File $sindh[$y] "sindh" "sindh_budget_at_a_glance_$y.pdf" }

# ---------- Balochistan: Budget White Paper (finance.gob.pk) ----------
# Not found on the site: 2016-17 and 2022-23. The 2017-18 and 2023-24 papers still carry the revised figures for those years.
$baloch = [ordered]@{
 "2017-18"="https://www.finance.gob.pk/wp-content/uploads/2021/01/White-Paper-Budget-2017-18.pdf"
 "2018-19"="https://www.finance.gob.pk/wp-content/uploads/2021/01/White-Paper-on-Budget-2018-19.pdf"
 "2019-20"="https://www.finance.gob.pk/wp-content/uploads/2021/01/White-Paper-on-Budget-GoB-2019-20.pdf"
 "2020-21"="https://www.finance.gob.pk/wp-content/uploads/2020/08/White-Paper-2020-21.pdf"
 "2021-22"="https://www.finance.gob.pk/wp-content/uploads/2021/06/WHITE-PAPER-2021-22-Layout-R-3-LR_compressed.pdf"
 "2023-24"="https://www.finance.gob.pk/wp-content/uploads/2023/07/White-Paper-2023-24-FINAL.pdf"
 "2024-25"="https://www.finance.gob.pk/wp-content/uploads/2024/07/White-Paper-FY-2024-25.pdf"
 "2025-26"="https://www.finance.gob.pk/wp-content/uploads/2025/07/WHITE-PAPER-2025-26.pdf"
 "2026-27"="https://www.finance.gob.pk/wp-content/uploads/2026/06/Budhet-White-Paper-2026-27.pdf"
}
foreach ($y in $baloch.Keys) { Get-File $baloch[$y] "balochistan" "balochistan_white_paper_$y.pdf" }

# ---------- Khyber Pakhtunkhwa: White Paper (finance.gkp.pk) ----------
# Each year's Budget Estimates page links to a White Paper page, which links to the PDF.
foreach ($y in $years) {
    $name = "kp_white_paper_$y.pdf"
    if (Test-Path (Join-Path $root "kp\$name")) { Write-Host "skip  kp\$name"; continue }
    $idxUrl = "https://finance.gkp.pk/articles/budget/budget-estimates/budget-estimates-$y"
    try {
        $idx = Invoke-WebRequest -Uri $idxUrl -UseBasicParsing -TimeoutSec 120
        $art = $idx.Links | Where-Object { $_.href -match "/article/white-paper[^/]*$y" } | Select-Object -First 1
        if (-not $art) { $art = $idx.Links | Where-Object { $_.href -match '/article/white-paper' } | Select-Object -First 1 }
        if (-not $art) { throw "no White Paper link" }
        $artUrl = $art.href; if ($artUrl -notmatch '^http') { $artUrl = "https://finance.gkp.pk" + $artUrl }
        $page = Invoke-WebRequest -Uri $artUrl -UseBasicParsing -TimeoutSec 120
        $dl = $page.Links | Where-Object { $_.href -match '/attachments/[0-9a-f]+/download' } | Select-Object -First 1
        if (-not $dl) { throw "no download link on $artUrl" }
        $dlUrl = $dl.href; if ($dlUrl -notmatch '^http') { $dlUrl = "https://finance.gkp.pk" + $dlUrl }
        Get-File $dlUrl "kp" $name
    } catch {
        Write-Host "FAIL  kp\$name"
        [void]$failed.Add("kp\$name  $idxUrl")
    }
}

# ---------- Punjab: White Papers (finance.punjab.gov.pk/annual-budget) ----------
# Untested: the site does not open from outside Pakistan. It looks on the annual budget page,
# and one level down on pages whose address has a year, for PDF links that mention "white".
$pjBase = "https://finance.punjab.gov.pk"
$pjFolder = Join-Path $root "punjab"
New-Item -ItemType Directory -Force -Path $pjFolder | Out-Null
$pjLog = Join-Path $pjFolder "punjab_links.txt"
try {
    $main = Invoke-WebRequest -Uri "$pjBase/annual-budget" -UseBasicParsing -TimeoutSec 120
    $all = @($main.Links)
    $sub = $main.Links | Where-Object { $_.href -notmatch '\.pdf' -and $_.href -match '20\d\d-\d\d' } | Select-Object -ExpandProperty href -Unique
    foreach ($s in $sub) {
        if ($s -notmatch '^http') { $s = $pjBase + $s }
        if ($s -notmatch 'punjab\.gov\.pk') { continue }
        try { $p = Invoke-WebRequest -Uri $s -UseBasicParsing -TimeoutSec 120; $all += @($p.Links) } catch { }
    }
    $all | ForEach-Object { "{0}`t{1}" -f $_.href, (($_.outerHTML -replace '<[^>]+>', ' ') -replace '\s+', ' ').Trim() } | Sort-Object -Unique | Set-Content $pjLog
    $wp = $all | Where-Object { $_.href -match '\.pdf' -and ($_.href + ' ' + $_.outerHTML) -match '(?i)white' } | Select-Object -ExpandProperty href -Unique
    if (-not $wp) { Write-Host "Punjab: no White Paper links found. Please send me punjab\punjab_links.txt." }
    foreach ($u in $wp) {
        if ($u -notmatch '^http') { $u = $pjBase + $u }
        $n = [IO.Path]::GetFileName([Uri]::UnescapeDataString(($u -split '\?')[0])) -replace '[^\w\.\-]+', '_'
        Get-File $u "punjab" $n
    }
} catch {
    Write-Host "FAIL  Punjab page ($($_.Exception.Message))"
    [void]$failed.Add("punjab page  $pjBase/annual-budget")
}

Write-Host ""
Write-Host "Done. Files are in $root"
if ($failed.Count) {
    Write-Host "These failed:"; $failed | ForEach-Object { Write-Host "  $_" }
    $failed | Set-Content (Join-Path $root "failed.txt")
}
