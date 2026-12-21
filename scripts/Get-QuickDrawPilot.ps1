<#
.SYNOPSIS
Download a small, bounded preview of each configured Quick, Draw! category.
.DESCRIPTION
Reads only the first N records, then closes the HTTP stream. This is a data
inspection sample, not a random sample or a training/evaluation dataset.
Existing files are verified before reuse. No Python, Node, gcloud or login needed.
#>
[CmdletBinding()]
param(
    [ValidateRange(1, 1000)]
    [int] $SamplesPerCategory = 100
)

$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$utf8 = [System.Text.UTF8Encoding]::new($false)
$configPath = Join-Path $projectRoot 'config\categories.json'
$config = [System.IO.File]::ReadAllText($configPath, $utf8) | ConvertFrom-Json
$knownNames = [System.IO.File]::ReadAllLines(
    (Join-Path $projectRoot 'quickdraw-dataset\categories.txt'), $utf8)
$categories = @($config.categories)
if ($categories.Count -ne 20 -or @($categories.name | Select-Object -Unique).Count -ne 20) {
    throw 'Expected exactly 20 unique categories.'
}
foreach ($category in $categories) {
    if ($knownNames -cnotcontains $category.name -or $category.slug -cnotmatch '^[a-z][a-z0-9-]*$') {
        throw "Invalid category: $($category.name)"
    }
}
if ($config.source_base_url -ne 'https://storage.googleapis.com/quickdraw_dataset/full/simplified/') {
    throw 'Unexpected source URL.'
}

