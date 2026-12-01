# Follow-up experiments (future-scope items 1-2)

Window-level analysis as in `window_stats.md`: paired differences averaged over the 5 task counts within each of the 10 test windows; paired t-test, t-based 95 % CI, Holm within each family; significant = Holm p < 0.01 and >= 9 of 10 windows agree in sign. `X vs Y`: positive = X better (less energy/carbon/SLA violations, more utilisation); energy/carbon/util in %, SLA in percentage points.

## 1. Greedy + DVFS baseline (main setup, 50 runs per scheduler)

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CEEM_ML | 0.6608 | 0.0261 | 0.5147 | 0.1447 | 0.45 |
| EAH | 0.7474 | 0.2247 | 0.0353 | 0.1392 | 1.0 |
| GREEDY_DVFS | 0.6783 | 0.0289 | 0.118 | 0.144 | 0.4643 |
| GREEDY_MIN_CI | 0.7962 | 0.0337 | 0.0373 | 0.1443 | 1.0 |

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML vs GREEDY_DVFS | energy_kwh | 10 | 1.6166 | 1.6758 | 0.057 | 0.0488 | 9 | 0.2848 | False |
| CEEM_ML vs GREEDY_DVFS | carbon_kg | 10 | 2.9047 | 3.5561 | 0.0977 | 0.1172 | 8 | 0.3908 | False |
| CEEM_ML vs GREEDY_DVFS | sla_violation_pct | 10 | -0.3967 | 0.7337 | 0.2524 | 0.1875 | 4 | 0.4511 | False |
| CEEM_ML vs GREEDY_MIN_CI | energy_kwh | 10 | 15.7508 | 1.6632 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML vs GREEDY_MIN_CI | carbon_kg | 10 | 16.7755 | 2.3409 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML vs GREEDY_MIN_CI | sla_violation_pct | 10 | -0.4773 | 0.7321 | 0.1743 | 0.0312 | 6 | 0.4511 | False |
| GREEDY_DVFS vs GREEDY_MIN_CI | energy_kwh | 10 | 14.3266 | 2.3402 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_DVFS vs GREEDY_MIN_CI | carbon_kg | 10 | 14.1688 | 2.204 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_DVFS vs GREEDY_MIN_CI | sla_violation_pct | 10 | -0.0807 | 0.1161 | 0.1504 | 0.125 | 4 | 0.4511 | False |


## 2. Zones whose cleanest zone changes (profile swing: CAISO, PACW, ERCOT, SPP, AZPS)

Cleanest zone in the 80 test-run hours: {'US-CAL-CISO': 49, 'US-NW-PACW': 31}. Forecast quality for picking it:

| forecast | hours | wrong cleanest zone | mean regret g/kWh | mean cleanest g/kWh |
|---|---|---|---|---|
| GBR (issued h-1) | 80 | 6 | 2.51 | 125.1 |
| persistence (C(h-1)) | 80 | 10 | 2.98 | 125.1 |
| perfect | 80 | 0 | 0.0 | 125.1 |

### Run means

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CEEM_ML LSTM/GBR | 0.6423 | 0.0747 | 0.5733 | 0.1442 | 0.448 |
| CEEM_ML perfect | 0.652 | 0.0763 | 0.076 | 0.1438 | 0.4517 |
| CEEM_ML persistence | 0.6576 | 0.0767 | 0.336 | 0.1407 | 0.4531 |
| EAH | 0.7474 | 0.2579 | 0.0353 | 0.1392 | 1.0 |
| GREEDY_DVFS | 0.6783 | 0.0789 | 0.118 | 0.144 | 0.4643 |
| GREEDY_MIN_CI | 0.7962 | 0.0926 | 0.0373 | 0.1443 | 1.0 |

