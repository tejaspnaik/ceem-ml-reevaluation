# Professor Brief — Reproducing CEEM-ML

## The problem in one paragraph

Data centres use about 1–1.5 % of the world's electricity, and the carbon cost of that electricity depends on *where*
and *when* it is drawn: one kWh from the Swedish grid emitted about 24 g of CO2 in our data, one kWh in Poland about
640 g. The paper proposes CEEM-ML, a scheduler that predicts how busy each virtual machine (VM) will be and how clean
each grid will be, and uses those predictions to decide where VMs run, when idle servers can sleep, and how far CPU
frequency can be lowered — trading energy, carbon and service quality against each other in one objective function.
We rebuilt the method from the paper's description, ran it against three baselines in CloudSim 5.0, and compared the
results with what the paper claims.

## The pieces, and how they fit

**What the LSTM predicts (Eq. 1).** For every running VM, the CPU utilisation (0–1) of the next 5-minute window, from
the previous 12 windows (one hour). It is trained on 8,000 windows of real Google tasks from the first 80 % of the
month and tested on 2,000 windows from the last 20 %.

**What the GBR predicts (Eq. 2).** For each of five grid zones (DE, FR, IN-SO, PL, SE), the carbon intensity of the next
hour in gCO2/kWh, from the current and recent intensities, the renewable share and the hour of day.

**Why prediction helps.** A reactive scheduler sees what happened in the last window and reacts afterwards; a
predictive one can avoid overloading a host *before* it happens, and can prefer a zone that will be clean in the next
hour. In our implementation the forecasts are produced in Python and handed to the simulator as CSV files; each
forecast uses only data from before the moment it is used.

**How CloudSim represents the data centre.** CloudSim 5.0 is a discrete-event simulator. We model 100 physical
hosts — 35 with 8 cores/32 GB, 35 with 12 cores/48 GB, 30 with 16 cores/64 GB — spread over the five zones. Each real
Google task becomes one VM running one "cloudlet" whose CPU demand follows the task's measured usage every 5 minutes.
Tasks arrive at their real times; every 300 s the scheduler runs; when a task finishes, the simulator records the
exact time so we can check its deadline.

**How CEEM-ML chooses hosts and consolidates.** For every possible host it computes how much the objective
`F = α·energy + β·carbon + γ·SLA risk + λ·migration energy` would change if the VM were placed there, and picks the
smallest change, provided the host has enough memory, a vCPU budget, and expected utilisation ≤ 80 %. Waking a sleeping
host costs its idle power, so the scheduler fills running hosts first; between running hosts it prefers the cleaner
zone. Every 5 minutes it also moves VMs off hosts expected to exceed 80 %, and empties hosts expected below 20 % — but
only if moving their VMs and putting the host to sleep actually lowers F. The weights α, β, γ change every tick: more
load raises α, a dirtier grid than the last 24 h raises β, and a rising share of late tasks raises γ.

**What DVFS changes.** Dynamic Voltage and Frequency Scaling lowers a server's clock and voltage. Dynamic power scales
with V²·f, so the same work costs less energy at lower voltage — but each core becomes slower, so a busy VM can be
throttled and finish late. CEEM-ML picks, per host, the lowest-power frequency level whose expected share of throttled
VMs stays within 5 % (the SLA limit δ of Eq. 5).

**How energy and carbon are calculated.** A powered-on host draws `P = P_idle + (P_max − P_idle) · (V/V₀)² · U`
(idle and maximum watts from SPECpower measurements of real 2012 servers); a sleeping host draws 0 W. Because the
simulator only changes allocations at events, power is constant between events, so energy is the exact sum of
power × time. Carbon is energy × the *observed* intensity of that host's zone in that hour. Worked example (our unit
test): one 2-core VM at 50 % on a 4-core 100/200 W host for 600 s → U = 0.25, P = 125 W, E = 75 kJ = 0.0208 kWh;
12.5 g CO2 in Poland, 0.42 g in Sweden.

**The three baselines.**
* **EAH** (energy-aware heuristic): reacts to last window's measured utilisation; moves VMs off hosts above 80 %,
  empties hosts below 20 %, places VMs where power rises least; ignores carbon; no DVFS.
