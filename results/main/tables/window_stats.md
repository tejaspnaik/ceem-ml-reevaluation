## A. Main matrix (10 windows; Holm over 32; positive = CEEM-ML better; SLA in pp)

| baseline | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| EAH | energy_kwh | 10 | 12.9312 | 1.9624 | 0.0 | 0.002 | 10 | 0.0 | True |
| EAH | carbon_kg | 10 | 88.8964 | 5.0883 | 0.0 | 0.002 | 10 | 0.0 | True |
| EAH | avg_util_active | 10 | 3.4538 | 2.0427 | 0.0041 | 0.0059 | 9 | 0.0609 | False |
| EAH | sla_violation_pct | 10 | -0.4793 | 0.7366 | 0.1751 | 0.0312 | 6 | 1.0 | False |
| LR_MMT | energy_kwh | 10 | 12.8576 | 2.0002 | 0.0 | 0.002 | 10 | 0.0 | True |
| LR_MMT | carbon_kg | 10 | 88.8988 | 5.0897 | 0.0 | 0.002 | 10 | 0.0 | True |
| LR_MMT | avg_util_active | 10 | 3.2615 | 2.0437 | 0.0057 | 0.0059 | 9 | 0.0792 | False |
| LR_MMT | sla_violation_pct | 10 | -0.4027 | 0.567 | 0.1426 | 0.0312 | 6 | 1.0 | False |
| RLS | energy_kwh | 10 | 15.8772 | 2.115 | 0.0 | 0.002 | 10 | 0.0 | True |
| RLS | carbon_kg | 10 | 87.5157 | 5.5352 | 0.0 | 0.002 | 10 | 0.0 | True |
| RLS | avg_util_active | 10 | -1.7933 | 2.5073 | 0.1401 | 0.1367 | 9 | 1.0 | False |
| RLS | sla_violation_pct | 10 | -0.4773 | 0.7321 | 0.1743 | 0.0312 | 6 | 1.0 | False |
| GREEDY_MIN_CI | energy_kwh | 10 | 15.7508 | 1.6632 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_MIN_CI | carbon_kg | 10 | 16.7755 | 2.3409 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_MIN_CI | avg_util_active | 10 | 0.1776 | 1.4604 | 0.7894 | 0.7969 | 5 | 1.0 | False |
| GREEDY_MIN_CI | sla_violation_pct | 10 | -0.4773 | 0.7321 | 0.1743 | 0.0312 | 6 | 1.0 | False |
| GREEDY_DVFS | energy_kwh | 10 | 1.6166 | 1.6758 | 0.057 | 0.0488 | 9 | 0.7406 | False |
| GREEDY_DVFS | carbon_kg | 10 | 2.9047 | 3.5561 | 0.0977 | 0.1172 | 8 | 1.0 | False |
| GREEDY_DVFS | avg_util_active | 10 | 0.3245 | 1.5376 | 0.6445 | 0.6504 | 5 | 1.0 | False |
| GREEDY_DVFS | sla_violation_pct | 10 | -0.3967 | 0.7337 | 0.2524 | 0.1875 | 4 | 1.0 | False |
| SVC | energy_kwh | 10 | 45.4759 | 6.2611 | 0.0 | 0.002 | 10 | 0.0 | True |
| SVC | carbon_kg | 10 | 93.0493 | 4.1824 | 0.0 | 0.002 | 10 | 0.0 | True |
| SVC | avg_util_active | 10 | 46.079 | 19.9615 | 0.0005 | 0.002 | 10 | 0.0093 | True |
| SVC | sla_violation_pct | 10 | 0.634 | 1.7996 | 0.446 | 1.0 | 5 | 1.0 | False |
| NPA | energy_kwh | 10 | 96.8426 | 0.9417 | 0.0 | 0.002 | 10 | 0.0 | True |
| NPA | carbon_kg | 10 | 99.6665 | 0.1631 | 0.0 | 0.002 | 10 | 0.0 | True |
| NPA | avg_util_active | 10 | 46.079 | 19.9615 | 0.0005 | 0.002 | 10 | 0.0093 | True |
| NPA | sla_violation_pct | 10 | 0.634 | 1.7996 | 0.446 | 1.0 | 5 | 1.0 | False |
| DVFS_ONLY | energy_kwh | 10 | 96.8186 | 0.9494 | 0.0 | 0.002 | 10 | 0.0 | True |
| DVFS_ONLY | carbon_kg | 10 | 99.6631 | 0.1657 | 0.0 | 0.002 | 10 | 0.0 | True |
| DVFS_ONLY | avg_util_active | 10 | 46.0827 | 19.7686 | 0.0005 | 0.002 | 10 | 0.0092 | True |
| DVFS_ONLY | sla_violation_pct | 10 | 0.8887 | 2.1749 | 0.3794 | 0.8125 | 3 | 1.0 | False |


## B. Forecast ablation (10 windows; Holm within family; positive = more than LSTM/GBR default)

| variant | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm |
|---|---|---|---|---|---|---|---|---|
| persistence | energy_kwh | 10 | 1.8686 | 1.8789 | 0.051 | 0.0176 | 8 | 0.3062 |
| persistence | carbon_kg | 10 | 3.0745 | 3.9719 | 0.1139 | 0.0078 | 9 | 0.5693 |
| persistence | sla_violation_pct | 10 | -0.1373 | 0.1919 | 0.14 | 0.125 | 4 | 0.5693 |
| oracle | energy_kwh | 10 | 0.8086 | 1.3483 | 0.208 | 0.1973 | 7 | 0.5693 |
| oracle | carbon_kg | 10 | 1.5678 | 2.2964 | 0.1569 | 0.1797 | 7 | 0.5693 |
| oracle | sla_violation_pct | 10 | -0.434 | 0.8011 | 0.2515 | 0.125 | 4 | 0.5693 |


