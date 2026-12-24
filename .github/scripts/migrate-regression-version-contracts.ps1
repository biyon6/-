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

# Keep the check selection identical to build-release.yml. Do not edit inactive historical tests.
$checkPattern = '^check:revision(20[3-9]|2[1-4][0-9]|2[5-6][0-9]|26[7-9]|270|271|272|273|274|275|276|277|278)(?:-|$)'
$checks = @($package.scripts.PSObject.Properties | Where-Object { $_.Name -match $checkPattern })
if ($checks.Count -ne 95) {
    throw "Expected the exact 95 inherited/current regression checks; found $($checks.Count)."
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

if ($scriptPaths.Count -ne 95) {
    throw "Expected 95 unique regression test files; found $($scriptPaths.Count)."
}

# Discover the previous pinned test version from version-contract lines only.
# If multiple stale versions appear, stop rather than rewriting ambiguous historical fixtures.
$versionCounts = @{}
foreach ($relativePath in $scriptPaths) {
    $absolutePath = Join-Path $SourcePath $relativePath
    $content = [System.IO.File]::ReadAllText($absolutePath)
    foreach ($line in [regex]::Split($content, "\r\n|\n|\r")) {
        if ($line -match '(?i)version|version-tag|Cargo\.(?:toml|lock)') {
            $versionMatches = @(
                [regex]::Matches($line, '(?<!\d)\d+\.\d+\.\d+(?!\d)') |
                    ForEach-Object { $_.Value }
                [regex]::Matches($line, '(?<!\d)\d+(?:\\{1,2}\.)\d+(?:\\{1,2}\.)\d+(?!\d)') |
                    ForEach-Object { $_.Value.Replace('\\.', '.').Replace('\.', '.') }
            )
            foreach ($version in $versionMatches) {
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
    Write-Host "REGRESSION_VERSION_CHECK_FILES=$($scriptPaths.Count)"
    exit 0
}

$previousVersion = [string]$staleVersions[0]
$staleReferenceCount = [int]$versionCounts[$previousVersion]
if ($staleReferenceCount -lt 20) {
    throw "Only $staleReferenceCount stale version references were found; refusing a broad migration."
}

$changedFiles = 0
$replacedReferences = 0
foreach ($relativePath in $scriptPaths) {
    $absolutePath = Join-Path $SourcePath $relativePath
    $content = [System.IO.File]::ReadAllText($absolutePath)
    $lines = [regex]::Split($content, "\r\n|\n|\r")
    $fileChanged = $false

    for ($index = 0; $index -lt $lines.Length; $index++) {
        if ($lines[$index] -match '(?i)version|version-tag|Cargo\.(?:toml|lock)') {
            $plainCount = [regex]::Matches($lines[$index], [regex]::Escape($previousVersion)).Count
            $escapedPreviousVersion = $previousVersion.Replace(".", "\.")
            $doubleEscapedPreviousVersion = $previousVersion.Replace(".", "\\.")
            $escapedTargetVersion = $targetVersion.Replace(".", "\.")
            $doubleEscapedTargetVersion = $targetVersion.Replace(".", "\\.")
            $escapedCount = [regex]::Matches($lines[$index], [regex]::Escape($escapedPreviousVersion)).Count
            $doubleEscapedCount = [regex]::Matches($lines[$index], [regex]::Escape($doubleEscapedPreviousVersion)).Count
            $count = $plainCount + $escapedCount + $doubleEscapedCount
            if ($count -gt 0) {
                $lines[$index] = $lines[$index].Replace($previousVersion, $targetVersion).Replace($escapedPreviousVersion, $escapedTargetVersion).Replace($doubleEscapedPreviousVersion, $doubleEscapedTargetVersion)
                $replacedReferences += $count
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

if ($replacedReferences -ne $staleReferenceCount -or $changedFiles -eq 0) {
    throw "Regression version migration count mismatch: discovered=$staleReferenceCount replaced=$replacedReferences files=$changedFiles."
}

# Re-read every selected file and fail closed if any stale version remains on a contract line.
foreach ($relativePath in $scriptPaths) {
    $absolutePath = Join-Path $SourcePath $relativePath
    foreach ($line in [regex]::Split([System.IO.File]::ReadAllText($absolutePath), "\r\n|\n|\r")) {
        $escapedPreviousVersion = $previousVersion.Replace(".", "\.")
        $doubleEscapedPreviousVersion = $previousVersion.Replace(".", "\\.")
        if ($line -match '(?i)version|version-tag|Cargo\.(?:toml|lock)' -and
            ($line.Contains($previousVersion) -or $line.Contains($escapedPreviousVersion) -or $line.Contains($doubleEscapedPreviousVersion))) {
            throw "Stale regression version contract remains in $relativePath."
        }
    }
}

Write-Host "REGRESSION_VERSION_PREVIOUS=$previousVersion"
Write-Host "REGRESSION_VERSION_TARGET=$targetVersion"
Write-Host "REGRESSION_VERSION_CHECKS=$($checks.Count)"
Write-Host "REGRESSION_VERSION_FILES=$changedFiles"
Write-Host "REGRESSION_VERSION_ASSERTIONS_UPDATED=$replacedReferences"