* **SVC** (static consolidation): packs VMs first-fit by reserved memory and vCPUs, never moves them, ignores carbon.
* **RLS** (reinforcement learning): Q-learning chooses, for each placement, one of four rules (lowest power, cleanest
  zone, least loaded, most loaded) from a 12-state table trained on 40 earlier windows; its reward uses the same
  energy, carbon and risk terms as CEEM-ML, so it is a carbon-aware learned competitor.

## Commands

| What | Command |
|---|---|
| Model **training** (LSTM, GBR) + evaluation + forecasts | `.\scripts\train_models.ps1` (runs `ml\train_lstm.py`, `ml\train_gbr.py`, `ml\evaluate_predictors.py`, `ml\predict.py`) |
| **Build CloudSim** 5.0 and the simulator, run its tests | `.\scripts\build_simulator.ps1` |
| **Run one CloudSim** simulation | `java -jar simulator\target\ceem-sim.jar <run.properties>`; sanity check `--selftest` |
| **Experiment matrix** (RLS training, 400 runs, 195 sensitivity runs) | `.\scripts\run_simulations.ps1` |
| Statistics and figures | `.\scripts\evaluate_results.ps1` |
| Everything from raw data | `.\experiments\run_all.ps1` |

## How improvements are calculated

For each workload, task count and baseline: `improvement = (baseline − CEEM-ML) / baseline × 100` on the mean of 10
runs (for utilisation: `(CEEM-ML − baseline) / baseline × 100`, also reported in percentage points). The headline is
the average over the 10 (workload × task-count) conditions. Significance uses the 100 seed-paired differences per
baseline: paired t-test and Wilcoxon test, Holm-corrected, p < 0.01 required for both.

## Did we reproduce the paper?

| Claim | Paper | Ours (vs EAH / SVC / RLS) | Verdict |
|---|---|---|---|
| Energy | −27.9 % | −4.6 / −30.6 / −11.8 % | Only the SVC comparison matches |
| Carbon | −30.6 % | −85.9 / −90.0 / −83.0 % | Much larger, because of zone shifting (−11.0 % with one zone; −28.4 % if sleeping servers draw 15 W) |
| Utilisation | +21.4 % | −10.4 / +18.7 / −10.6 % | Matches only against SVC |
| SLA violations | −17.2 % | about twice as many as EAH and RLS on Google data | Not reproduced |
| Prediction | 95.6 % accuracy, −18.3 % RMSE | 70.6 % / 96.7 %; no RMSE gain over linear regression | Not reproduced |
| p < 0.01 | yes | yes for energy and carbon; SLA and utilisation significantly worse vs EAH/RLS | Partly |

The honest summary: the *idea* works for carbon — mostly by running work where electricity is clean — and DVFS
saves energy, but in our implementation that comes at a cost in deadlines, and the forecasting models are no better
than simple regression. The paper's figures could not serve as evidence: most show unrelated content (a sector-emissions
chart for "carbon reduction", a bibliometric chart for "PUE", a biomedical chart for "statistical validation").

## Most important assumptions and limitations

* The paper omits almost every parameter; ours are documented with sources in `docs/assumptions_and_deviations.md`
  (power values from SPECpower, DVFS voltages from a published SpeedStep table, OpenStack overcommit defaults,
  Beloglazov thresholds).
* The 2011 Google trace and the 2026 carbon data are aligned by offset — a simulation construct. Rerunning the 2019
  trace with carbon data from the same real hours (May 2019) changed only the size of the carbon saving (91 % → 95 %
  against EAH), not the conclusions.
