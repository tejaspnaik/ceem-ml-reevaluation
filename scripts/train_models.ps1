# Phase 4: trains and evaluates both predictors, then writes the forecast hand-off for the simulator.
#   training:   ml\train_lstm.py (Eq. 1) -> models\lstm.pt      ml\train_gbr.py (Eq. 2) -> models\gbr.joblib
#   evaluation: ml\evaluate_predictors.py -> results\tables\predictor_metrics.csv / .md
#   hand-off:   ml\predict.py -> data\predictions\usage_forecasts.csv, carbon_forecasts.csv, prior.json
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
foreach ($s in 'train_lstm', 'train_gbr', 'evaluate_predictors', 'predict') {
    & $py (Join-Path $root "ml\$s.py")
    if ($LASTEXITCODE -ne 0) { throw "ml\$s.py failed" }
}
