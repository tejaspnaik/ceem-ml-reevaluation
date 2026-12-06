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


## 5. Four measured European zones (SE, FR, DE, PL; 25 hosts each; RLS retrained)

Cleanest zone in the 80 test-run hours: {'SE': 67, 'FR': 13}.

| forecast | hours | wrong cleanest zone | mean regret g/kWh | mean cleanest g/kWh |
|---|---|---|---|---|
| GBR (issued h-1) | 80 | 7 | 0.04 | 19.2 |
| persistence (C(h-1)) | 80 | 7 | 0.16 | 19.2 |
| perfect | 80 | 0 | 0.0 | 19.2 |

### Run means

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CEEM_ML LSTM/GBR | 0.6243 | 0.0139 | 0.5453 | 0.1431 | 0.4484 |
| CEEM_ML perfect | 0.63 | 0.0141 | 0.0887 | 0.1431 | 0.4529 |
| CEEM_ML persistence | 0.6406 | 0.0143 | 0.3707 | 0.1393 | 0.4541 |
| DVFS_ONLY | 22.0794 | 6.8834 | 1.414 | 0.1017 | 0.4267 |
| EAH | 0.7468 | 0.2538 | 0.0353 | 0.1394 | 1.0 |
| GREEDY_DVFS | 0.671 | 0.0135 | 0.1327 | 0.1431 | 0.4633 |
| GREEDY_MIN_CI | 0.7894 | 0.016 | 0.0333 | 0.1435 | 1.0 |
| LR_MMT | 0.746 | 0.2536 | 0.112 | 0.1399 | 1.0 |
| NPA | 22.1983 | 6.9268 | 1.1547 | 0.1015 | 1.0 |
| RLS | 0.7759 | 0.2096 | 0.0393 | 0.1466 | 1.0 |
| SVC | 1.3028 | 0.4449 | 1.1547 | 0.1015 | 1.0 |

### CEEM-ML vs baselines (family of 32)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML LSTM/GBR vs DVFS_ONLY | energy_kwh | 10 | 96.9841 | 0.906 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs DVFS_ONLY | carbon_kg | 10 | 99.7739 | 0.0763 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs DVFS_ONLY | avg_util_active | 10 | 46.7912 | 21.143 | 0.0007 | 0.002 | 10 | 0.0123 | False |
| CEEM_ML LSTM/GBR vs DVFS_ONLY | sla_violation_pct | 10 | 0.8687 | 2.1277 | 0.3798 | 0.8125 | 3 | 1.0 | False |
| CEEM_ML LSTM/GBR vs EAH | energy_kwh | 10 | 16.0943 | 2.013 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs EAH | carbon_kg | 10 | 91.2999 | 6.9786 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs EAH | avg_util_active | 10 | 2.22 | 1.695 | 0.0159 | 0.0195 | 8 | 0.2224 | False |
| CEEM_ML LSTM/GBR vs EAH | sla_violation_pct | 10 | -0.51 | 0.7878 | 0.1771 | 0.0312 | 6 | 1.0 | False |
| CEEM_ML LSTM/GBR vs GREEDY_DVFS | energy_kwh | 10 | 4.5192 | 1.9243 | 0.0005 | 0.002 | 10 | 0.0087 | True |
| CEEM_ML LSTM/GBR vs GREEDY_DVFS | carbon_kg | 10 | -2.1433 | 3.7809 | 0.2318 | 0.2285 | 6 | 1.0 | False |
| CEEM_ML LSTM/GBR vs GREEDY_DVFS | avg_util_active | 10 | -0.1118 | 1.4699 | 0.8672 | 0.8633 | 5 | 1.0 | False |
| CEEM_ML LSTM/GBR vs GREEDY_DVFS | sla_violation_pct | 10 | -0.4127 | 0.7643 | 0.253 | 0.1875 | 4 | 1.0 | False |
| CEEM_ML LSTM/GBR vs GREEDY_MIN_CI | energy_kwh | 10 | 18.2861 | 2.5894 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs GREEDY_MIN_CI | carbon_kg | 10 | 12.6694 | 3.5796 | 0.0 | 0.002 | 10 | 0.0004 | True |
| CEEM_ML LSTM/GBR vs GREEDY_MIN_CI | avg_util_active | 10 | -0.2888 | 1.3238 | 0.6334 | 0.6387 | 5 | 1.0 | False |
| CEEM_ML LSTM/GBR vs GREEDY_MIN_CI | sla_violation_pct | 10 | -0.512 | 0.7923 | 0.1778 | 0.0312 | 6 | 1.0 | False |
| CEEM_ML LSTM/GBR vs LR_MMT | energy_kwh | 10 | 16.0223 | 2.0725 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs LR_MMT | carbon_kg | 10 | 91.2916 | 6.9765 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs LR_MMT | avg_util_active | 10 | 2.028 | 1.6306 | 0.0203 | 0.0195 | 8 | 0.2634 | False |
| CEEM_ML LSTM/GBR vs LR_MMT | sla_violation_pct | 10 | -0.4333 | 0.618 | 0.1472 | 0.0312 | 6 | 1.0 | False |
| CEEM_ML LSTM/GBR vs NPA | energy_kwh | 10 | 97.0064 | 0.8993 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs NPA | carbon_kg | 10 | 99.7759 | 0.0757 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs NPA | avg_util_active | 10 | 47.8881 | 21.5982 | 0.0007 | 0.002 | 10 | 0.0123 | False |
| CEEM_ML LSTM/GBR vs NPA | sla_violation_pct | 10 | 0.6093 | 1.7628 | 0.4543 | 1.0 | 5 | 1.0 | False |
| CEEM_ML LSTM/GBR vs RLS | energy_kwh | 10 | 18.6907 | 1.9921 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs RLS | carbon_kg | 10 | 89.5713 | 7.1265 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs RLS | avg_util_active | 10 | -2.4845 | 2.1682 | 0.0291 | 0.0312 | 8 | 0.3493 | False |
| CEEM_ML LSTM/GBR vs RLS | sla_violation_pct | 10 | -0.506 | 0.7789 | 0.1758 | 0.0312 | 6 | 1.0 | False |
| CEEM_ML LSTM/GBR vs SVC | energy_kwh | 10 | 47.7943 | 7.206 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs SVC | carbon_kg | 10 | 95.0364 | 3.0338 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML LSTM/GBR vs SVC | avg_util_active | 10 | 47.8881 | 21.5982 | 0.0007 | 0.002 | 10 | 0.0123 | False |
| CEEM_ML LSTM/GBR vs SVC | sla_violation_pct | 10 | 0.6093 | 1.7628 | 0.4543 | 1.0 | 5 | 1.0 | False |

### Forecast ablation (family of 6)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML LSTM/GBR vs CEEM_ML persistence | energy_kwh | 10 | 1.7404 | 1.3341 | 0.0162 | 0.0039 | 9 | 0.081 | False |
| CEEM_ML LSTM/GBR vs CEEM_ML persistence | carbon_kg | 10 | 1.7988 | 0.9604 | 0.0022 | 0.002 | 10 | 0.0131 | False |
| CEEM_ML LSTM/GBR vs CEEM_ML persistence | sla_violation_pct | 10 | -0.1747 | 0.3019 | 0.2231 | 0.2188 | 4 | 0.6438 | False |
| CEEM_ML perfect vs CEEM_ML LSTM/GBR | energy_kwh | 10 | -0.7224 | 0.7957 | 0.0702 | 0.0645 | 8 | 0.2808 | False |
| CEEM_ML perfect vs CEEM_ML LSTM/GBR | carbon_kg | 10 | -0.9102 | 1.5421 | 0.2146 | 0.2324 | 6 | 0.6438 | False |
| CEEM_ML perfect vs CEEM_ML LSTM/GBR | sla_violation_pct | 10 | 0.4567 | 0.8605 | 0.2606 | 0.125 | 4 | 0.6438 | False |


