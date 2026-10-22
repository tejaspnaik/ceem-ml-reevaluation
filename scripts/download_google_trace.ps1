# Downloads Google cluster trace clusterdata-2011-2 tables used here into the layout configs/replication.yaml expects:
#   task_events (500 parts, 1.6 GB) -> data\raw\google_task_events\task_events\
#   task_usage  (500 parts, 40 GB)  -> data\raw\google_trace\
# Public bucket, no credentials. Existing files are skipped; verify afterwards with
#   .\.venv\Scripts\python.exe ml\prepare_data.py --steps checksums
param([switch]$EventsOnly)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$base = 'https://storage.googleapis.com/clusterdata-2011-2'
$targets = [ordered]@{ task_events = 'data\raw\google_task_events\task_events'; task_usage = 'data\raw\google_trace' }
New-Item -ItemType Directory -Force (Join-Path $root 'data\raw') | Out-Null
curl.exe -sS --fail -o (Join-Path $root 'data\raw\google_SHA256SUM') "$base/SHA256SUM"
foreach ($table in $targets.Keys) {
    if ($EventsOnly -and $table -eq 'task_usage') { continue }
    $dir = Join-Path $root $targets[$table]
    New-Item -ItemType Directory -Force $dir | Out-Null
    foreach ($i in 0..499) {
        $name = 'part-{0:d5}-of-00500.csv.gz' -f $i
        $dest = Join-Path $dir $name
        if (Test-Path $dest) { continue }
        curl.exe -sS --fail --retry 3 -o $dest "$base/$table/$name"
        if ($LASTEXITCODE -ne 0) { throw "download failed: $table/$name" }
    }
    Write-Host "$table complete"
}
