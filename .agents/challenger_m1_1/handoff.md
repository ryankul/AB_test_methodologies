# Handoff Report — Challenger 1

## 1. Observation

- **Notebook path**: `C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb`
- **OLS Variable Selection**: In cell 2, `fit_ols_model` is defined as:
  ```python
  y_col = "converted" if "converted" in df.columns else "revenue"
  ```
  Running `python -c "from tests.stress_test import load_notebook; ns = load_notebook('bayesian_ab_testing_guide.ipynb'); print('Dependent variable in ols_continuous:', ns['ols_continuous'].model.endog_names)"` returned:
  ```
  Dependent variable in ols_continuous: converted
  ```
- **SciPy Integration Underflow**: In cell 4, `calculate_p2bb_scipy` is defined using `integrate.quad` over range $[0, 1]$. Running our stress test script (`python tests/stress_test.py`) with parameters `alpha_A=1e6, beta_A=9e6` and `alpha_B=1.01e6, beta_B=8.99e6` returned:
  ```
  SciPy P2BB: 0.00000000 (Time: 0.0050s)
  MC P2BB (100k samples): 1.00000000 (Time: 0.0166s)
  ```
  For Haldane prior zero data:
  ```
  Haldane Prior Zero Data P2BB: SciPy=4.20288798613753e-09, MC=0.24871
  ```
- **Lognormal Expected Loss Explosion**: In cell 6, `run_continuous_analysis` computes:
  ```python
  mu_post_log_A, var_post_log_A = lognormal_update(pos_A, 0.0, 100.0)
  ```
  Running `python -c "from tests.stress_test import load_notebook; import pandas as pd; ns = load_notebook('bayesian_ab_testing_guide.ipynb'); df = pd.DataFrame({'treatment': [0]*10 + [1]*10, 'revenue': [0.0]*10 + [0.0]*10}); print(ns['run_continuous_analysis'](df))"` returned:
  ```
  {'normal': {'p2bb': 0.50006, 'expected_loss': 5.657277530271354e-06}, 'lognormal': {'p2bb': 0.49852, 'expected_loss': 167108696704.0859}, 'bootstrap': {'p2bb': 0.0, 'expected_loss': 0.0}}
  ```
- **MC Convergence Funnel**: Running the stress test script with ground-truth P2BB $0.84491321$ across log-scaled draws yielded:
  - 10 draws: MAE = `0.086407`
  - 100 draws: MAE = `0.031817` (Ratio 100/10: 2.72x vs Theoretical 3.16x)
  - 1000 draws: MAE = `0.008752` (Ratio 1000/100: 3.64x vs Theoretical 3.16x)
  - 10000 draws: MAE = `0.002619` (Ratio 10000/1000: 3.34x vs Theoretical 3.16x)
  - 100000 draws: MAE = `0.000854` (Ratio 100000/10000: 3.07x vs Theoretical 3.16x)
  - 1000000 draws: MAE = `0.000311` (Ratio 1000000/100000: 2.75x vs Theoretical 3.16x)

---

## 2. Logic Chain

1. **OLS Bug**: The helper function `fit_ols_model` prioritizes `"converted"` over `"revenue"`. Because the continuous metrics dataset `df_continuous` contains both columns, the OLS model `ols_continuous` is fitted on `"converted"` rather than `"revenue"`. Therefore, the OLS estimates in the continuous section are conceptually wrong (they estimate conversion probability rather than revenue).
2. **SciPy Integration Bug**: For large sample sizes (e.g. $10^6$ trials), the posterior Beta PDF becomes extremely narrow. `integrate.quad` uses a coarse initial evaluation grid that fails to hit this narrow peak, leading to numerical underflow where it evaluates the integrand as exactly 0.0 everywhere, returning a false P2BB of 0.0. Under Haldane priors with zero data, `integrate.quad` misses the singularities at 0 and 1, yielding a false P2BB close to 0 instead of 0.25 (which represents the 25% probability that B > A when considering ties).
3. **Lognormal Expected Loss Bug**: When the conversion count in a group is zero, the positive data is empty. The posterior update for log-mean returns the prior distribution $Normal(0, 100)$. Because this prior is highly diffuse (standard deviation is 10.0), exponentiating samples drawn from it leads to extreme outliers (up to trillions). This causes the calculated expected loss to explode to the order of billions, even when both groups have exactly zero conversions.
4. **MC Funnel Convergence**: The empirical Mean Absolute Error (MAE) decreases at approximately a $1/\sqrt{N}$ rate as sample sizes increase from 10 to $10^6$. The ratio of MAE reduction between successive powers of 10 is consistently close to the theoretical $\sqrt{10} \approx 3.16$, confirming that the Monte Carlo convergence funnel is mathematically sound.

---

## 3. Caveats

- **Matplotlib/UI rendering**: The graphical dashboard widgets and plotting functions were not stress-tested because GUI components cannot be run and tested in a headless terminal environment.
- **Priors configuration**: The expected loss explosion is heavily dependent on the choice of a diffuse log-mean prior variance (100.0). A tighter prior would limit the scale of the explosion but not resolve the underlying lack of a guard clause.

---

## 4. Conclusion

The mathematical calculations in `bayesian_ab_testing_guide.ipynb` are correct in their general formulation but suffer from severe robustness and conceptual implementation flaws:
- The OLS baseline for continuous metrics incorrectly fits on the binary indicator target.
- SciPy integration fails under large sample parameters due to peak grid-miss, and under Haldane priors due to singular edges.
- The lognormal expected loss calculation explodes to billions under zero conversions due to exponentiating diffuse prior samples.
- The Monte Carlo simulation methods and their convergence rate are correct and highly robust.

---

## 5. Verification Method

- **Project Tests**: Run `pytest` to verify the baseline test suite passes:
  ```powershell
  pytest
  ```
- **Stress Tests**: Run the stress testing script to verify all numerical failures and the Monte Carlo convergence behavior:
  ```powershell
  python tests/stress_test.py
  ```
- **Inspecting Reports**: Review the detailed findings in `.agents/challenger_m1_1/challenge.md` and `.agents/challenger_m1_1/handoff.md`.