## 6. Google 2011 trace (European/Indian zones, 2026 carbon data, 50 runs per scheduler)

### Run means

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CEEM_ML | 3.7871 | 0.2058 | 8.7293 | 0.3976 | 0.7687 |
| EAH | 3.8304 | 1.2312 | 4.268 | 0.442 | 1.0 |
| GREEDY_DVFS | 3.7915 | 0.1966 | 9.2973 | 0.4365 | 0.7787 |
| GREEDY_MIN_CI | 4.1701 | 0.2104 | 4.5173 | 0.4473 | 1.0 |
| RLS | 4.0865 | 1.0529 | 4.282 | 0.4434 | 1.0 |
| SVC | 4.9394 | 1.6341 | 7.4113 | 0.3801 | 1.0 |

### CEEM-ML vs baselines (family of 20)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML vs EAH | energy_kwh | 10 | 3.6499 | 3.6247 | 0.0487 | 0.0488 | 8 | 0.2924 | False |
| CEEM_ML vs EAH | carbon_kg | 10 | 84.3803 | 3.6684 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML vs EAH | avg_util_active | 10 | -9.6622 | 3.7651 | 0.0003 | 0.002 | 10 | 0.0036 | True |
| CEEM_ML vs EAH | sla_violation_pct | 10 | -4.4613 | 2.2445 | 0.0015 | 0.002 | 10 | 0.0172 | False |
| CEEM_ML vs SVC | energy_kwh | 10 | 24.4189 | 4.0726 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML vs SVC | carbon_kg | 10 | 88.4184 | 2.69 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML vs SVC | avg_util_active | 10 | 7.0724 | 9.7665 | 0.1358 | 0.1406 | 7 | 0.6791 | False |
| CEEM_ML vs SVC | sla_violation_pct | 10 | -1.318 | 4.6319 | 0.5358 | 0.5488 | 7 | 1.0 | False |
| CEEM_ML vs RLS | energy_kwh | 10 | 10.1812 | 2.9764 | 0.0 | 0.002 | 10 | 0.0005 | True |
| CEEM_ML vs RLS | carbon_kg | 10 | 81.2047 | 3.521 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML vs RLS | avg_util_active | 10 | -10.5904 | 5.2261 | 0.0013 | 0.0039 | 9 | 0.0172 | False |
| CEEM_ML vs RLS | sla_violation_pct | 10 | -4.4473 | 2.3755 | 0.0022 | 0.002 | 10 | 0.0215 | False |
| CEEM_ML vs GREEDY_MIN_CI | energy_kwh | 10 | 9.0804 | 4.4965 | 0.0014 | 0.0039 | 9 | 0.0172 | False |
| CEEM_ML vs GREEDY_MIN_CI | carbon_kg | 10 | 0.7027 | 7.2461 | 0.8312 | 0.8203 | 5 | 1.0 | False |
| CEEM_ML vs GREEDY_MIN_CI | avg_util_active | 10 | -10.5669 | 4.0225 | 0.0002 | 0.002 | 10 | 0.0033 | True |
| CEEM_ML vs GREEDY_MIN_CI | sla_violation_pct | 10 | -4.212 | 2.4165 | 0.0034 | 0.002 | 10 | 0.0271 | False |
| CEEM_ML vs GREEDY_DVFS | energy_kwh | 10 | 0.8983 | 2.1284 | 0.3646 | 0.3574 | 7 | 1.0 | False |
| CEEM_ML vs GREEDY_DVFS | carbon_kg | 10 | -7.197 | 5.3643 | 0.0141 | 0.0059 | 9 | 0.0989 | False |
| CEEM_ML vs GREEDY_DVFS | avg_util_active | 10 | -8.4018 | 4.4758 | 0.0022 | 0.002 | 10 | 0.0215 | False |
| CEEM_ML vs GREEDY_DVFS | sla_violation_pct | 10 | 0.568 | 1.9352 | 0.5234 | 0.5039 | 6 | 1.0 | False |

### Greedy + DVFS vs baselines (family of 16)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| GREEDY_DVFS vs EAH | energy_kwh | 10 | 2.7625 | 3.1447 | 0.0782 | 0.0742 | 6 | 0.3126 | False |
| GREEDY_DVFS vs EAH | carbon_kg | 10 | 85.0385 | 3.8904 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_DVFS vs EAH | avg_util_active | 10 | -1.2468 | 1.5435 | 0.1009 | 0.0977 | 7 | 0.3126 | False |
| GREEDY_DVFS vs EAH | sla_violation_pct | 10 | -5.0293 | 2.5849 | 0.0017 | 0.002 | 10 | 0.0172 | False |
| GREEDY_DVFS vs SVC | energy_kwh | 10 | 23.6215 | 4.6308 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_DVFS vs SVC | carbon_kg | 10 | 88.89 | 2.856 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_DVFS vs SVC | avg_util_active | 10 | 17.8708 | 13.3703 | 0.0144 | 0.0137 | 8 | 0.072 | False |
| GREEDY_DVFS vs SVC | sla_violation_pct | 10 | -1.886 | 5.2228 | 0.4351 | 0.4355 | 8 | 0.4351 | False |
| GREEDY_DVFS vs RLS | energy_kwh | 10 | 9.3915 | 2.4296 | 0.0 | 0.002 | 10 | 0.0001 | True |
| GREEDY_DVFS vs RLS | carbon_kg | 10 | 82.067 | 3.7767 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_DVFS vs RLS | avg_util_active | 10 | -2.123 | 3.1576 | 0.1626 | 0.1562 | 6 | 0.3252 | False |
| GREEDY_DVFS vs RLS | sla_violation_pct | 10 | -5.0153 | 2.6283 | 0.0019 | 0.002 | 10 | 0.0172 | False |
| GREEDY_DVFS vs GREEDY_MIN_CI | energy_kwh | 10 | 8.2731 | 3.6 | 0.0006 | 0.002 | 10 | 0.0062 | True |
| GREEDY_DVFS vs GREEDY_MIN_CI | carbon_kg | 10 | 7.4074 | 3.9335 | 0.0021 | 0.0039 | 9 | 0.0172 | False |
| GREEDY_DVFS vs GREEDY_MIN_CI | avg_util_active | 10 | -2.3195 | 1.2036 | 0.0018 | 0.002 | 10 | 0.0172 | False |
| GREEDY_DVFS vs GREEDY_MIN_CI | sla_violation_pct | 10 | -4.78 | 2.6505 | 0.0028 | 0.002 | 10 | 0.0172 | False |


## 7. CAPS: carbon-aware packing with slack reclaiming, no ML (A-87)

Its two weights were chosen on 10 training windows. Same VM sizes as before. Family = 3 baselines x 3 metrics per setup.

