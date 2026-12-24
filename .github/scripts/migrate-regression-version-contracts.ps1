param(
    [Parameter(Mandatory = $true)]
    [string]$SourcePath
)

$ErrorActionPreference = "Stop"

$packagePath = Join-Path $SourcePath "package.json"
$tauriPath = Join-Path $SourcePath "src-tauri/tauri.conf.json"
$cargoPath = Join-Path $SourcePath "src-tauri/Cargo.toml"

foreach ($required in @($packagePath, $tauriPath, $cargoPath)) {
    if (-not (Test-Path -LiteralPath $required -PathType Leaf)) {
        throw "Required version authority file is missing: $required"
    }
}

$package = Get-Content -LiteralPath $packagePath -Raw | ConvertFrom-Json
$tauri = Get-Content -LiteralPath $tauriPath -Raw | ConvertFrom-Json
$targetVersion = [string]$package.version
if ([string]::IsNullOrWhiteSpace($targetVersion) -or $tauri.version -ne $targetVersion) {
    throw "package.json and tauri.conf.json version authority mismatch."
}

$cargoText = [System.IO.File]::ReadAllText($cargoPath)
$cargoMatch = [regex]::Match($cargoText, '(?m)^\s*version\s*=\s*"([^"]+)"')
if (-not $cargoMatch.Success -or $cargoMatch.Groups[1].Value -ne $targetVersion) {
    throw "Cargo.toml version authority does not match package.json."
}

$checkPattern = '^check:revision(20[3-9]|2[1-4][0-9]|2[5-6][0-9]|26[7-9]|270|271|272|273|274|275|276|277|278|279|280)(?:-|$)'
$checks = @($package.scripts.PSObject.Properties | Where-Object { $_.Name -match $checkPattern })
if ($checks.Count -ne 97) {
    throw "Expected the exact 97 inherited/current regression checks; found $($checks.Count)."
}

$scriptPaths = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
foreach ($check in $checks) {
    $command = [string]$check.Value
    $match = [regex]::Match($command, '(?<path>scripts/check-revision[^\s''"]+\.(?:mjs|js|ts))')
    if (-not $match.Success) {
        throw "Could not resolve the test file for $($check.Name): $command"
    }
    $relativePath = $match.Groups["path"].Value.Replace("/", [System.IO.Path]::DirectorySeparatorChar)
    $absolutePath = Join-Path $SourcePath $relativePath
    if (-not (Test-Path -LiteralPath $absolutePath -PathType Leaf)) {
        throw "Regression test file is missing: $relativePath"
    }
    [void]$scriptPaths.Add($relativePath)
}

if ($scriptPaths.Count -ne 97) {
    throw "Expected 97 unique regression test files; found $($scriptPaths.Count)."
}

$versionCounts = @{}
foreach ($relativePath in $scriptPaths) {
    $absolutePath = Join-Path $SourcePath $relativePath
    foreach ($line in [regex]::Split([System.IO.File]::ReadAllText($absolutePath), "\r\n|\n|\r")) {
        if ($line -match '(?i)version|version-tag|Cargo\.(?:toml|lock)') {
            foreach ($match in [regex]::Matches($line, '(?<!\d)\d+\.\d+\.\d+(?!\d)')) {
                $version = $match.Value
                if (-not $versionCounts.ContainsKey($version)) {
                    $versionCounts[$version] = 0
                }
                $versionCounts[$version]++
            }
        }
    }
}

$staleVersions = @($versionCounts.Keys | Where-Object { $_ -ne $targetVersion })
if ($staleVersions.Count -gt 1) {
    throw "Regression version assertions contain multiple non-target versions: $($staleVersions -join ', ')."
}

if ($staleVersions.Count -eq 0) {
    Write-Host "REGRESSION_VERSION_CONTRACTS_ALREADY_CURRENT=$targetVersion"
    Write-Host "REGRESSION_VERSION_CHECKS=$($checks.Count)"
    Write-Host "REGRESSION_VERSION_FILES=$($scriptPaths.Count)"
    exit 0
}

$previousVersion = [string]$staleVersions[0]
$plainPrevious = $previousVersion
$escapedPrevious = $previousVersion.Replace(".", "\.")
$doubleEscapedPrevious = $previousVersion.Replace(".", "\\.")
$plainTarget = $targetVersion
$escapedTarget = $targetVersion.Replace(".", "\.")
$doubleEscapedTarget = $targetVersion.Replace(".", "\\.")

$changedFiles = 0
$replacedReferences = 0

foreach ($relativePath in $scriptPaths) {
    $absolutePath = Join-Path $SourcePath $relativePath
    $content = [System.IO.File]::ReadAllText($absolutePath)
    $lines = [regex]::Split($content, "\r\n|\n|\r")
    $fileChanged = $false

    for ($index = 0; $index -lt $lines.Length; $index++) {
        if ($lines[$index] -match '(?i)version|version-tag|Cargo\.(?:toml|lock)') {
            $lineBefore = $lines[$index]
            $updated = $lineBefore

            $plainMatches = [regex]::Matches($updated, [regex]::Escape($plainPrevious)).Count
            if ($plainMatches -gt 0) {
                $updated = $updated.Replace($plainPrevious, $plainTarget)
                $replacedReferences += $plainMatches
            }

            $escapedMatches = [regex]::Matches($updated, [regex]::Escape($escapedPrevious)).Count
            if ($escapedMatches -gt 0) {
                $updated = $updated.Replace($escapedPrevious, $escapedTarget)
                $replacedReferences += $escapedMatches
            }

            $doubleEscapedMatches = [regex]::Matches($updated, [regex]::Escape($doubleEscapedPrevious)).Count
            if ($doubleEscapedMatches -gt 0) {
                $updated = $updated.Replace($doubleEscapedPrevious, $doubleEscapedTarget)
                $replacedReferences += $doubleEscapedMatches
            }

            if ($updated -ne $lineBefore) {
                $lines[$index] = $updated
                $fileChanged = $true
            }
        }
    }

    if ($fileChanged) {
        [System.IO.File]::WriteAllText(
            $absolutePath,
            ($lines -join [Environment]::NewLine),
            [System.Text.UTF8Encoding]::new($false)
        )
        $changedFiles++
    }
}

$remaining = 0
foreach ($relativePath in $scriptPaths) {
    $absolutePath = Join-Path $SourcePath $relativePath
    foreach ($line in [regex]::Split([System.IO.File]::ReadAllText($absolutePath), "\r\n|\n|\r")) {
        if ($line -match '(?i)version|version-tag|Cargo\.(?:toml|lock)') {
            $remaining += [regex]::Matches($line, [regex]::Escape($previousVersion)).Count
            $remaining += [regex]::Matches($line, [regex]::Escape($escapedPrevious)).Count
            $remaining += [regex]::Matches($line, [regex]::Escape($doubleEscapedPrevious)).Count
        }
    }
}

if ($remaining -gt 0) {
    throw "Stale regression version contracts remain after migration: $remaining reference(s) to $previousVersion."
}

if ($changedFiles -eq 0 -or $replacedReferences -eq 0) {
    throw "Regression version migration made no effective changes although stale version $previousVersion was detected."
}

Write-Host "REGRESSION_VERSION_PREVIOUS=$previousVersion"
Write-Host "REGRESSION_VERSION_TARGET=$targetVersion"
Write-Host "REGRESSION_VERSION_CHECKS=$($checks.Count)"
Write-Host "REGRESSION_VERSION_FILES=$changedFiles"
Write-Host "REGRESSION_VERSION_ASSERTIONS_UPDATED=$replacedReferences"