### Forecast ablation (family of 6)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML LSTM/GBR vs CEEM_ML persistence | energy_kwh | 10 | 1.5035 | 1.4441 | 0.0429 | 0.0117 | 9 | 0.2576 | False |
| CEEM_ML LSTM/GBR vs CEEM_ML persistence | carbon_kg | 10 | 1.5605 | 1.6459 | 0.0606 | 0.0078 | 9 | 0.2764 | False |
| CEEM_ML LSTM/GBR vs CEEM_ML persistence | sla_violation_pct | 10 | -0.2373 | 0.4283 | 0.2416 | 0.125 | 4 | 0.4831 | False |
| CEEM_ML perfect vs CEEM_ML LSTM/GBR | energy_kwh | 10 | -1.0072 | 1.0353 | 0.0553 | 0.0566 | 8 | 0.2764 | False |
| CEEM_ML perfect vs CEEM_ML LSTM/GBR | carbon_kg | 10 | -1.8002 | 1.9252 | 0.0635 | 0.0312 | 8 | 0.2764 | False |
| CEEM_ML perfect vs CEEM_ML LSTM/GBR | sla_violation_pct | 10 | 0.4973 | 0.9083 | 0.2468 | 0.0625 | 5 | 0.4831 | False |

### Context: CEEM-ML vs baselines in this setup (family of 9)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML LSTM/GBR vs EAH | energy_kwh | 10 | 14.7781 | 2.3531 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs EAH | carbon_kg | 10 | 65.1316 | 10.9764 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs EAH | sla_violation_pct | 10 | -0.538 | 0.8391 | 0.1809 | 0.0312 | 6 | 0.5407 | False |
| CEEM_ML LSTM/GBR vs GREEDY_MIN_CI | energy_kwh | 10 | 17.459 | 2.3143 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs GREEDY_MIN_CI | carbon_kg | 10 | 17.3085 | 2.6015 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs GREEDY_MIN_CI | sla_violation_pct | 10 | -0.536 | 0.8346 | 0.1802 | 0.0312 | 6 | 0.5407 | False |
| CEEM_ML LSTM/GBR vs GREEDY_DVFS | energy_kwh | 10 | 3.6529 | 1.8013 | 0.0013 | 0.002 | 10 | 0.0066 | True |
| CEEM_ML LSTM/GBR vs GREEDY_DVFS | carbon_kg | 10 | 3.8811 | 3.035 | 0.0178 | 0.0098 | 9 | 0.0712 | False |
| CEEM_ML LSTM/GBR vs GREEDY_DVFS | sla_violation_pct | 10 | -0.4553 | 0.8324 | 0.2472 | 0.1875 | 4 | 0.5407 | False |


## 4. Inter-zone costs (N = 500, 10 windows; home zone US-MIDA-PJM; one factor at a time)

Default: {'net.home_zone': 'US-MIDA-PJM', 'net.data_gb': 0.5, 'net.kwh_per_gb': 0.015, 'net.wan_mbps': 100, 'net.foreign_zones': 'CA-ON', 'net.resident_share': 0}. `stay_home` = EAH with every task pinned to the home zone. Network energy is included in energy_kwh and carbon_kg.

### Run means