* Sleeping servers draw 0 W and wake instantly (CloudSim's convention); the carbon result is very sensitive to this
  (15 W per sleeping server cuts the reduction against EAH from 89.7 % to 28.4 %); migrations between countries cost the same as
  within a site. Both make consolidation and spatial shifting look easier than in reality.
* "Prediction accuracy" and the paper's baselines had to be defined by us.
* We found and worked around two bugs in CloudSim 5.0's migration code (documented, with tests).

## Five-minute walkthrough

1. Open `docs/paper_specification_and_gaps.md` §5: show the paper's inconsistencies (four names, unrelated figures).
2. `docs/dataset_report.md`: 144.6 M trace events → 75,000 tasks; checksums verified; five carbon zones.
3. `results/tables/predictor_metrics.md` and `fig05`/`fig06`: what the models predict and how well.
4. `results/raw/runs/demo__google__N100__s0__CEEM_ML/decisions.log`: the scheduler explaining each decision.
5. `fig02_carbon.png` and `fig13_energy_by_zone.png`: where the carbon savings come from.
6. `fig03_sla.png`, `fig08_paired_improvements.png`: the trade-off and the statistics.
7. `fig11_sensitivity_carbon_variation.png`, `…_dvfs_levels.png`: what drives the results.

## Likely viva questions

**Why CloudSim 5.0 exactly, and is it the real one?** The paper names it. We build CloudSim's official GitHub tag `5.0`
(commit 6790fec) from source; its POM still says 4.0, which we document. We extend it only by subclassing.

**CloudSim already has power models — why your own energy accounting?** CloudSim counts a host at 0 % utilisation as
using no energy, averages power between events, and its broker submits all VMs at time 0. We need sleep states, DVFS,
per-zone hourly carbon and tasks arriving over time, so `CeemDatacenter` integrates power exactly between events.
A unit test checks the result against a hand calculation.

**How do you know the predictions don't leak future information?** Workload forecasts for window r are computed from
windows before r only, and carbon forecasts for hour h+1 from data up to hour h. Training uses only the first 80 % of
the timeline; every evaluated run lies in the last 20 %. Tests recompute forecasts from truncated series and assert that
changing future values does not change any feature.

**Why did you not get 95.6 % accuracy?** The paper never defines accuracy. Under our definition (1 − weighted absolute
error) the carbon model scores 96.7 % and the workload model 70.6 %; on both targets a linear regression on the same
inputs is as good as LSTM/GBR.

**Why is the carbon reduction so much larger than the paper's?** Our 100 hosts sit in five real grid zones whose
intensity differs up to 25×, and CEEM-ML's carbon term moves work into Sweden and France. With all hosts in Germany the
reduction against EAH is 11.0 %, close to the energy difference. If sleeping servers draw 15 W instead of 0 W, it
falls to 28.4 %, because idle servers in dirty zones keep emitting whatever the scheduler does.

**Why are SLA violations worse?** Two effects on the Google trace: tasks of the same job arrive together with
correlated, often high, CPU use that no scheduler can know in advance, and CEEM-ML lowers CPU frequency based on
forecasts that under-predict high utilisation, which slows some VMs past their deadline. Without DVFS CEEM-ML's
violations fall from 8.7 % to 5.2 % (N = 500 study) while energy rises 15 %. With a looser deadline (1.5× duration) the
gap to EAH almost disappears.

**Is the RL baseline fair?** It is trained on separate, earlier data; its reward uses the same energy, carbon and risk
terms as CEEM-ML; it sees the same tasks, hosts and constraints. It is simpler than state-of-the-art deep RL, which we
list as a limitation.

**Did you tune CEEM-ML to win?** No. Design choices were made on training-period windows. One early test-window probe
revealed that our first DVFS rule ignored the SLA constraint; we changed it for a stated reason, disclosed this,
and kept the old rule as a reported sensitivity case. After freezing, nothing was changed, and the results include where
CEEM-ML loses.

**How significant are the results?** With 100 paired runs per baseline, energy and carbon improvements have
Holm-adjusted p far below 0.01 in both a t-test and a Wilcoxon test; so do the *worse* SLA and utilisation results
against EAH and RLS. Per condition (10 runs) the Wilcoxon test cannot reach 0.01 after correction, which we report.

**What is PUE in your results?** It cannot be computed: PUE needs total facility energy and we model only IT energy.
We report energy per completed task instead; the paper's "PUE" figure is a bibliometric chart.

**What changes with Google's 2019 data?** Two things were tried. On the cell's hourly average, forecasting the next
hour reaches 95.8 % accuracy, the paper's number, but repeating the last hour's value does just as well. On the real
2019 tasks (exported from Google's BigQuery tables with the same selection rules, whole pipeline retrained) the tasks
are smaller and lighter than in 2011 (98 % fit one vCPU, about 10 % CPU use), so DVFS has more room: CEEM-ML uses
14.8 % less energy and 91 % less carbon than EAH, and the deadline gap shrinks from 4.5 to 0.5 percentage points (not
significant at p < 0.01). The LSTM still loses to linear regression (report §20).

**What would you do next?** A DVFS rule using quantile forecast errors (or an LSTM trained to not under-predict
peaks), network cost for moving work between countries, realistic sleep power and wake-up delay, and deferring flexible
tasks to low-carbon hours.