### 2019 main

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CAPS | 0.66 | 0.0243 | 0.0353 | 0.1483 | 0.4583 |
| CEEM_ML | 0.6608 | 0.0261 | 0.5147 | 0.1447 | 0.45 |
| EAH | 0.7474 | 0.2247 | 0.0353 | 0.1392 | 1.0 |
| GREEDY_DVFS | 0.6783 | 0.0289 | 0.118 | 0.144 | 0.4643 |
| GREEDY_MIN_CI | 0.7962 | 0.0337 | 0.0373 | 0.1443 | 1.0 |

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 1.7166 | 1.7217 | 0.0505 | 0.0293 | 8 | 0.3033 | False |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | 5.3946 | 4.8309 | 0.0324 | 0.0312 | 7 | 0.2271 | False |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 0.0827 | 0.1162 | 0.142 | 0.125 | 4 | 0.5682 | False |
| CAPS vs CEEM_ML | energy_kwh | 10 | 0.0617 | 1.6584 | 0.9348 | 0.9316 | 6 | 1.0 | False |
| CAPS vs CEEM_ML | carbon_kg | 10 | 2.6899 | 3.2522 | 0.0941 | 0.1191 | 5 | 0.4707 | False |
| CAPS vs CEEM_ML | sla_violation_pct | 10 | 0.4793 | 0.7366 | 0.1751 | 0.0312 | 6 | 0.5682 | False |
| CAPS vs EAH | energy_kwh | 10 | 13.0446 | 2.1042 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | carbon_kg | 10 | 89.2163 | 5.1299 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | 0.0 | 0.0 | 1.0 | 1.0 | 0 | 1.0 | False |

### 2019 swing

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CAPS | 0.636 | 0.0738 | 0.038 | 0.1486 | 0.4581 |
| CEEM_ML LSTM/GBR | 0.6423 | 0.0747 | 0.5733 | 0.1442 | 0.448 |
| EAH | 0.7474 | 0.2579 | 0.0353 | 0.1392 | 1.0 |
| GREEDY_DVFS | 0.6783 | 0.0789 | 0.118 | 0.144 | 0.4643 |
| GREEDY_MIN_CI | 0.7962 | 0.0926 | 0.0373 | 0.1443 | 1.0 |

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 3.9934 | 2.5077 | 0.0057 | 0.0059 | 9 | 0.0401 | False |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | 4.3474 | 2.955 | 0.0088 | 0.0059 | 9 | 0.053 | False |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 0.08 | 0.1161 | 0.1533 | 0.125 | 4 | 0.7667 | False |
| CAPS vs CEEM_ML LSTM/GBR | energy_kwh | 10 | 0.3756 | 1.4694 | 0.5773 | 0.6348 | 6 | 1.0 | False |
| CAPS vs CEEM_ML LSTM/GBR | carbon_kg | 10 | 0.4569 | 1.5436 | 0.5199 | 0.5352 | 5 | 1.0 | False |
| CAPS vs CEEM_ML LSTM/GBR | sla_violation_pct | 10 | 0.5353 | 0.8331 | 0.18 | 0.0312 | 6 | 0.7667 | False |
| CAPS vs EAH | energy_kwh | 10 | 15.134 | 2.4537 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | carbon_kg | 10 | 65.2022 | 11.2893 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | -0.0027 | 0.006 | 0.3434 | 1.0 | 1 | 1.0 | False |

### 2019 europe

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CAPS | 0.62 | 0.0136 | 0.0367 | 0.1476 | 0.4576 |
| CEEM_ML LSTM/GBR | 0.6243 | 0.0139 | 0.5453 | 0.1431 | 0.4484 |
| EAH | 0.7468 | 0.2538 | 0.0353 | 0.1394 | 1.0 |
| GREEDY_DVFS | 0.671 | 0.0135 | 0.1327 | 0.1431 | 0.4633 |
| GREEDY_MIN_CI | 0.7894 | 0.016 | 0.0333 | 0.1435 | 1.0 |

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 4.3645 | 2.7201 | 0.0055 | 0.0098 | 9 | 0.0384 | False |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | -1.2233 | 4.175 | 0.524 | 0.5254 | 7 | 1.0 | False |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 0.096 | 0.1173 | 0.0971 | 0.0625 | 5 | 0.5825 | False |
| CAPS vs CEEM_ML LSTM/GBR | energy_kwh | 10 | -0.1296 | 1.5267 | 0.852 | 0.8594 | 6 | 1.0 | False |
| CAPS vs CEEM_ML LSTM/GBR | carbon_kg | 10 | 0.794 | 1.9132 | 0.3723 | 0.3555 | 6 | 1.0 | False |
| CAPS vs CEEM_ML LSTM/GBR | sla_violation_pct | 10 | 0.5087 | 0.7849 | 0.1767 | 0.0312 | 6 | 0.8833 | False |
| CAPS vs EAH | energy_kwh | 10 | 16.0273 | 2.0396 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | carbon_kg | 10 | 91.2699 | 7.2211 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | -0.0013 | 0.003 | 0.3434 | 1.0 | 1 | 1.0 | False |

### 2011

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CAPS | 3.5371 | 0.1632 | 4.738 | 0.4888 | 0.7753 |
| CEEM_ML | 3.7871 | 0.2058 | 8.7293 | 0.3976 | 0.7687 |
| EAH | 3.8304 | 1.2312 | 4.268 | 0.442 | 1.0 |
| GREEDY_DVFS | 3.7915 | 0.1966 | 9.2973 | 0.4365 | 0.7787 |
| GREEDY_MIN_CI | 4.1701 | 0.2104 | 4.5173 | 0.4473 | 1.0 |

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 6.0574 | 1.4265 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | 7.7247 | 3.8529 | 0.0014 | 0.0039 | 9 | 0.0071 | True |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 4.5593 | 2.355 | 0.0018 | 0.002 | 10 | 0.0071 | True |
| CAPS vs CEEM_ML | energy_kwh | 10 | 4.9923 | 3.2037 | 0.0065 | 0.0059 | 9 | 0.013 | False |
| CAPS vs CEEM_ML | carbon_kg | 10 | 12.9226 | 5.3062 | 0.0004 | 0.002 | 10 | 0.0023 | True |
| CAPS vs CEEM_ML | sla_violation_pct | 10 | 3.9913 | 2.3858 | 0.0043 | 0.002 | 10 | 0.013 | False |
| CAPS vs EAH | energy_kwh | 10 | 8.7494 | 3.4934 | 0.0003 | 0.002 | 10 | 0.0022 | True |
| CAPS vs EAH | carbon_kg | 10 | 86.4957 | 3.8498 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | -0.47 | 0.574 | 0.097 | 0.0703 | 7 | 0.097 | False |

