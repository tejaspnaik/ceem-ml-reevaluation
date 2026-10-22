# Phase 3: builds data/processed from data/raw (reads ~42 GB; roughly 10-20 minutes).
# Usage: .\scripts\prepare_data.ps1 [-Steps events,usage,carbon,synthetic,samples,report]
param([string]$Steps = 'events,usage,carbon,synthetic,samples,report')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
& (Join-Path $root '.venv\Scripts\python.exe') (Join-Path $root 'ml\prepare_data.py') --steps $Steps
if ($LASTEXITCODE -ne 0) { throw 'data preparation failed' }
