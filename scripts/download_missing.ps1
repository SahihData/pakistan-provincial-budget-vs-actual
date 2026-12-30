# Sahih Data - dataset 2, follow-up: fetches only the files that failed on the first run.
# Run in PowerShell:  powershell -ExecutionPolicy Bypass -File .\download_missing.ps1
# Same folder as before; files already there are skipped.

[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ProgressPreference = 'SilentlyContinue'
$root = Join-Path $HOME "Downloads\SahihData\budget-vs-actual"
$ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"
$failed = New-Object System.Collections.ArrayList

function Get-File($urls, $folder, $name) {
    $dir = Join-Path $root $folder
    New-Item -ItemType Directory -Force -Path $dir | Out-Null
    $out = Join-Path $dir $name
    if (Test-Path $out) { Write-Host "skip  $folder\$name"; return }
    $why = ""
    foreach ($url in @($urls)) {
        try {
            Invoke-WebRequest -Uri $url -OutFile $out -UseBasicParsing -UserAgent $ua -TimeoutSec 300
            $fs = [IO.File]::OpenRead($out); $buf = New-Object byte[] 4; [void]$fs.Read($buf, 0, 4); $fs.Close()
            if ([Text.Encoding]::ASCII.GetString($buf) -ne '%PDF') { throw "site sent a web page, not a PDF" }
            Write-Host "ok    $folder\$name"; return
        } catch {
            if (Test-Path $out) { Remove-Item $out -ErrorAction SilentlyContinue }
            $why = $_.Exception.Message
        }
    }
    Write-Host "FAIL  $folder\$name  ($why)"
    [void]$script:failed.Add("$folder\$name  $why")
}

# ---------- Khyber Pakhtunkhwa 2019-20 (its page is named differently) ----------
Get-File "https://finance.gkp.pk/attachments/49d59b20b36a11e98ea7c30796111765/download" "kp" "kp_white_paper_2019-20.pdf"

# ---------- Balochistan: same official links, now with a browser user agent and both web addresses ----------
# The finance site's budget page now lists only 2025-26 and 2026-27, so older files may have been taken down.
$baloch = [ordered]@{
 "2017-18"="wp-content/uploads/2021/01/White-Paper-Budget-2017-18.pdf"
 "2018-19"="wp-content/uploads/2021/01/White-Paper-on-Budget-2018-19.pdf"
 "2019-20"="wp-content/uploads/2021/01/White-Paper-on-Budget-GoB-2019-20.pdf"
 "2020-21"="wp-content/uploads/2020/08/White-Paper-2020-21.pdf"
 "2021-22"="wp-content/uploads/2021/06/WHITE-PAPER-2021-22-Layout-R-3-LR_compressed.pdf"
 "2023-24"="wp-content/uploads/2023/07/White-Paper-2023-24-FINAL.pdf"
 "2024-25"="wp-content/uploads/2024/07/White-Paper-FY-2024-25.pdf"
}
foreach ($y in $baloch.Keys) {
    Get-File @("https://www.finance.gob.pk/" + $baloch[$y], "https://finance.gob.pk/" + $baloch[$y]) "balochistan" "balochistan_white_paper_$y.pdf"
}

# ---------- Punjab: White Papers ----------
# Links from the Punjab P&D Board's budget page (pnd.punjab.gov.pk/budgets).
$punjab = [ordered]@{
 "2016-17"="https://pnd.punjab.gov.pk/system/files/White_Paper.pdf"
 "2017-18"="https://pnd.punjab.gov.pk/system/files/WhitePaper17-18.pdf"
 "2018-19"="https://finance.punjab.gov.pk/system/files/WhitePaper18-192.pdf"
 "2019-20"="https://pnd.punjab.gov.pk/system/files/WhitePaper2019_20%281%29.pdf"
 "2020-21"="https://pnd.punjab.gov.pk/system/files/wpab202021%28whitePaper%29.pdf"
 "2021-22"="https://pnd.punjab.gov.pk/system/files/WhitePaper202122.pdf"
 "2022-23"="https://pnd.punjab.gov.pk/system/files/WhitePaper22-23_0.pdf"
 "2024-25"="https://pnd.punjab.gov.pk/system/files/WP24-25.pdf"
}
foreach ($y in $punjab.Keys) { Get-File $punjab[$y] "punjab" "punjab_white_paper_$y.pdf" }

# 2023-24, 2025-26 and 2026-27 aren't on the P&D page. The Finance Department's budget page
# (finance.punjab.gov.pk/budget_adp) doesn't open from outside Pakistan, so this looks there for White Paper links.
$pjFolder = Join-Path $root "punjab"
New-Item -ItemType Directory -Force -Path $pjFolder | Out-Null
try {
    $pg = Invoke-WebRequest -Uri "https://finance.punjab.gov.pk/budget_adp" -UseBasicParsing -UserAgent $ua -TimeoutSec 120
    $pg.Links | ForEach-Object { "{0}`t{1}" -f $_.href, (($_.outerHTML -replace '<[^>]+>', ' ') -replace '\s+', ' ').Trim() } | Sort-Object -Unique | Set-Content (Join-Path $pjFolder "punjab_links.txt")
    foreach ($y in @("2023-24", "2025-26", "2026-27")) {
        $yy = $y -replace '^20', ''   # e.g. 23-24
        $hit = $pg.Links | Where-Object { $_.href -match '\.pdf' -and ($_.href + ' ' + $_.outerHTML) -match '(?i)white|wp' -and ($_.href + ' ' + $_.outerHTML) -match [regex]::Escape($yy) } | Select-Object -First 1
        if (-not $hit) { Write-Host "Punjab $y : no White Paper link found"; [void]$failed.Add("punjab $y  no link on budget_adp"); continue }
        $u = $hit.href; if ($u -notmatch '^http') { $u = "https://finance.punjab.gov.pk" + $u }
        Get-File $u "punjab" "punjab_white_paper_$y.pdf"
    }
} catch {
    Write-Host "FAIL  Punjab budget page ($($_.Exception.Message))"
    [void]$failed.Add("punjab budget_adp page  $($_.Exception.Message)")
}

Write-Host ""
Write-Host "Done. Files are in $root"
if ($failed.Count) {
    Write-Host "These failed:"; $failed | ForEach-Object { Write-Host "  $_" }
    $failed | Set-Content (Join-Path $root "failed_2.txt")
}
