$ErrorActionPreference = "Stop"
$destinationDirectory = Join-Path $PSScriptRoot "..\data\models"
$destination = Join-Path $destinationDirectory "hand_landmarker.task"
$source = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"

New-Item -ItemType Directory -Force -Path $destinationDirectory | Out-Null
if (Test-Path -LiteralPath $destination) {
    Write-Output "Model already exists: $destination"
    exit 0
}

$temporary = "$destination.download"
try {
    Invoke-WebRequest -Uri $source -OutFile $temporary
    Move-Item -LiteralPath $temporary -Destination $destination
    Write-Output "Downloaded: $destination"
}
finally {
    if (Test-Path -LiteralPath $temporary) {
        Remove-Item -LiteralPath $temporary
    }
}
