# Full pipeline on Google 2019 per-task data (scripts\bigquery\README.md) instead of 2011: data, LSTM/GBR training,
# RLS training, the 200-run main matrix (Google source) and statistics, with every output under data\2019, models\2019
# and results\2019 (profile google2019 in configs\replication.yaml), so the 2011 results are untouched.
# Finally compares 2011 / 2019 per task / 2019 calibrated / synthetic -> results\tables\google2019_comparison.md.
# -ConfigProfile google2019_carbon2019 uses the May 2019 carbon data instead (ml\fetch_carbon.py; outputs under *2019_carbon2019).
param([string]$ConfigProfile = 'google2019')
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
$env:CEEM_PROFILE = $ConfigProfile
try {
    & (Join-Path $PSScriptRoot 'prepare_data.ps1') -Steps 'events,usage,carbon,synthetic,samples'
    & (Join-Path $PSScriptRoot 'train_models.ps1')
    & (Join-Path $PSScriptRoot 'run_simulations.ps1') -Plan main
    & $py (Join-Path $root 'experiments\evaluate_results.py'); if ($LASTEXITCODE -ne 0) { throw 'evaluation failed' }
} finally {
    Remove-Item Env:CEEM_PROFILE
}
& $py (Join-Path $root 'ml\google2019.py') --steps compare; if ($LASTEXITCODE -ne 0) { throw 'comparison failed' }
