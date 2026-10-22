# Full reproduction from raw data to figures (about 25 minutes on an 8-core laptop once data\raw is in place).
#   1 environment check  2 data pipeline  3 predictor training  4 CloudSim 5.0 + simulator build/tests
#   5 experiment matrix  6 statistics and figures  7 Python test suite
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$s = Join-Path $root 'scripts'
& (Join-Path $s 'build_simulator.ps1')
& (Join-Path $s 'verify_environment.ps1'); if ($LASTEXITCODE -ne 0) { throw 'environment check failed' }
& (Join-Path $s 'prepare_data.ps1')
& (Join-Path $s 'train_models.ps1')
& (Join-Path $s 'run_simulations.ps1') -Plan all
& (Join-Path $s 'evaluate_results.ps1')
& (Join-Path $root '.venv\Scripts\python.exe') -m pytest (Join-Path $root 'tests') -q
if ($LASTEXITCODE -ne 0) { throw 'tests failed' }
Write-Host 'Reproduction complete: see results\tables\summary.md and results\figures\'