### 2019 main, CAPS vs every scheduler (family of 27)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs CEEM_ML | energy_kwh | 10 | 0.0617 | 1.6584 | 0.9348 | 0.9316 | 6 | 1.0 | False |
| CAPS vs CEEM_ML | carbon_kg | 10 | 2.6899 | 3.2522 | 0.0941 | 0.1191 | 5 | 1.0 | False |
| CAPS vs CEEM_ML | sla_violation_pct | 10 | 0.4793 | 0.7366 | 0.1751 | 0.0312 | 6 | 1.0 | False |
| CAPS vs DVFS_ONLY | energy_kwh | 10 | 96.8389 | 0.9093 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs DVFS_ONLY | carbon_kg | 10 | 99.6899 | 0.144 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs DVFS_ONLY | sla_violation_pct | 10 | 1.368 | 2.8958 | 0.313 | 0.0625 | 5 | 1.0 | False |
| CAPS vs EAH | energy_kwh | 10 | 13.0446 | 2.1042 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | carbon_kg | 10 | 89.2163 | 5.1299 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | 0.0 | 0.0 | 1.0 | 1.0 | 0 | 1.0 | False |
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 1.7166 | 1.7217 | 0.0505 | 0.0293 | 8 | 0.6066 | False |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | 5.3946 | 4.8309 | 0.0324 | 0.0312 | 7 | 0.4217 | False |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 0.0827 | 0.1162 | 0.142 | 0.125 | 4 | 1.0 | False |
| CAPS vs GREEDY_MIN_CI | energy_kwh | 10 | 15.8205 | 2.1297 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs GREEDY_MIN_CI | carbon_kg | 10 | 18.8351 | 4.0202 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs GREEDY_MIN_CI | sla_violation_pct | 10 | 0.002 | 0.0045 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs LR_MMT | energy_kwh | 10 | 12.9712 | 2.1213 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs LR_MMT | carbon_kg | 10 | 89.2183 | 5.1312 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs LR_MMT | sla_violation_pct | 10 | 0.0767 | 0.1734 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs NPA | energy_kwh | 10 | 96.8626 | 0.9024 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs NPA | carbon_kg | 10 | 99.693 | 0.1418 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs NPA | sla_violation_pct | 10 | 1.1133 | 2.5185 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs RLS | energy_kwh | 10 | 15.9553 | 2.9373 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs RLS | carbon_kg | 10 | 87.8494 | 5.5345 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs RLS | sla_violation_pct | 10 | 0.002 | 0.0045 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs SVC | energy_kwh | 10 | 45.5747 | 6.0953 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs SVC | carbon_kg | 10 | 93.2404 | 4.2423 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs SVC | sla_violation_pct | 10 | 1.1133 | 2.5185 | 0.3434 | 1.0 | 1 | 1.0 | False |

### Inter-zone costs (main, N = 500; settings as in section 4; family of 46)

`GREEDY_DVFS <setting>` always moves, `GREEDY_DVFS stay_home` never does.