## C. Risk model (10 windows; Holm within family; positive = more than LSTM/GBR default)

| variant | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm |
|---|---|---|---|---|---|---|---|---|
| conformal | energy_kwh | 10 | 0.1665 | 0.5817 | 0.5335 | 0.9805 | 7 | 1.0 |
| conformal | carbon_kg | 10 | 0.1332 | 0.4987 | 0.5605 | 0.9883 | 7 | 1.0 |
| conformal | sla_violation_pct | 10 | -0.1187 | 0.3495 | 0.4621 | 0.75 | 2 | 1.0 |
| pervm | energy_kwh | 10 | 0.7707 | 0.2898 | 0.0002 | 0.002 | 10 | 0.0018 |
| pervm | carbon_kg | 10 | 0.7543 | 0.2556 | 0.0001 | 0.002 | 10 | 0.0009 |
| pervm | sla_violation_pct | 10 | -0.16 | 0.1393 | 0.0288 | 0.0312 | 6 | 0.1731 |
| pervm_conformal | energy_kwh | 10 | 1.2143 | 0.9397 | 0.0169 | 0.002 | 10 | 0.1186 |
| pervm_conformal | carbon_kg | 10 | 1.0816 | 0.7792 | 0.0119 | 0.002 | 10 | 0.0954 |
| pervm_conformal | sla_violation_pct | 10 | -0.2153 | 0.3523 | 0.2001 | 0.25 | 3 | 0.8005 |
| pervm_conformal_d01 | energy_kwh | 10 | 5.707 | 1.7955 | 0.0001 | 0.002 | 10 | 0.0006 |
| pervm_conformal_d01 | carbon_kg | 10 | 5.8142 | 1.8533 | 0.0001 | 0.002 | 10 | 0.0006 |
| pervm_conformal_d01 | sla_violation_pct | 10 | -0.2973 | 0.3404 | 0.0796 | 0.0312 | 6 | 0.3978 |


## D. CEEM-ML deadline misses per window (sum over task counts)

| 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 104 | 0 | 7 | 4 | 1 | 9 | 10 |


Dominant window: 3 (104 of 135 misses)

| quantity | windows | n | mean | ci | p_t | p_flip | same_sign |
|---|---|---|---|---|---|---|---|
| SLA excess over EAH (pp, EAH - CEEM) | all | 10 | -0.4793 | 0.7366 | 0.1751 | 0.0312 | 6 |
| SLA excess over EAH (pp, EAH - CEEM) | without window 3 | 9 | -0.1593 | 0.1541 | 0.0444 | 0.0625 | 5 |
| per-VM cap SLA change (pp) | all | 10 | -0.16 | 0.1393 | 0.0288 | 0.0312 | 6 |
| per-VM cap SLA change (pp) | without window 3 | 9 | -0.1319 | 0.1412 | 0.0635 | 0.0625 | 5 |


## E. Sensitivity contrasts (N = 500, 5 windows, t-based 95 % CI)

| contrast | n | mean | ci | p_t | p_flip | same_sign |
|---|---|---|---|---|---|---|
| DVFS full vs none, CEEM-ML energy saving % | 5 | 17.103 | 4.883 | 0.001 | 0.062 | 5 |
| clean share 1.0: carbon lead over Greedy-min-CI % | 5 | 17.63 | 2.967 | 0.0 | 0.062 | 5 |
| clean share 1.0: carbon reduction vs EAH % | 5 | 95.391 | 1.444 | 0.0 | 0.062 | 5 |
| clean share 0.5: carbon lead over Greedy-min-CI % | 5 | 17.561 | 5.569 | 0.001 | 0.062 | 5 |
| clean share 0.5: carbon reduction vs EAH % | 5 | 90.386 | 5.564 | 0.0 | 0.062 | 5 |
| clean share 0.25: carbon lead over Greedy-min-CI % | 5 | 30.107 | 11.943 | 0.002 | 0.062 | 5 |
| clean share 0.25: carbon reduction vs EAH % | 5 | 86.92 | 7.173 | 0.0 | 0.062 | 5 |
| clean share 0.1: carbon lead over Greedy-min-CI % | 5 | 16.847 | 17.511 | 0.056 | 0.125 | 4 |
| clean share 0.1: carbon reduction vs EAH % | 5 | 76.169 | 9.35 | 0.0 | 0.062 | 5 |
| beta=0 (0.8/0/0.2, non-adaptive): carbon reduction vs EAH % | 5 | 19.191 | 11.939 | 0.011 | 0.062 | 5 |
| default weights, non-adaptive: carbon reduction vs EAH % | 5 | 95.379 | 1.433 | 0.0 | 0.062 | 5 |


## F. Zone ranking stability

| setup | hours | cleanest zone (share of hours) | cleanest zone changes (share of hour steps) | full ranking changes (share of hour steps) |
|---|---|---|---|---|
| main (May 2019, 5 US/CA zones) | 696 | {'CA-ON': 1.0} | 0.0 | 0.0489 |
| legacy (2026, DE/FR/IN-SO/PL/SE) | 696 | {'SE': 0.693, 'FR': 0.307} | 0.1122 | 0.2604 |