$outputDirectory = Join-Path $projectRoot "data\pilot\samples-$SamplesPerCategory"
[System.IO.Directory]::CreateDirectory($outputDirectory) | Out-Null
$manifestEntries = [System.Collections.Generic.List[object]]::new()
$html = [System.Text.StringBuilder]::new()
[void] $html.AppendLine(@'
<!doctype html><html lang="tr"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Quick, Draw! - 20 kategori veri onizlemesi</title>
<style>body{font:16px system-ui;max-width:1100px;margin:32px auto;padding:0 20px;background:#f5f5f5;color:#222}section{background:white;border:1px solid #ddd;border-radius:12px;padding:16px;margin:16px 0}h2{margin:0 0 12px;font-size:18px}.samples{display:flex;gap:12px;flex-wrap:wrap}figure{margin:0;width:140px}svg{width:140px;height:140px;border:1px solid #eee}figcaption{font-size:12px;color:#555}a{color:#075b9f}</style>
<h1>20 kategori - veri onizlemesi</h1>
<p>Her kategorinin ilk 6 kaydi. Bu ornekler rastgele secilmedi; basari olcumu degildir.</p>
<p>Kaynak: <a href="https://github.com/googlecreativelab/quickdraw-dataset">Google Quick, Draw! Dataset</a> - CC BY 4.0.</p>
'@)

foreach ($category in $categories) {
    $destination = Join-Path $outputDirectory "$($category.slug).ndjson"
    $sourceUrl = $config.source_base_url + [System.Uri]::EscapeDataString($category.name) + '.ndjson'
    $temporaryPath = "$destination.$([System.Guid]::NewGuid().ToString('N')).partial"
    $response = $null
    $reader = $null
    $writer = $null
    try {
        if (-not (Test-Path -LiteralPath $destination)) {
            Write-Host "Downloading $($category.name): $SamplesPerCategory records..."
            $request = [System.Net.HttpWebRequest]::Create($sourceUrl)
            $request.Timeout = 30000
            $request.ReadWriteTimeout = 30000
            $response = $request.GetResponse()
            $reader = [System.IO.StreamReader]::new($response.GetResponseStream(), $utf8)
            $writer = [System.IO.StreamWriter]::new($temporaryPath, $false, $utf8)
            for ($index = 0; $index -lt $SamplesPerCategory; $index++) {
                $line = $reader.ReadLine()
                if ($null -eq $line) { throw "Source ended early: $sourceUrl" }
                $writer.WriteLine($line)
            }
            $writer.Dispose()
            $writer = $null
            $reader.Dispose()
            $reader = $null
            $response.Dispose()
            $response = $null
            $fileToValidate = $temporaryPath
        } else {
            Write-Host "Verifying existing $($category.name)..."
            $fileToValidate = $destination
        }

        $lines = [System.IO.File]::ReadAllLines($fileToValidate, $utf8)
        if ($lines.Count -ne $SamplesPerCategory) { throw "Wrong record count: $fileToValidate" }
        $recognizedCount = 0
        $seenIds = [System.Collections.Generic.HashSet[string]]::new()
        $label = [System.Net.WebUtility]::HtmlEncode("$($category.label_tr) / $($category.name)")
        [void] $html.AppendLine("<section><h2>$label</h2><div class=`"samples`">")
        for ($index = 0; $index -lt $lines.Count; $index++) {
            $record = $lines[$index] | ConvertFrom-Json
            if ($record.word -cne $category.name -or @($record.drawing).Count -eq 0 -or
                $record.key_id -isnot [string] -or -not $seenIds.Add($record.key_id) -or
                $record.recognized -isnot [bool]) {
                throw "Invalid record $index in $($category.name)"
            }
            if ($record.recognized) { $recognizedCount++ }
            $paths = [System.Text.StringBuilder]::new()
            foreach ($stroke in $record.drawing) {
                if ($stroke.Count -ne 2 -or $stroke[0].Count -eq 0 -or $stroke[0].Count -ne $stroke[1].Count) {
                    throw "Invalid stroke in $($category.name), record $index"
                }
                $points = [System.Collections.Generic.List[string]]::new()
                for ($point = 0; $point -lt $stroke[0].Count; $point++) {
                    $x = $stroke[0][$point]
                    $y = $stroke[1][$point]
                    if ($x -isnot [ValueType] -or $y -isnot [ValueType] -or
                        $x -lt 0 -or $x -gt 255 -or $y -lt 0 -or $y -gt 255) {
                        throw "Invalid coordinate in $($category.name), record $index"
                    }
                    if ($index -lt 6) { $points.Add("$x,$y") }
                }
                if ($index -lt 6) {
                    if ($points.Count -eq 1) {
                        [void] $paths.Append("<circle cx=`"$($stroke[0][0])`" cy=`"$($stroke[1][0])`" r=`"1.5`" fill=`"#222`"/>")
                    } else {
                        [void] $paths.Append("<polyline points=`"$($points -join ' ')`"/>")
                    }
                }
            }
            if ($index -lt 6) {
                [void] $html.AppendLine("<figure><svg viewBox=`"-8 -8 272 272`" role=`"img`" aria-label=`"$label`"><g fill=`"none`" stroke=`"#222`" stroke-width=`"3`" stroke-linecap=`"round`" stroke-linejoin=`"round`">$paths</g></svg><figcaption>Source recognized: $($record.recognized)</figcaption></figure>")
            }
        }
        [void] $html.AppendLine('</div></section>')
        if ($fileToValidate -eq $temporaryPath) {
            Move-Item -LiteralPath $temporaryPath -Destination $destination
        }
        $manifestEntries.Add([ordered]@{
            category = $category.name
            file = "$($category.slug).ndjson"
            source_url = $sourceUrl
            sample_count = $lines.Count
            source_recognized_count = $recognizedCount
            bytes = (Get-Item -LiteralPath $destination).Length
            sha256 = (Get-FileHash -LiteralPath $destination -Algorithm SHA256).Hash.ToLowerInvariant()
        })
    } finally {
        if ($null -ne $writer) { $writer.Dispose() }
        if ($null -ne $reader) { $reader.Dispose() }
        if ($null -ne $response) { $response.Dispose() }
        if (Test-Path -LiteralPath $temporaryPath) { Remove-Item -LiteralPath $temporaryPath }
    }
}

$manifest = [ordered]@{
    purpose = 'inspection_only_not_training_or_evaluation'
    selection = 'first_n_records_in_source_order_not_random'
    recognized_filter = 'none'
    generated_utc = [DateTime]::UtcNow.ToString('o')
    license = 'CC-BY-4.0'
    attribution = 'Google, Inc. - The Quick, Draw! Dataset'
    source_repository = $config.source_repository
    category_count = $categories.Count
    total_samples = $SamplesPerCategory * $categories.Count
    categories = $manifestEntries.ToArray()
}
[System.IO.File]::WriteAllText((Join-Path $outputDirectory 'manifest.json'),
    ($manifest | ConvertTo-Json -Depth 6), $utf8)
[void] $html.AppendLine('</html>')
[System.IO.File]::WriteAllText((Join-Path $outputDirectory 'preview.html'), $html.ToString(), $utf8)
Write-Host "Verified $($manifest.total_samples) records from $($categories.Count) categories."
Write-Host "Preview: $(Join-Path $outputDirectory 'preview.html')"
