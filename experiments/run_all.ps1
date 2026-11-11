# Full reproduction from raw data to figures: main setup (scripts\run_main.ps1), then the legacy 2011 setup.
#   1 environment check  2 data pipeline  3 predictor training  4 CloudSim 5.0 + simulator build/tests
#   5 experiment matrix  6 statistics and figures  7 Python test suite
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$s = Join-Path $root 'scripts'
& (Join-Path $s 'build_simulator.ps1')
& (Join-Path $s 'verify_environment.ps1'); if ($LASTEXITCODE -ne 0) { throw 'environment check failed' }
& (Join-Path $s 'run_main.ps1')                                 # MAIN SETUP: 2019 tasks + 2019 carbon -> results\main
# Legacy setup below: Google 2011 trace + 2026 carbon (Phase 0 baseline; results\raw, results\tables, results\figures)
& (Join-Path $s 'prepare_data.ps1')
& (Join-Path $s 'train_models.ps1')
& (Join-Path $s 'run_simulations.ps1') -Plan all
$py = Join-Path $root '.venv\Scripts\python.exe'
if (Test-Path (Join-Path $root 'data\raw\google2019\2019.csv')) {   # optional Google 2019 study (report section 20)
    & $py (Join-Path $root 'ml\google2019.py') --steps forecast,workload; if ($LASTEXITCODE -ne 0) { throw 'google2019 data failed' }
    & $py (Join-Path $root 'experiments\run_experiments.py') --plan google2019; if ($LASTEXITCODE -ne 0) { throw 'google2019 runs failed' }
    & $py (Join-Path $root 'ml\google2019.py') --steps compare; if ($LASTEXITCODE -ne 0) { throw 'google2019 compare failed' }
    if (Test-Path (Join-Path $root 'data\raw\google2019\usage_2019_part0.csv')) {   # 2019 per-task data (scripts\bigquery)
        & (Join-Path $s 'run_google2019.ps1')
    }
}
& (Join-Path $s 'evaluate_results.ps1')
& (Join-Path $root '.venv\Scripts\python.exe') -m pytest (Join-Path $root 'tests') -q
if ($LASTEXITCODE -ne 0) { throw 'tests failed' }
Write-Host 'Reproduction complete: see results\tables\summary.md and results\figures\'