| label | energy_kwh | carbon_kg | net_gb | remote_starts | sla_violation_pct |
|---|---|---|---|---|---|
| CAPS data_0.1 | 0.9504 | 0.2224 | 18.54 | 174.9 | 0.08 |
| CAPS data_2 | 0.6815 | 0.2912 | 2.4 | 1.2 | 0.1 |
| CAPS default | 0.658 | 0.2858 | 0.85 | 1.2 | 0.04 |
| CAPS kwh_0 | 0.6429 | 0.0158 | 258.25 | 500.0 | 0.1 |
| CAPS kwh_0.06 | 0.6815 | 0.2912 | 0.6 | 1.2 | 0.04 |
| CAPS off | 0.6421 | 0.0157 | 0.0 | 0.0 | 0.04 |
| CAPS resident_0.5 | 0.6616 | 0.2868 | 0.85 | 1.2 | 0.04 |
| CAPS resident_1 | 0.6545 | 0.2866 | 0.6 | 1.2 | 0.04 |
| CEEM_ML data_0.1 | 1.5147 | 0.1965 | 58.4 | 500.0 | 0.78 |
| CEEM_ML data_2 | 15.8847 | 3.4066 | 1015.6 | 500.0 | 36.2 |
| CEEM_ML default | 4.5388 | 0.8723 | 260.0 | 500.0 | 0.88 |
| CEEM_ML kwh_0 | 0.6388 | 0.0157 | 260.0 | 500.0 | 0.88 |
| CEEM_ML kwh_0.06 | 16.2388 | 3.4423 | 260.0 | 500.0 | 0.88 |
| CEEM_ML off | 0.6375 | 0.0156 | 0.0 | 0.0 | 0.68 |
| CEEM_ML resident_0.5 | 7.4168 | 1.488 | 452.65 | 500.0 | 1.04 |
| CEEM_ML resident_1 | 4.5387 | 1.3286 | 260.0 | 500.0 | 0.72 |
| EAH data_0.1 | 6.0253 | 1.8765 | 350.74 | 397.7 | 0.54 |
| EAH data_2 | 21.6266 | 7.1196 | 1383.8 | 398.6 | 28.52 |
| EAH default | 9.3828 | 3.0199 | 574.1 | 398.7 | 0.74 |
| EAH kwh_0 | 0.7713 | 0.2253 | 574.1 | 398.7 | 0.74 |
| EAH kwh_0.06 | 35.2173 | 11.4038 | 574.1 | 398.7 | 0.74 |
| EAH off | 0.7379 | 0.2266 | 0.0 | 0.0 | 0.06 |
| EAH resident_0.5 | 8.8819 | 3.0621 | 540.9 | 388.7 | 0.78 |
| EAH resident_1 | 8.426 | 3.3161 | 510.45 | 372.1 | 0.76 |
| EAH stay_home | 0.7719 | 0.3405 | 0.0 | 0.0 | 0.16 |
| GREEDY_DVFS data_0.1 | 1.487 | 0.192 | 55.04 | 500.0 | 0.2 |
| GREEDY_DVFS data_2 | 15.8006 | 3.3975 | 1009.2 | 500.0 | 35.64 |
| GREEDY_DVFS default | 4.5008 | 0.867 | 256.0 | 500.0 | 0.32 |
| GREEDY_DVFS kwh_0 | 0.6608 | 0.0162 | 256.0 | 500.0 | 0.32 |
| GREEDY_DVFS kwh_0.06 | 16.0208 | 3.4192 | 256.0 | 500.0 | 0.32 |
| GREEDY_DVFS off | 0.6596 | 0.0162 | 0.0 | 0.0 | 0.18 |
| GREEDY_DVFS resident_0.5 | 6.4721 | 1.31 | 388.4 | 500.0 | 0.82 |
| GREEDY_DVFS resident_1 | 4.5008 | 1.3174 | 256.0 | 500.0 | 0.32 |
| GREEDY_DVFS stay_home | 0.6604 | 0.2918 | 0.0 | 0.0 | 0.3 |

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS off vs GREEDY_DVFS off | energy_kwh | 10 | 1.4016 | 3.4667 | 0.3842 | 0.3867 | 6 | 1.0 | False |
| CAPS off vs GREEDY_DVFS off | carbon_kg | 10 | 1.3806 | 3.4321 | 0.3866 | 0.3848 | 6 | 1.0 | False |
| CAPS default vs GREEDY_DVFS default | energy_kwh | 10 | 85.7775 | 3.8023 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS default vs GREEDY_DVFS default | carbon_kg | 10 | 68.1321 | 9.4992 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS data_0.1 vs GREEDY_DVFS data_0.1 | energy_kwh | 10 | 39.0796 | 17.4572 | 0.0007 | 0.002 | 10 | 0.0169 | False |
| CAPS data_0.1 vs GREEDY_DVFS data_0.1 | carbon_kg | 10 | -13.6296 | 24.9883 | 0.2485 | 0.3066 | 5 | 1.0 | False |
| CAPS data_2 vs GREEDY_DVFS data_2 | energy_kwh | 10 | 95.7437 | 1.3846 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS data_2 vs GREEDY_DVFS data_2 | carbon_kg | 10 | 91.6884 | 2.6058 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS kwh_0 vs GREEDY_DVFS kwh_0 | energy_kwh | 10 | 1.4521 | 3.4815 | 0.3701 | 0.3672 | 6 | 1.0 | False |
| CAPS kwh_0 vs GREEDY_DVFS kwh_0 | carbon_kg | 10 | 1.158 | 3.4382 | 0.4656 | 0.4668 | 5 | 1.0 | False |
| CAPS kwh_0.06 vs GREEDY_DVFS kwh_0.06 | energy_kwh | 10 | 95.8229 | 1.3045 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS kwh_0.06 vs GREEDY_DVFS kwh_0.06 | carbon_kg | 10 | 91.7583 | 2.551 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_0.5 vs GREEDY_DVFS resident_0.5 | energy_kwh | 10 | 89.707 | 3.1695 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_0.5 vs GREEDY_DVFS resident_0.5 | carbon_kg | 10 | 78.6289 | 6.1787 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_1 vs GREEDY_DVFS resident_1 | energy_kwh | 10 | 85.8411 | 3.772 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_1 vs GREEDY_DVFS resident_1 | carbon_kg | 10 | 79.2452 | 5.4565 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS off vs CEEM_ML off | energy_kwh | 10 | -1.4968 | 3.0756 | 0.2995 | 0.293 | 6 | 1.0 | False |
| CAPS off vs CEEM_ML off | carbon_kg | 10 | -1.5218 | 2.9613 | 0.2749 | 0.2715 | 6 | 1.0 | False |
| CAPS default vs CEEM_ML default | energy_kwh | 10 | 85.8627 | 3.8055 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS default vs CEEM_ML default | carbon_kg | 10 | 68.3379 | 9.4286 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS data_0.1 vs CEEM_ML data_0.1 | energy_kwh | 10 | 38.8623 | 18.6098 | 0.0011 | 0.0039 | 9 | 0.026 | False |
| CAPS data_0.1 vs CEEM_ML data_0.1 | carbon_kg | 10 | -12.7896 | 26.5576 | 0.3043 | 0.3301 | 5 | 1.0 | False |
| CAPS data_2 vs CEEM_ML data_2 | energy_kwh | 10 | 95.7763 | 1.3484 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS data_2 vs CEEM_ML data_2 | carbon_kg | 10 | 91.719 | 2.5809 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS kwh_0 vs CEEM_ML kwh_0 | energy_kwh | 10 | -1.4424 | 3.1335 | 0.3249 | 0.3164 | 6 | 1.0 | False |
| CAPS kwh_0 vs CEEM_ML kwh_0 | carbon_kg | 10 | -1.4933 | 2.9878 | 0.2874 | 0.2812 | 6 | 1.0 | False |
| CAPS kwh_0.06 vs CEEM_ML kwh_0.06 | energy_kwh | 10 | 95.8835 | 1.258 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS kwh_0.06 vs CEEM_ML kwh_0.06 | carbon_kg | 10 | 91.8242 | 2.508 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_0.5 vs CEEM_ML resident_0.5 | energy_kwh | 10 | 91.0515 | 2.4737 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_0.5 vs CEEM_ML resident_0.5 | carbon_kg | 10 | 81.4686 | 5.0311 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_1 vs CEEM_ML resident_1 | energy_kwh | 10 | 85.9192 | 3.7954 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS resident_1 vs CEEM_ML resident_1 | carbon_kg | 10 | 79.3842 | 5.4637 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS default vs GREEDY_DVFS stay_home | energy_kwh | 10 | -0.3854 | 5.017 | 0.8659 | 0.8672 | 5 | 1.0 | False |
| CAPS default vs GREEDY_DVFS stay_home | carbon_kg | 10 | 0.8336 | 3.5564 | 0.6088 | 0.6113 | 5 | 1.0 | False |
| CAPS data_0.1 vs GREEDY_DVFS stay_home | energy_kwh | 10 | -39.7156 | 23.0071 | 0.0036 | 0.002 | 10 | 0.0826 | False |
| CAPS data_0.1 vs GREEDY_DVFS stay_home | carbon_kg | 10 | 16.4382 | 14.833 | 0.0335 | 0.0371 | 8 | 0.7365 | False |
| CAPS data_2 vs GREEDY_DVFS stay_home | energy_kwh | 10 | -3.1611 | 10.5074 | 0.5133 | 0.7578 | 5 | 1.0 | False |
| CAPS data_2 vs GREEDY_DVFS stay_home | carbon_kg | 10 | -0.6152 | 5.4213 | 0.8032 | 0.8281 | 5 | 1.0 | False |
| CAPS kwh_0 vs GREEDY_DVFS stay_home | energy_kwh | 10 | 1.3988 | 3.4659 | 0.3851 | 0.3867 | 6 | 1.0 | False |
| CAPS kwh_0 vs GREEDY_DVFS stay_home | carbon_kg | 10 | 94.9607 | 1.2401 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS kwh_0.06 vs GREEDY_DVFS stay_home | energy_kwh | 10 | -3.1611 | 10.5074 | 0.5133 | 0.7578 | 5 | 1.0 | False |
| CAPS kwh_0.06 vs GREEDY_DVFS stay_home | carbon_kg | 10 | -0.6152 | 5.4213 | 0.8032 | 0.8281 | 5 | 1.0 | False |
| CAPS resident_0.5 vs GREEDY_DVFS stay_home | energy_kwh | 10 | -0.8089 | 5.7512 | 0.7576 | 0.7871 | 5 | 1.0 | False |
| CAPS resident_0.5 vs GREEDY_DVFS stay_home | carbon_kg | 10 | 0.564 | 3.7599 | 0.7422 | 0.7324 | 5 | 1.0 | False |
| CAPS resident_1 vs GREEDY_DVFS stay_home | energy_kwh | 10 | 0.0274 | 4.385 | 0.989 | 0.9961 | 5 | 1.0 | False |
| CAPS resident_1 vs GREEDY_DVFS stay_home | carbon_kg | 10 | 0.6363 | 3.6965 | 0.706 | 0.6953 | 5 | 1.0 | False |


## 8. VMs that fit the job, for every scheduler (A-88)

VM memory = the job's request rounded up to a full GB (was: at least 2 GB). RLS retrained.

### 2019: run means

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CAPS after | 0.511 | 0.0123 | 0.0627 | 0.208 | 0.5102 |
| CAPS before | 0.66 | 0.0243 | 0.0353 | 0.1483 | 0.4583 |
| CEEM_ML after | 0.5205 | 0.0124 | 3.482 | 0.1902 | 0.4727 |
| CEEM_ML before | 0.6608 | 0.0261 | 0.5147 | 0.1447 | 0.45 |
| DVFS_ONLY after | 22.2091 | 6.9413 | 4.594 | 0.16 | 0.4732 |
| DVFS_ONLY before | 22.0419 | 6.8884 | 1.4033 | 0.1026 | 0.4269 |
| EAH after | 0.6038 | 0.1741 | 0.066 | 0.1952 | 1.0 |
| EAH before | 0.7474 | 0.2247 | 0.0353 | 0.1392 | 1.0 |
| GREEDY_DVFS after | 0.535 | 0.0128 | 2.3027 | 0.1952 | 0.5196 |
| GREEDY_DVFS before | 0.6783 | 0.0289 | 0.118 | 0.144 | 0.4643 |
| GREEDY_MIN_CI after | 0.6229 | 0.0149 | 0.0667 | 0.1976 | 1.0 |
| GREEDY_MIN_CI before | 0.7962 | 0.0337 | 0.0373 | 0.1443 | 1.0 |
| LR_MMT after | 0.6045 | 0.1752 | 0.2453 | 0.1944 | 1.0 |
| LR_MMT before | 0.7466 | 0.2248 | 0.112 | 0.1398 | 1.0 |
| NPA after | 22.3017 | 6.9713 | 1.8533 | 0.1612 | 1.0 |
| NPA before | 22.1616 | 6.9272 | 1.1487 | 0.103 | 1.0 |
| RLS after | 0.6513 | 0.1576 | 0.0593 | 0.1967 | 1.0 |
| RLS before | 0.7769 | 0.1965 | 0.0373 | 0.1471 | 1.0 |
| SVC after | 0.9416 | 0.3021 | 1.8533 | 0.1612 | 1.0 |
| SVC before | 1.305 | 0.4215 | 1.1487 | 0.103 | 1.0 |

