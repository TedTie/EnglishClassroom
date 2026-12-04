[CmdletBinding()]
param([switch]$VerifyOnly)

$ErrorActionPreference = 'Stop'
$skillName = 'make-english-classroom'
$sourceRoot = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\make-english-classroom'))
$codexRoot = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $env:USERPROFILE '.codex' }
$destinationRoot = [IO.Path]::GetFullPath((Join-Path $codexRoot "skills\$skillName"))
$manifest = Join-Path $sourceRoot 'SKILL.md'
if (!(Test-Path -LiteralPath $manifest -PathType Leaf)) {
    throw "Skill source is missing: $manifest"
}
if ((Get-Content -LiteralPath $manifest -Raw -Encoding UTF8) -notmatch '(?m)^name:\s*make-english-classroom\s*$') {
    throw 'The source does not identify the expected skill.'
}
if ($sourceRoot -eq $destinationRoot) { throw 'Source and destination must be different.' }

$sourceFiles = @(Get-ChildItem -LiteralPath $sourceRoot -Recurse -File -Force |
    Where-Object { $_.FullName -notmatch '[\\/]__pycache__[\\/]|\.pyc$' })
foreach ($sourceFile in $sourceFiles) {
    $relative = $sourceFile.FullName.Substring($sourceRoot.Length).TrimStart('\','/')
    $destinationFile = Join-Path $destinationRoot $relative
    if (!$VerifyOnly) {
        [IO.Directory]::CreateDirectory((Split-Path -Parent $destinationFile)) | Out-Null
        Copy-Item -LiteralPath $sourceFile.FullName -Destination $destinationFile -Force
    }
    if (!(Test-Path -LiteralPath $destinationFile -PathType Leaf)) {
        throw "Global installation is missing: $relative"
    }
    $expected = (Get-FileHash -LiteralPath $sourceFile.FullName -Algorithm SHA256).Hash
    $actual = (Get-FileHash -LiteralPath $destinationFile -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw "Global installation differs: $relative" }
}
Write-Output "Verified $($sourceFiles.Count) files in $destinationRoot"
Write-Output 'The Codex global skill is installed. ChatGPT account skills use a separate installation.'
