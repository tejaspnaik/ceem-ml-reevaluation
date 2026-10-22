# Phase 8: RLS training (if no Q-table yet), the fixed-configuration matrix (400 runs) and the sensitivity studies.
# Usage: .\scripts\run_simulations.ps1 [-Plan all|main|sensitivity|demo|smoke|train-rls] [-RerunFailed]
param([string]$Plan = 'all', [switch]$RerunFailed)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$pyArgs = @((Join-Path $root 'experiments\run_experiments.py'), '--plan', $Plan)
if ($RerunFailed) { $pyArgs += '--rerun-failed' }
& (Join-Path $root '.venv\Scripts\python.exe') @pyArgs
if ($LASTEXITCODE -ne 0) { throw "simulation plan '$Plan' had failures (see results\raw\runs.csv)" }
