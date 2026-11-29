$ErrorActionPreference = "Stop"

$projectRoot = Get-Location
$outputRoot = Join-Path $projectRoot "copilot_review"

Remove-Item `
    -Path $outputRoot `
    -Recurse `
    -Force `
    -ErrorAction SilentlyContinue

New-Item `
    -Path $outputRoot `
    -ItemType Directory |
    Out-Null


function Write-SourceBundle {
    param(
        [Parameter(Mandatory)]
        [string[]] $Paths,

        [Parameter(Mandatory)]
        [string] $OutputPath,

        [Parameter(Mandatory)]
        [string[]] $Extensions
    )

    $extensionLookup = @{}

    foreach ($extension in $Extensions) {
        $extensionLookup[$extension.ToLowerInvariant()] = $true
    }

    $files = foreach ($path in $Paths) {
        if (-not (Test-Path $path)) {
            continue
        }

        Get-ChildItem `
            -Path $path `
            -Recurse `
            -File |
            Where-Object {
                $extensionLookup.ContainsKey(
                    $_.Extension.ToLowerInvariant()
                )
            } |
            Where-Object {
                $_.FullName -notmatch "\\__pycache__\\" -and
                $_.FullName -notmatch "\\.pytest_cache\\" -and
                $_.FullName -notmatch "\\.git\\" -and
                $_.FullName -notmatch "\\.venv\\" -and
                $_.FullName -notmatch "\\venv\\" -and
                $_.FullName -notmatch "\\cuisine_assistant\.egg-info\\"
            }
    }

    $files = $files |
        Sort-Object FullName -Unique

    $builder = [System.Text.StringBuilder]::new()

    foreach ($file in $files) {
        $relativePath = $file.FullName.Substring(
            $projectRoot.Path.Length
        ).TrimStart(
            [System.IO.Path]::DirectorySeparatorChar,
            [System.IO.Path]::AltDirectorySeparatorChar
        )

        $language = switch ($file.Extension.ToLowerInvariant()) {
            ".py"   { "python" }
            ".toml" { "toml" }
            ".json" { "json" }
            ".md"   { "markdown" }
            ".csv"  { "csv" }
            ".txt"  { "text" }
            default { "text" }
        }

        [void] $builder.AppendLine("")
        [void] $builder.AppendLine("---")
        [void] $builder.AppendLine("")
        [void] $builder.AppendLine(
            "## File: ``$relativePath``"
        )
        [void] $builder.AppendLine("")
        [void] $builder.AppendLine(
            "````$language"
        )

        $content = Get-Content `
            -Path $file.FullName `
            -Raw `
            -Encoding UTF8

        if ($null -eq $content) {
            $content = ""
        }

        [void] $builder.AppendLine(
            $content.TrimEnd()
        )
        [void] $builder.AppendLine("````")
    }

    [System.IO.File]::WriteAllText(
        $OutputPath,
        $builder.ToString(),
        [System.Text.UTF8Encoding]::new($false)
    )
}


$treePath = Join-Path $outputRoot "01_project_tree.txt"

tree /F /A |
    Out-File `
        -FilePath $treePath `
        -Encoding utf8


Write-SourceBundle `
    -Paths @(
        (Join-Path $projectRoot "src")
    ) `
    -OutputPath (
        Join-Path $outputRoot "02_src_sources.md"
    ) `
    -Extensions @(
        ".py"
    )


Write-SourceBundle `
    -Paths @(
        (Join-Path $projectRoot "test")
    ) `
    -OutputPath (
        Join-Path $outputRoot "03_test_sources.md"
    ) `
    -Extensions @(
        ".py"
    )


Write-SourceBundle `
    -Paths @(
        (Join-Path $projectRoot "scripts"),
        (Join-Path $projectRoot "pyproject.toml"),
        (Join-Path $projectRoot "README.md")
    ) `
    -OutputPath (
        Join-Path $outputRoot "04_scripts_and_config.md"
    ) `
    -Extensions @(
        ".py",
        ".toml",
        ".md"
    )


Write-SourceBundle `
    -Paths @(
        (Join-Path $projectRoot "knowledge_bases")
    ) `
    -OutputPath (
        Join-Path $outputRoot "05_knowledge_base_metadata.md"
    ) `
    -Extensions @(
        ".json"
    )


Write-Host ""
Write-Host "Copilot review package created:"
Write-Host $outputRoot
Write-Host ""

Get-ChildItem `
    -Path $outputRoot `
    -File |
    Select-Object Name,Length |
    Format-Table -AutoSize