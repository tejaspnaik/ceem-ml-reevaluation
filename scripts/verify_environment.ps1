# Environment diagnostic: tool versions, Python packages, a tiny model fit, CloudSim 5.0, simulator self-test, raw data.
# Usage: .\scripts\verify_environment.ps1      (exit code 1 if any check fails)
$root = Split-Path -Parent $PSScriptRoot
$py = Join-Path $root '.venv\Scripts\python.exe'
$failed = @()
function Check($name, [scriptblock]$body) {
    try { $out = & $body; Write-Host "[PASS] $name $out" }
    catch { Write-Host "[FAIL] $name -> $($_.Exception.Message)"; $script:failed += $name }
}

Check 'java'   { $v = (cmd /c 'java -version 2>&1' | Select-Object -First 1); if ($v -notmatch '"(1[7-9]|2\d)') { throw "need JDK 17+, got $v" }; $v }
Check 'maven'  { (cmd /c 'mvn -v 2>&1' | Select-Object -First 1) }
Check 'git'    { (git --version) }
Check 'python venv' { if (-not (Test-Path $py)) { throw 'run: python -m venv .venv; .\.venv\Scripts\python.exe -m pip install -r requirements.txt' }; (& $py --version) }
Check 'python packages + tiny models' {
    $code = @'
import numpy, pandas, pyarrow, sklearn, scipy, matplotlib, yaml, torch
from sklearn.ensemble import GradientBoostingRegressor
rng = numpy.random.default_rng(0); x = rng.random((200, 3)); y = x @ [1.0, 2.0, 3.0]
assert GradientBoostingRegressor(n_estimators=50).fit(x[:150], y[:150]).score(x[150:], y[150:]) > 0.8
torch.manual_seed(0); lstm = torch.nn.LSTM(1, 8, batch_first=True); head = torch.nn.Linear(8, 1)
opt = torch.optim.Adam(list(lstm.parameters()) + list(head.parameters()), 1e-2)
xs = torch.rand(64, 12, 1); ys = xs[:, -1, :]
losses = []
for _ in range(200):
    opt.zero_grad(); loss = ((head(lstm(xs)[0][:, -1]) - ys) ** 2).mean(); loss.backward(); opt.step(); losses.append(loss.item())
assert losses[-1] < 0.2 * losses[0], (losses[0], losses[-1])  # training must reduce the loss at least 5x
print(f"numpy {numpy.__version__} pandas {pandas.__version__} sklearn {sklearn.__version__} torch {torch.__version__}")
'@
    $r = $code | & $py -; if ($LASTEXITCODE -ne 0) { throw 'import or tiny-model check failed' }; $r }
Check 'CloudSim 5.0 in local Maven repo' {
    $jar = Join-Path $env:USERPROFILE '.m2\repository\org\cloudbus\cloudsim\cloudsim\5.0\cloudsim-5.0.jar'
    if (-not (Test-Path $jar)) { throw 'run .\scripts\build_simulator.ps1' }; $jar }
Check 'simulator self-test' {
    $jar = Join-Path $root 'simulator\target\ceem-sim.jar'
    if (-not (Test-Path $jar)) { throw 'run .\scripts\build_simulator.ps1' }
    $r = java -jar $jar --selftest 2>&1; if ($LASTEXITCODE -ne 0) { throw "self-test failed: $r" }; ($r | Select-Object -Last 1) }
Check 'raw Google task_events' { $n = (Get-ChildItem (Join-Path $root 'data\raw\google_task_events\task_events') -Filter 'part-*.csv.gz').Count; if ($n -ne 500) { throw "found $n of 500 parts" }; "$n parts" }
Check 'raw Google task_usage'  { $n = (Get-ChildItem (Join-Path $root 'data\raw\google_trace') -Filter 'part-*.csv.gz').Count; if ($n -ne 500) { throw "found $n of 500 parts" }; "$n parts" }
Check 'raw carbon zones' { $z = 'DE','FR','IN-SO','PL','SE' | Where-Object { -not (Test-Path (Join-Path $root "data\raw\carbon\$_.csv")) }; if ($z) { throw "missing: $z" }; '5 zones' }

if ($failed.Count) { Write-Host "`n$($failed.Count) check(s) failed: $($failed -join ', ')"; exit 1 }
Write-Host "`nAll checks passed."