### 2019: effect of the smaller VMs per scheduler (family of 30)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS after vs CAPS before | energy_kwh | 10 | 20.5436 | 3.6321 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS after vs CAPS before | carbon_kg | 10 | 27.1368 | 6.6586 | 0.0 | 0.002 | 10 | 0.0002 | True |
| CAPS after vs CAPS before | sla_violation_pct | 10 | -0.0273 | 0.0618 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CEEM_ML after vs CEEM_ML before | energy_kwh | 10 | 19.9987 | 4.8055 | 0.0 | 0.002 | 10 | 0.0001 | True |
| CEEM_ML after vs CEEM_ML before | carbon_kg | 10 | 28.1394 | 7.5111 | 0.0 | 0.002 | 10 | 0.0003 | True |
| CEEM_ML after vs CEEM_ML before | sla_violation_pct | 10 | -2.9673 | 3.4573 | 0.0841 | 0.002 | 10 | 1.0 | False |
| DVFS_ONLY after vs DVFS_ONLY before | energy_kwh | 10 | -1.0632 | 2.1448 | 0.2911 | 0.002 | 10 | 1.0 | False |
| DVFS_ONLY after vs DVFS_ONLY before | carbon_kg | 10 | -1.0455 | 2.103 | 0.2898 | 0.0078 | 8 | 1.0 | False |
| DVFS_ONLY after vs DVFS_ONLY before | sla_violation_pct | 10 | -3.1907 | 3.9815 | 0.1033 | 0.002 | 10 | 1.0 | False |
| EAH after vs EAH before | energy_kwh | 10 | 17.9574 | 2.7837 | 0.0 | 0.002 | 10 | 0.0 | True |
| EAH after vs EAH before | carbon_kg | 10 | 25.1539 | 12.7451 | 0.0016 | 0.002 | 10 | 0.0266 | False |
| EAH after vs EAH before | sla_violation_pct | 10 | -0.0307 | 0.0694 | 0.3434 | 1.0 | 1 | 1.0 | False |
| GREEDY_DVFS after vs GREEDY_DVFS before | energy_kwh | 10 | 19.3879 | 3.6876 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_DVFS after vs GREEDY_DVFS before | carbon_kg | 10 | 28.0637 | 7.6029 | 0.0 | 0.002 | 10 | 0.0003 | True |
| GREEDY_DVFS after vs GREEDY_DVFS before | sla_violation_pct | 10 | -2.1847 | 2.3906 | 0.0687 | 0.002 | 10 | 0.9612 | False |
| GREEDY_MIN_CI after vs GREEDY_MIN_CI before | energy_kwh | 10 | 19.3657 | 3.0294 | 0.0 | 0.002 | 10 | 0.0 | True |
| GREEDY_MIN_CI after vs GREEDY_MIN_CI before | carbon_kg | 10 | 27.9119 | 7.7326 | 0.0 | 0.002 | 10 | 0.0004 | True |
| GREEDY_MIN_CI after vs GREEDY_MIN_CI before | sla_violation_pct | 10 | -0.0293 | 0.0664 | 0.3434 | 1.0 | 1 | 1.0 | False |
| LR_MMT after vs LR_MMT before | energy_kwh | 10 | 17.7958 | 3.0609 | 0.0 | 0.002 | 10 | 0.0 | True |
| LR_MMT after vs LR_MMT before | carbon_kg | 10 | 24.8684 | 12.9288 | 0.0018 | 0.002 | 10 | 0.0296 | False |
| LR_MMT after vs LR_MMT before | sla_violation_pct | 10 | -0.1333 | 0.3016 | 0.3434 | 1.0 | 1 | 1.0 | False |
| NPA after vs NPA before | energy_kwh | 10 | -0.9412 | 2.1266 | 0.3429 | 0.3281 | 6 | 1.0 | False |
| NPA after vs NPA before | carbon_kg | 10 | -0.916 | 2.1063 | 0.351 | 0.6895 | 6 | 1.0 | False |
| NPA after vs NPA before | sla_violation_pct | 10 | -0.7047 | 1.5941 | 0.3434 | 1.0 | 1 | 1.0 | False |
| RLS after vs RLS before | energy_kwh | 10 | 15.5861 | 3.5042 | 0.0 | 0.002 | 10 | 0.0001 | True |
| RLS after vs RLS before | carbon_kg | 10 | 16.4408 | 15.3978 | 0.0389 | 0.0391 | 7 | 0.5836 | False |
| RLS after vs RLS before | sla_violation_pct | 10 | -0.022 | 0.0498 | 0.3434 | 1.0 | 1 | 1.0 | False |
| SVC after vs SVC before | energy_kwh | 10 | 26.7143 | 3.6946 | 0.0 | 0.002 | 10 | 0.0 | True |
| SVC after vs SVC before | carbon_kg | 10 | 29.0762 | 8.7784 | 0.0 | 0.002 | 10 | 0.0007 | True |
| SVC after vs SVC before | sla_violation_pct | 10 | -0.7047 | 1.5941 | 0.3434 | 1.0 | 1 | 1.0 | False |

### 2019: CAPS vs every scheduler, all with the smaller VMs (family of 27)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs CEEM_ML | energy_kwh | 10 | 0.6209 | 1.8512 | 0.4674 | 0.5957 | 6 | 1.0 | False |
| CAPS vs CEEM_ML | carbon_kg | 10 | 0.5619 | 1.7997 | 0.4979 | 0.6602 | 6 | 1.0 | False |
| CAPS vs CEEM_ML | sla_violation_pct | 10 | 3.4193 | 4.0995 | 0.0918 | 0.002 | 10 | 0.918 | False |
| CAPS vs DVFS_ONLY | energy_kwh | 10 | 97.592 | 0.737 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs DVFS_ONLY | carbon_kg | 10 | 99.8367 | 0.0463 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs DVFS_ONLY | sla_violation_pct | 10 | 4.5313 | 6.7598 | 0.1637 | 0.002 | 10 | 1.0 | False |
| CAPS vs EAH | energy_kwh | 10 | 15.9598 | 2.7396 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | carbon_kg | 10 | 86.8875 | 8.9311 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | 0.0033 | 0.0075 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 3.1499 | 1.5804 | 0.0015 | 0.002 | 10 | 0.0191 | False |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | 3.082 | 1.5656 | 0.0016 | 0.002 | 10 | 0.0191 | False |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 2.24 | 2.3785 | 0.062 | 0.002 | 10 | 0.6818 | False |
| CAPS vs GREEDY_MIN_CI | energy_kwh | 10 | 17.1187 | 2.5736 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs GREEDY_MIN_CI | carbon_kg | 10 | 16.9615 | 2.6092 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs GREEDY_MIN_CI | sla_violation_pct | 10 | 0.004 | 0.009 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs LR_MMT | energy_kwh | 10 | 16.0415 | 2.6676 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs LR_MMT | carbon_kg | 10 | 86.902 | 8.9395 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs LR_MMT | sla_violation_pct | 10 | 0.1827 | 0.4132 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs NPA | energy_kwh | 10 | 97.606 | 0.7338 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs NPA | carbon_kg | 10 | 99.8377 | 0.0461 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs NPA | sla_violation_pct | 10 | 1.7907 | 4.0508 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs RLS | energy_kwh | 10 | 20.9703 | 2.8652 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs RLS | carbon_kg | 10 | 85.7405 | 9.1931 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs RLS | sla_violation_pct | 10 | -0.0033 | 0.0075 | 0.3434 | 1.0 | 1 | 1.0 | False |
| CAPS vs SVC | energy_kwh | 10 | 40.7791 | 7.1244 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs SVC | carbon_kg | 10 | 91.8441 | 6.3629 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs SVC | sla_violation_pct | 10 | 1.7907 | 4.0508 | 0.3434 | 1.0 | 1 | 1.0 | False |

