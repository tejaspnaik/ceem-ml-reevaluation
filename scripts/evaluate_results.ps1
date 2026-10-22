# Phases 9-10: statistics, claim comparison and all figures, regenerated from results\raw\runs.csv.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
foreach ($s in 'evaluate_results', 'make_figures') {
    & $py (Join-Path $root "experiments\$s.py")
    if ($LASTEXITCODE -ne 0) { throw "experiments\$s.py failed" }
}
