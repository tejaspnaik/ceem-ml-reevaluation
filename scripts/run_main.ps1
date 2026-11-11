# MAIN SETUP (profile `main`, A-73..A-77): Google 2019 cell a tasks + co-temporal May 2019 Electricity Maps data for five
# America/New_York-time zones; 8 algorithms incl. NPA, DVFS-only, LR-MMT, greedy_min_ci; CEEM-ML with temporal shifting.
# Outputs under data\main, models\main, results\main. Needs data\raw\google2019 (scripts\bigquery) and
# data\raw\carbon2019_et (python ml\fetch_carbon.py --start 2019-05-02T03:00:00Z --out data\raw\carbon2019_et --zones ...).
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
$env:CEEM_PROFILE = 'main'
try {
    & (Join-Path $PSScriptRoot 'prepare_data.ps1') -Steps 'events,usage,carbon,synthetic,samples'
    & (Join-Path $PSScriptRoot 'train_models.ps1')
    & (Join-Path $PSScriptRoot 'run_simulations.ps1') -Plan all
    & (Join-Path $PSScriptRoot 'evaluate_results.ps1')
    & $py (Join-Path $root 'experiments\milp_check.py'); if ($LASTEXITCODE -ne 0) { throw 'MILP check failed' }
} finally {
    Remove-Item Env:CEEM_PROFILE
}
