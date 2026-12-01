param(
    [string]$OutputDirectory = (Join-Path ([System.IO.Path]::GetTempPath()) "videoexpress-windows-build")
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$stage = Join-Path ([System.IO.Path]::GetTempPath()) ("videoexpress-stage-" + [guid]::NewGuid().ToString("N"))
$package = Join-Path $stage "videoexpress_autocreator"
$static = Join-Path $package "static"

try {
    New-Item -ItemType Directory -Force $static | Out-Null
    New-Item -ItemType Directory -Force $OutputDirectory | Out-Null
    Get-ChildItem -Path $root -Filter "*.py" -File | Copy-Item -Destination $package
    Copy-Item (Join-Path $root "Static\index.html") $static
    Copy-Item (Join-Path $root "Static\studio.html") $static
    Copy-Item (Join-Path $root "Static\vendor") (Join-Path $static "vendor") -Recurse
    @'
from videoexpress_autocreator.main import main

main()
'@ | Set-Content (Join-Path $stage "run.py") -Encoding utf8

    $staticData = "$static;videoexpress_autocreator\static"
    $arguments = @(
        "-m", "PyInstaller", "--noconfirm", "--clean", "--onefile",
        "--name", "VideoExpressAutoCreator", "--paths", $stage,
        "--distpath", $OutputDirectory, "--workpath", (Join-Path $stage "work"),
        "--specpath", $stage, "--collect-all", "playwright",
        "--add-data", $staticData, (Join-Path $stage "run.py")
    )
    & python @arguments
    if ($LASTEXITCODE -ne 0) {
        throw "PyInstaller failed with exit code $LASTEXITCODE."
    }

    $exe = Join-Path $OutputDirectory "VideoExpressAutoCreator.exe"
    if (-not (Test-Path $exe -PathType Leaf)) {
        throw "PyInstaller did not create $exe."
    }
    Write-Output $exe
}
finally {
    if (Test-Path $stage) {
        Remove-Item -LiteralPath $stage -Recurse -Force
    }
}