| label | energy_kwh | carbon_kg | net_energy_kwh | net_share_pct | sla_violation_pct | remote_starts | migrations_cross_zone | resident_tasks |
|---|---|---|---|---|---|---|---|---|
| CEEM_ML data_0.1 | 1.5147 | 0.1965 | 0.876 | 58.47 | 0.78 | 500.0 | 4.0 | 0.0 |
| CEEM_ML data_2 | 15.8847 | 3.4066 | 15.234 | 95.9439 | 36.2 | 500.0 | 3.9 | 0.0 |
| CEEM_ML default | 4.5388 | 0.8723 | 3.9 | 86.2373 | 0.88 | 500.0 | 4.0 | 0.0 |
| CEEM_ML kwh_0 | 0.6388 | 0.0157 | 0.0 | 0.0 | 0.88 | 500.0 | 4.0 | 0.0 |
| CEEM_ML kwh_0.06 | 16.2388 | 3.4423 | 15.6 | 96.0947 | 0.88 | 500.0 | 4.0 | 0.0 |
| CEEM_ML off | 0.6375 | 0.0156 | 0.0 | 0.0 | 0.68 | 0.0 | 4.0 | 0.0 |
| CEEM_ML resident_0.5 | 7.4168 | 1.488 | 6.7898 | 91.5192 | 1.04 | 500.0 | 80.5 | 240.0 |
| CEEM_ML resident_1 | 4.5387 | 1.3286 | 3.9 | 86.2376 | 0.72 | 500.0 | 4.0 | 500.0 |
| EAH data_0.1 | 6.0253 | 1.8765 | 5.2611 | 87.4293 | 0.54 | 397.7 | 145.7 | 0.0 |
| EAH data_2 | 21.6266 | 7.1196 | 20.757 | 96.0678 | 28.52 | 398.6 | 145.7 | 0.0 |
| EAH default | 9.3828 | 3.0199 | 8.6115 | 91.8477 | 0.74 | 398.7 | 147.9 | 0.0 |
| EAH kwh_0 | 0.7713 | 0.2253 | 0.0 | 0.0 | 0.74 | 398.7 | 147.9 | 0.0 |
| EAH kwh_0.06 | 35.2173 | 11.4038 | 34.446 | 97.8144 | 0.74 | 398.7 | 147.9 | 0.0 |
| EAH off | 0.7379 | 0.2266 | 0.0 | 0.0 | 0.06 | 0.0 | 129.5 | 0.0 |
| EAH resident_0.5 | 8.8819 | 3.0621 | 8.1135 | 91.3685 | 0.78 | 388.7 | 137.9 | 240.0 |
| EAH resident_1 | 8.426 | 3.3161 | 7.6568 | 90.9 | 0.76 | 372.1 | 128.4 | 500.0 |
| EAH stay_home | 0.7719 | 0.3405 | 0.0 | 0.0 | 0.16 | 0.0 | 0.0 | 500.0 |
| GREEDY_DVFS data_0.1 | 1.487 | 0.192 | 0.8256 | 57.1277 | 0.2 | 500.0 | 2.4 | 0.0 |
| GREEDY_DVFS data_2 | 15.8006 | 3.3975 | 15.138 | 95.8472 | 35.64 | 500.0 | 2.3 | 0.0 |
| GREEDY_DVFS default | 4.5008 | 0.867 | 3.84 | 85.6929 | 0.32 | 500.0 | 2.4 | 0.0 |
| GREEDY_DVFS kwh_0 | 0.6608 | 0.0162 | 0.0 | 0.0 | 0.32 | 500.0 | 2.4 | 0.0 |
| GREEDY_DVFS kwh_0.06 | 16.0208 | 3.4192 | 15.36 | 95.9135 | 0.32 | 500.0 | 2.4 | 0.0 |
| GREEDY_DVFS off | 0.6596 | 0.0162 | 0.0 | 0.0 | 0.18 | 0.0 | 2.4 | 0.0 |
| GREEDY_DVFS resident_0.5 | 6.4721 | 1.31 | 5.826 | 89.9307 | 0.82 | 500.0 | 54.0 | 240.0 |
| GREEDY_DVFS resident_1 | 4.5008 | 1.3174 | 3.84 | 85.6929 | 0.32 | 500.0 | 2.4 | 500.0 |
| GREEDY_MIN_CI data_0.1 | 1.5921 | 0.1942 | 0.8193 | 53.2317 | 0.06 | 500.0 | 2.2 | 0.0 |
| GREEDY_MIN_CI data_2 | 15.8997 | 3.3991 | 15.126 | 95.1856 | 35.44 | 500.0 | 2.1 | 0.0 |
| GREEDY_MIN_CI default | 4.6054 | 0.869 | 3.8325 | 83.6794 | 0.18 | 500.0 | 2.2 | 0.0 |
| GREEDY_MIN_CI kwh_0 | 0.7729 | 0.019 | 0.0 | 0.0 | 0.18 | 500.0 | 2.2 | 0.0 |
| GREEDY_MIN_CI kwh_0.06 | 16.1029 | 3.419 | 15.33 | 95.2531 | 0.18 | 500.0 | 2.2 | 0.0 |
| GREEDY_MIN_CI off | 0.7719 | 0.0189 | 0.0 | 0.0 | 0.06 | 0.0 | 2.2 | 0.0 |
| GREEDY_MIN_CI resident_0.5 | 6.5762 | 1.3218 | 5.8148 | 88.3538 | 0.64 | 500.0 | 53.7 | 240.0 |
| GREEDY_MIN_CI resident_1 | 4.6054 | 1.3378 | 3.8325 | 83.6794 | 0.18 | 500.0 | 2.2 | 500.0 |