### 2019: CAPS with the smaller VMs vs CEEM-ML with the original ones, i.e. as published (family of 3)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS after vs CEEM_ML before | energy_kwh | 10 | 20.603 | 3.7175 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS after vs CEEM_ML before | carbon_kg | 10 | 28.4197 | 7.2207 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS after vs CEEM_ML before | sla_violation_pct | 10 | 0.452 | 0.6759 | 0.1646 | 0.0312 | 6 | 0.1646 | False |


### 2011: run means

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CAPS after | 3.4742 | 0.1375 | 7.9313 | 0.5442 | 0.8302 |
| CAPS before | 3.5371 | 0.1632 | 4.738 | 0.4888 | 0.7753 |
| CEEM_ML after | 3.7066 | 0.1717 | 10.7467 | 0.4234 | 0.7992 |
| CEEM_ML before | 3.7871 | 0.2058 | 8.7293 | 0.3976 | 0.7687 |
| EAH after | 3.6606 | 1.1812 | 7.182 | 0.4873 | 1.0 |
| EAH before | 3.8304 | 1.2312 | 4.268 | 0.442 | 1.0 |
| GREEDY_DVFS after | 3.7067 | 0.1581 | 11.654 | 0.4828 | 0.8299 |
| GREEDY_DVFS before | 3.7915 | 0.1966 | 9.2973 | 0.4365 | 0.7787 |
| GREEDY_MIN_CI after | 3.9291 | 0.1658 | 7.014 | 0.4944 | 1.0 |
| GREEDY_MIN_CI before | 4.1701 | 0.2104 | 4.5173 | 0.4473 | 1.0 |
| RLS after | 3.8591 | 1.0703 | 6.4953 | 0.4821 | 1.0 |
| RLS before | 4.0865 | 1.0529 | 4.282 | 0.4434 | 1.0 |
| SVC after | 4.5733 | 1.5354 | 19.774 | 0.449 | 1.0 |
| SVC before | 4.9394 | 1.6341 | 7.4113 | 0.3801 | 1.0 |

### 2011: effect of the smaller VMs per scheduler (family of 21)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS after vs CAPS before | energy_kwh | 10 | 1.8602 | 1.0682 | 0.0034 | 0.002 | 10 | 0.0545 | False |
| CAPS after vs CAPS before | carbon_kg | 10 | 7.1861 | 4.2934 | 0.0043 | 0.002 | 10 | 0.0646 | False |
| CAPS after vs CAPS before | sla_violation_pct | 10 | -3.1933 | 2.1601 | 0.0086 | 0.0039 | 9 | 0.1032 | False |
| CEEM_ML after vs CEEM_ML before | energy_kwh | 10 | 1.5027 | 1.8345 | 0.0969 | 0.0996 | 8 | 0.4119 | False |
| CEEM_ML after vs CEEM_ML before | carbon_kg | 10 | 5.2079 | 7.4466 | 0.1481 | 0.1406 | 8 | 0.4119 | False |
| CEEM_ML after vs CEEM_ML before | sla_violation_pct | 10 | -2.0173 | 2.3349 | 0.0824 | 0.0742 | 6 | 0.4119 | False |
| EAH after vs EAH before | energy_kwh | 10 | 3.9522 | 2.1808 | 0.0027 | 0.0039 | 9 | 0.0455 | False |
| EAH after vs EAH before | carbon_kg | 10 | 3.5239 | 9.1901 | 0.4082 | 0.4102 | 7 | 0.4119 | False |
| EAH after vs EAH before | sla_violation_pct | 10 | -2.914 | 2.1925 | 0.0148 | 0.002 | 10 | 0.1337 | False |
| GREEDY_DVFS after vs GREEDY_DVFS before | energy_kwh | 10 | 2.3924 | 1.2801 | 0.0022 | 0.0039 | 9 | 0.0421 | False |
| GREEDY_DVFS after vs GREEDY_DVFS before | carbon_kg | 10 | 7.8622 | 5.0981 | 0.0068 | 0.0039 | 9 | 0.0928 | False |
| GREEDY_DVFS after vs GREEDY_DVFS before | sla_violation_pct | 10 | -2.3567 | 2.5462 | 0.0658 | 0.0195 | 9 | 0.3947 | False |
| GREEDY_MIN_CI after vs GREEDY_MIN_CI before | energy_kwh | 10 | 4.9136 | 2.6651 | 0.0024 | 0.0039 | 9 | 0.0434 | False |
| GREEDY_MIN_CI after vs GREEDY_MIN_CI before | carbon_kg | 10 | 9.6462 | 6.218 | 0.0066 | 0.002 | 10 | 0.0928 | False |
| GREEDY_MIN_CI after vs GREEDY_MIN_CI before | sla_violation_pct | 10 | -2.4967 | 2.0977 | 0.0247 | 0.002 | 10 | 0.1976 | False |
| RLS after vs RLS before | energy_kwh | 10 | 5.5309 | 1.5827 | 0.0 | 0.002 | 10 | 0.0005 | True |
| RLS after vs RLS before | carbon_kg | 10 | -8.2718 | 9.8012 | 0.0886 | 0.0742 | 7 | 0.4119 | False |
| RLS after vs RLS before | sla_violation_pct | 10 | -2.2133 | 1.9571 | 0.0308 | 0.0039 | 9 | 0.2154 | False |
| SVC after vs SVC before | energy_kwh | 10 | 6.4671 | 2.9971 | 0.0009 | 0.0039 | 9 | 0.0174 | False |
| SVC after vs SVC before | carbon_kg | 10 | 6.7275 | 4.7159 | 0.0104 | 0.0098 | 9 | 0.1141 | False |
| SVC after vs SVC before | sla_violation_pct | 10 | -12.3627 | 9.1118 | 0.0134 | 0.002 | 10 | 0.1337 | False |

### 2011: CAPS vs every scheduler, all with the smaller VMs (family of 18)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs CEEM_ML | energy_kwh | 10 | 5.2862 | 3.3905 | 0.0064 | 0.002 | 10 | 0.0387 | False |
| CAPS vs CEEM_ML | carbon_kg | 10 | 13.9001 | 5.4312 | 0.0003 | 0.002 | 10 | 0.0024 | True |
| CAPS vs CEEM_ML | sla_violation_pct | 10 | 2.8153 | 2.5706 | 0.0351 | 0.0117 | 9 | 0.1444 | False |
| CAPS vs EAH | energy_kwh | 10 | 6.7949 | 2.6011 | 0.0002 | 0.002 | 10 | 0.0023 | True |
| CAPS vs EAH | carbon_kg | 10 | 86.7613 | 4.4853 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | -0.7493 | 1.2291 | 0.2012 | 0.2109 | 7 | 0.2012 | False |
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 5.5283 | 1.4462 | 0.0 | 0.002 | 10 | 0.0001 | True |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | 6.8645 | 3.4256 | 0.0014 | 0.002 | 10 | 0.0114 | False |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 3.7227 | 3.2424 | 0.0289 | 0.0176 | 8 | 0.1444 | False |
| CAPS vs GREEDY_MIN_CI | energy_kwh | 10 | 11.1098 | 2.4262 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs GREEDY_MIN_CI | carbon_kg | 10 | 12.1278 | 3.9909 | 0.0001 | 0.002 | 10 | 0.0008 | True |
| CAPS vs GREEDY_MIN_CI | sla_violation_pct | 10 | -0.9173 | 0.8731 | 0.0414 | 0.0312 | 8 | 0.1444 | False |
| CAPS vs RLS | energy_kwh | 10 | 11.6455 | 2.35 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs RLS | carbon_kg | 10 | 85.5275 | 4.2929 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs RLS | sla_violation_pct | 10 | -1.436 | 0.8509 | 0.0041 | 0.0039 | 9 | 0.0287 | False |
| CAPS vs SVC | energy_kwh | 10 | 24.4739 | 6.2819 | 0.0 | 0.002 | 10 | 0.0001 | True |
| CAPS vs SVC | carbon_kg | 10 | 89.3534 | 4.2813 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs SVC | sla_violation_pct | 10 | 11.8427 | 10.6408 | 0.0329 | 0.0059 | 9 | 0.1444 | False |

### 2011: CAPS with the smaller VMs vs CEEM-ML with the original ones, i.e. as published (family of 3)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS after vs CEEM_ML before | energy_kwh | 10 | 6.7552 | 3.2986 | 0.0012 | 0.0039 | 9 | 0.0025 | True |
| CAPS after vs CEEM_ML before | carbon_kg | 10 | 18.8715 | 5.913 | 0.0 | 0.002 | 10 | 0.0001 | True |
| CAPS after vs CEEM_ML before | sla_violation_pct | 10 | 0.798 | 3.9403 | 0.6577 | 0.6621 | 6 | 0.6577 | False |


## 7b. 2011 trace with 20 test windows (A-89; seeds 10-19 = windows 564 + 12k)

Added after the 10-window result (CAPS vs CEEM-ML energy: Holm p = 0.013). Rule fixed before the runs: significant = Holm p < 0.01 and >= 18 of 20 windows agree; the 10 new windows are also shown alone.

### Run means, 20 windows

| label | energy_kwh | carbon_kg | sla_violation_pct | avg_util_active | mean_freq_ratio_active |
|---|---|---|---|---|---|
| CAPS | 3.1966 | 0.1431 | 5.2857 | 0.4632 | 0.7726 |
| CEEM_ML | 3.4892 | 0.194 | 8.1637 | 0.3759 | 0.789 |
| EAH | 3.4243 | 1.1703 | 4.371 | 0.4198 | 1.0 |
| GREEDY_DVFS | 3.484 | 0.1811 | 8.3777 | 0.415 | 0.7992 |
| RLS | 3.6444 | 0.997 | 4.325 | 0.4226 | 1.0 |
| SVC | 4.4379 | 1.5237 | 9.1487 | 0.3642 | 1.0 |

### CAPS vs baselines, 20 windows (family of 9)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs GREEDY_DVFS | energy_kwh | 20 | 6.9809 | 1.1334 | 0.0 | 0.0 | 20 | 0.0 | True |
| CAPS vs GREEDY_DVFS | carbon_kg | 20 | 8.854 | 3.2982 | 0.0 | 0.0 | 18 | 0.0001 | True |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 20 | 3.092 | 1.3213 | 0.0001 | 0.0 | 19 | 0.0003 | True |
| CAPS vs CEEM_ML | energy_kwh | 20 | 6.174 | 2.2036 | 0.0 | 0.0 | 18 | 0.0001 | True |
| CAPS vs CEEM_ML | carbon_kg | 20 | 16.7068 | 3.9646 | 0.0 | 0.0 | 20 | 0.0 | True |
| CAPS vs CEEM_ML | sla_violation_pct | 20 | 2.878 | 1.8277 | 0.0038 | 0.0018 | 18 | 0.0052 | True |
| CAPS vs EAH | energy_kwh | 20 | 7.6053 | 2.0041 | 0.0 | 0.0 | 20 | 0.0 | True |
| CAPS vs EAH | carbon_kg | 20 | 88.7188 | 2.2843 | 0.0 | 0.0 | 20 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 20 | -0.9147 | 0.5533 | 0.0026 | 0.0003 | 17 | 0.0052 | False |

### CAPS vs baselines, the 10 new windows alone (family of 9)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CAPS vs GREEDY_DVFS | energy_kwh | 10 | 7.9045 | 1.8251 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs GREEDY_DVFS | carbon_kg | 10 | 9.9832 | 6.1122 | 0.005 | 0.0039 | 9 | 0.0149 | False |
| CAPS vs GREEDY_DVFS | sla_violation_pct | 10 | 1.6247 | 0.7849 | 0.0011 | 0.0039 | 9 | 0.005 | True |
| CAPS vs CEEM_ML | energy_kwh | 10 | 7.3556 | 3.4784 | 0.001 | 0.0039 | 9 | 0.005 | True |
| CAPS vs CEEM_ML | carbon_kg | 10 | 20.491 | 5.7517 | 0.0 | 0.002 | 10 | 0.0001 | True |
| CAPS vs CEEM_ML | sla_violation_pct | 10 | 1.7647 | 3.0618 | 0.2247 | 0.2324 | 8 | 0.2247 | False |
| CAPS vs EAH | energy_kwh | 10 | 6.4612 | 2.4735 | 0.0002 | 0.002 | 10 | 0.0014 | True |
| CAPS vs EAH | carbon_kg | 10 | 90.942 | 2.3011 | 0.0 | 0.002 | 10 | 0.0 | True |
| CAPS vs EAH | sla_violation_pct | 10 | -1.3593 | 0.9775 | 0.0118 | 0.002 | 10 | 0.0236 | False |

### CEEM-ML vs EAH, 20 windows (family of 3; re-test of the 10-window energy saving)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML vs EAH | energy_kwh | 20 | 1.1161 | 2.9758 | 0.4421 | 0.4405 | 11 | 0.4421 | False |
| CEEM_ML vs EAH | carbon_kg | 20 | 85.9982 | 2.5107 | 0.0 | 0.0 | 20 | 0.0 | True |
| CEEM_ML vs EAH | sla_violation_pct | 20 | -3.7927 | 1.6223 | 0.0001 | 0.0 | 19 | 0.0002 | True |

### CEEM-ML vs EAH, the 10 new windows alone (family of 3)

| comparison | metric | n | mean | ci | p_t | p_flip | same_sign | p_holm | sig |
|---|---|---|---|---|---|---|---|---|---|
| CEEM_ML vs EAH | energy_kwh | 10 | -1.4176 | 4.8206 | 0.5226 | 0.5156 | 7 | 0.5226 | False |
| CEEM_ML vs EAH | carbon_kg | 10 | 87.616 | 3.8285 | 0.0 | 0.002 | 10 | 0.0 | True |
| CEEM_ML vs EAH | sla_violation_pct | 10 | -3.124 | 2.7265 | 0.0291 | 0.0059 | 9 | 0.0582 | False |