### CEEM-ML vs baselines (family of 48)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML off vs EAH off | carbon_kg | 10 | 93.396 | 2.6952 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML off vs EAH off | energy_kwh | 10 | 15.1688 | 4.2235 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML off vs EAH off | sla_violation_pct | 10 | -0.62 | 1.0082 | 0.1976 | 0.0312 | 6 | 1.0 | False |
| CEEM_ML off vs GREEDY_DVFS off | carbon_kg | 10 | 2.8226 | 2.6958 | 0.042 | 0.0449 | 7 | 0.588 | False |
| CEEM_ML off vs EAH stay_home | carbon_kg | 10 | 95.8118 | 1.032 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML off vs EAH stay_home | energy_kwh | 10 | 17.4343 | 2.2814 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML default vs EAH default | carbon_kg | 10 | 68.5359 | 7.8795 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML default vs EAH default | energy_kwh | 10 | 49.9149 | 7.308 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML default vs EAH default | sla_violation_pct | 10 | -0.14 | 1.1427 | 0.7879 | 0.9453 | 5 | 1.0 | False |
| CEEM_ML default vs GREEDY_DVFS default | carbon_kg | 10 | -0.5614 | 1.431 | 0.3979 | 0.9883 | 7 | 1.0 | False |
| CEEM_ML default vs EAH stay_home | carbon_kg | 10 | -214.5995 | 97.779 | 0.0008 | 0.002 | 10 | 0.0152 | False |
| CEEM_ML default vs EAH stay_home | energy_kwh | 10 | -586.7352 | 185.7823 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML data_0.1 vs EAH data_0.1 | carbon_kg | 10 | 87.8315 | 4.5366 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML data_0.1 vs EAH data_0.1 | energy_kwh | 10 | 74.5077 | 4.4032 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML data_0.1 vs EAH data_0.1 | sla_violation_pct | 10 | -0.24 | 0.9999 | 0.6003 | 0.875 | 5 | 1.0 | False |
| CEEM_ML data_0.1 vs GREEDY_DVFS data_0.1 | carbon_kg | 10 | -1.6432 | 4.4436 | 0.4245 | 0.9883 | 7 | 1.0 | False |
| CEEM_ML data_0.1 vs EAH stay_home | carbon_kg | 10 | 31.6001 | 18.6859 | 0.0041 | 0.0098 | 9 | 0.0738 | False |
| CEEM_ML data_0.1 vs EAH stay_home | energy_kwh | 10 | -112.8667 | 40.3848 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML data_2 vs EAH data_2 | carbon_kg | 10 | 49.6431 | 9.2628 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML data_2 vs EAH data_2 | energy_kwh | 10 | 24.4512 | 8.9541 | 0.0002 | 0.002 | 10 | 0.004 | True |
| CEEM_ML data_2 vs EAH data_2 | sla_violation_pct | 10 | -7.68 | 5.0282 | 0.0072 | 0.002 | 10 | 0.1224 | False |
| CEEM_ML data_2 vs GREEDY_DVFS data_2 | carbon_kg | 10 | -0.2582 | 0.6074 | 0.3613 | 0.9648 | 5 | 1.0 | False |
| CEEM_ML data_2 vs EAH stay_home | carbon_kg | 10 | -1137.7948 | 396.8238 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML data_2 vs EAH stay_home | energy_kwh | 10 | -2364.4529 | 758.3205 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML kwh_0 vs EAH kwh_0 | carbon_kg | 10 | 92.9672 | 2.9482 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML kwh_0 vs EAH kwh_0 | energy_kwh | 10 | 18.8848 | 4.295 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML kwh_0 vs EAH kwh_0 | sla_violation_pct | 10 | -0.14 | 1.1427 | 0.7879 | 0.9453 | 5 | 1.0 | False |
| CEEM_ML kwh_0 vs GREEDY_DVFS kwh_0 | carbon_kg | 10 | 2.5607 | 2.9907 | 0.0847 | 0.0918 | 7 | 1.0 | False |
| CEEM_ML kwh_0 vs EAH stay_home | carbon_kg | 10 | 95.7887 | 1.0213 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML kwh_0 vs EAH stay_home | energy_kwh | 10 | 17.3071 | 2.3275 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML kwh_0.06 vs EAH kwh_0.06 | carbon_kg | 10 | 67.168 | 8.1402 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML kwh_0.06 vs EAH kwh_0.06 | energy_kwh | 10 | 51.9947 | 7.7687 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML kwh_0.06 vs EAH kwh_0.06 | sla_violation_pct | 10 | -0.14 | 1.1427 | 0.7879 | 0.9453 | 5 | 1.0 | False |
| CEEM_ML kwh_0.06 vs GREEDY_DVFS kwh_0.06 | carbon_kg | 10 | -0.6106 | 1.4222 | 0.3568 | 0.9883 | 7 | 1.0 | False |
| CEEM_ML kwh_0.06 vs EAH stay_home | carbon_kg | 10 | -1145.7639 | 392.4147 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML kwh_0.06 vs EAH stay_home | energy_kwh | 10 | -2398.8621 | 744.6003 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML resident_0.5 vs EAH resident_0.5 | carbon_kg | 10 | 48.4226 | 10.2222 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML resident_0.5 vs EAH resident_0.5 | energy_kwh | 10 | 14.9504 | 12.9986 | 0.0287 | 0.0332 | 8 | 0.4305 | False |
| CEEM_ML resident_0.5 vs EAH resident_0.5 | sla_violation_pct | 10 | -0.26 | 0.678 | 0.4082 | 0.5469 | 5 | 1.0 | False |
| CEEM_ML resident_0.5 vs GREEDY_DVFS resident_0.5 | carbon_kg | 10 | -14.6932 | 9.8434 | 0.0082 | 0.0059 | 9 | 0.1312 | False |
| CEEM_ML resident_0.5 vs EAH stay_home | carbon_kg | 10 | -423.9154 | 146.8191 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML resident_0.5 vs EAH stay_home | energy_kwh | 10 | -1020.7111 | 355.0523 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML resident_1 vs EAH resident_1 | carbon_kg | 10 | 57.6162 | 8.5308 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML resident_1 vs EAH resident_1 | energy_kwh | 10 | 43.9942 | 9.0603 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML resident_1 vs EAH resident_1 | sla_violation_pct | 10 | 0.04 | 0.7743 | 0.9095 | 0.9688 | 6 | 1.0 | False |
| CEEM_ML resident_1 vs GREEDY_DVFS resident_1 | carbon_kg | 10 | -0.6923 | 2.475 | 0.5426 | 0.9922 | 7 | 1.0 | False |
| CEEM_ML resident_1 vs EAH stay_home | carbon_kg | 10 | -365.7099 | 126.0893 | 0.0001 | 0.002 | 10 | 0.0029 | True |
| CEEM_ML resident_1 vs EAH stay_home | energy_kwh | 10 | -586.7273 | 185.7471 | 0.0001 | 0.002 | 10 | 0.0029 | True |

