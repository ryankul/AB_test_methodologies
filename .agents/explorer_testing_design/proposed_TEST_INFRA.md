# Test Infrastructure Design: Bayesian A/B Testing Guide

This document details the testing architecture designed for the Bayesian A/B Testing Guide Jupyter Notebook (`bayesian_ab_testing_guide.ipynb`).

---

## 1. Testing Strategy

Since the core product is an interactive Jupyter Notebook, we employ an **opaque-box E2E test runner** that programmatically executes the notebook's code cells sequentially in a shared namespace. This allows us to:
1. **Assert Sequential Correctness**: Ensure the entire notebook runs from start to finish without raising exceptions (runtime errors, name errors, syntax errors).
2. **Verify Mathematical Logic**: Run unit and integration tests directly on the variables, datasets, models, and calculation functions defined inside the notebook.
3. **Prevent regressions**: Keep calculations (like P2BB, Expected Loss, and Regression estimates) aligned with expectations.

---

## 2. Test Runner Architecture

The test harness consists of two proposed files:
- **`tests/conftest.py`**:
  - Automatically sets matplotlib to a non-interactive backend (`Agg`) to prevent GUI windows from opening and blocking headlessly.
  - Locates `bayesian_ab_testing_guide.ipynb` relative to the workspace root.
  - Loads and parses the notebook via `nbformat`.
  - Injects `UNDER_TEST = True` and Jupyter environment defaults (like a mock `display` and `get_ipython`) to prevent NameErrors.
  - Preprocesses cells to comment out IPython line/cell magics (like `%matplotlib inline`, `%%time`) and shell escapes (like `!pip install`).
  - Executes code cells sequentially using Python's `exec()` within a shared session-scoped namespace dictionary `notebook_ns`.
  - Gracefully skips tests if the notebook file does not exist or has no code cells.
- **`tests/test_notebook.py`**:
  - Implements 60 test cases across 4 tiers of testing.
  - Uses the `notebook_ns` fixture to retrieve variables and call functions from the notebook.

---

## 3. Package Status Checklist

Before running tests, the system environment must have the required dependencies installed. Below is the package status checked on the target system:

| Package | Status | Version | Verification Method |
|---|---|---|---|
| **pytest** | ❌ **NOT INSTALLED** | N/A | `python -c "import pytest"` failed with ModuleNotFoundError |
| **nbconvert** | ✅ **Installed** | 7.17.1 | `python -c "import nbconvert; print('OK')"` |
| **nbformat** | ✅ **Installed** | 5.10.4 | `python -c "import nbformat; print('OK')"` |
| **ipywidgets** | ✅ **Installed** | 8.1.8 | `python -c "import ipywidgets; print('OK')"` |
| **statsmodels** | ✅ **Installed** | 0.14.4 | `python -c "import statsmodels; print('OK')"` |
| **scipy** | ✅ **Installed** | 1.15.2 | `python -c "import scipy; print('OK')"` |
| **numpy** | ✅ **Installed** | 1.26.4 | `python -c "import numpy; print('OK')"` |

---

## 4. Test Case Matrix (60 Tests)

### Tier 1: Feature Coverage (25 Tests)
- **R1: OLS Baseline**
  - `test_r1_df_binary_exists`: Verifies `df_binary` exists and is a pandas DataFrame.
  - `test_r1_df_binary_columns`: Verifies columns `treatment` and `converted` exist in `df_binary`.
  - `test_r1_ols_binary_exists`: Verifies `ols_binary` is a fitted statsmodels OLS model.
  - `test_r1_ols_binary_params`: Verifies treatment coefficients and p-values are valid float types.
  - `test_r1_ols_binary_summary`: Verifies summary output exists and contains "treatment".
- **R2: Bayesian Foundations**
  - `test_r2_beta_conjugate_update_function_exists`: Verifies `beta_posteriors` exists.
  - `test_r2_beta_conjugate_update_math`: Verifies alpha/beta update logic mathematically.
  - `test_r2_credible_intervals`: Verifies credible interval bounds are between 0 and 1.
  - `test_r2_prior_sensitivity_analysis`: Verifies sensitivity analysis runs without error.
  - `test_r2_jar_of_marbles_analogy`: Verifies marble selection probability calculation.
- **R3: Monte Carlo Decision-Making**
  - `test_r3_p2bb_binary_mc_exists`: Verifies probability is between 0 and 1.
  - `test_r3_p2bb_binary_scipy_exists`: Verifies SciPy analytical integration probability is between 0 and 1.
  - `test_r3_expected_loss_binary_exists`: Verifies expected loss exists and is non-negative.
  - `test_r3_mc_vs_scipy_equivalence`: Verifies MC approximation is close to SciPy integration.
  - `test_r3_rope_lift_analysis`: Verifies ROPE calculation executes.
- **R4: Continuous Metrics (Revenue)**
  - `test_r4_df_continuous_exists`: Verifies `df_continuous` exists and has `treatment` and `revenue`.
  - `test_r4_ols_continuous_exists`: Verifies `ols_continuous` is a fitted statsmodels OLS model.
  - `test_r4_normal_posteriors_function`: Verifies Normal-Normal conjugate update calculations.
  - `test_r4_lognormal_posteriors_function`: Verifies Log-Normal conjugate update calculations.
  - `test_r4_bootstrap_p2bb_function`: Verifies Bootstrap-based P2BB returns a valid probability.
- **R5: Combined Dashboard**
  - `test_r5_dashboard_widget_exists`: Verifies `create_dashboard` exists.
  - `test_r5_widget_state_defaults`: Verifies default widget container is created.
  - `test_r5_widget_handlers_exist`: Verifies `update_dashboard_display` update event handler is defined.
  - `test_r5_dashboard_metric_selection`: Verifies layout updates when selecting different metric types.
  - `test_r5_dashboard_render_without_error`: Verifies dashboard renders without error.

### Tier 2: Boundary & Corner Cases (25 Tests)
- **R1: OLS Baseline**
  - `test_r1_zero_conversions`: Checks behavior when conversions are 0 in both groups.
  - `test_r1_all_conversions`: Checks behavior when conversions are 100% in both groups.
  - `test_r1_single_observation`: Checks OLS with only 1 observation per group.
  - `test_r1_unbalanced_groups`: Checks OLS with 99% Control and 1% Treatment.
  - `test_r1_multicollinearity`: Checks OLS with zero-variance treatment column (all 0s).
- **R2: Bayesian Foundations**
  - `test_r2_zero_successes`: Checks Beta update with 0 successes.
  - `test_r2_zero_trials`: Checks Beta update with 0 trials (returns prior).
  - `test_r2_extreme_prior`: Checks Haldane prior (0,0) and Jeffreys prior (0.5,0.5).
  - `test_r2_conversion_rate_greater_than_one`: Checks that ValueError is raised if successes > trials.
  - `test_r2_negative_priors`: Checks that ValueError is raised for negative priors.
- **R3: Monte Carlo Decision-Making**
  - `test_r3_mc_zero_samples`: Checks that ValueError is raised if n_samples <= 0.
  - `test_r3_scipy_integration_flat_priors`: Checks analytical integration with flat priors (yields 0.5).
  - `test_r3_complete_separation_mc`: Checks P2BB is 1.0 when B is 100% and A is 0%.
  - `test_r3_expected_loss_same_distributions`: Checks expected loss is ~0 when distributions are identical.
  - `test_r3_sequential_timeline_empty`: Checks that sequential analysis raises ValueError for empty timelines.
- **R4: Continuous Metrics**
  - `test_r4_zero_revenue_all`: Checks Normal-Normal update with all 0 revenue data.
  - `test_r4_negative_revenue`: Checks that Log-Normal update raises ValueError for negative values.
  - `test_r4_bootstrap_zero_variance`: Checks Bootstrap with identical data values (0 variance).
  - `test_r4_lognormal_extreme_outliers`: Checks Log-Normal update with extreme outliers (10000x).
  - `test_r4_wolt_data_simulation_parameters`: Checks zero-inflation bounds (raises ValueError for < 0 or > 1).
- **R5: Combined Dashboard**
  - `test_r5_widget_slider_limits`: Checks that widget sliders enforce positive min values.
  - `test_r5_widget_text_input_invalid`: Checks TypeError/ValueError on non-numeric inputs.
  - `test_r5_widget_no_data`: Checks dashboard rendering handles empty data gracefully.
  - `test_r5_widget_rapid_updates`: Checks rapid updates preserve state consistency.
  - `test_r5_widget_extreme_thresholds`: Checks dashboard handles 0% and 100% decision thresholds.

### Tier 3: Cross-Feature Combinations (5 Tests)
- `test_r3_ols_p_value_vs_bayesian_p2bb`: Verifies that when OLS treatment effect is positive and p-value is extremely small (<0.001), Bayesian P2BB is close to 1.0.
- `test_r3_expected_loss_vs_ols_treatment_effect`: Verifies Expected Loss of choosing Treatment decreases as the positive OLS treatment effect becomes larger.
- `test_r3_binary_vs_continuous_bootstrap`: Verifies that Bootstrap on binary data matches the conjugate Beta-Binomial MC probability.
- `test_r3_prior_sensitivity_on_regression_discrepancy`: Verifies that a strong negative prior pulls Bayesian posterior mean below OLS coefficient estimate.
- `test_r3_rope_vs_ols_confidence_interval`: Verifies that when OLS confidence interval is completely outside ROPE, probability of being in ROPE is very low.

### Tier 4: Real-World Application Scenarios (5 Tests)
- `test_r4_scenario_wolt_revenue_analysis`: Simulates higher conversion but lower average order values (e.g. food delivery App) and verifies Normal-Normal, Log-Normal, and Bootstrap results.
- `test_r4_scenario_low_traffic_high_impact`: Simulates low-traffic test (n=50) and verifies skeptical priors prevent false-positive launch decisions compared to flat priors.
- `test_r4_scenario_high_traffic_low_effect`: Simulates high-traffic test (n=100,000) showing OLS significance but Expected Loss below practical significance (ROPE).
- `test_r4_scenario_sequential_early_stopping`: Simulates daily sequential test of a terrible treatment and verifies early stopping triggers before day 14.
- `test_r4_scenario_extreme_zero_inflation`: Simulates subscription service (99% paying 0, 1% paying 100) and compares Bootstrap with Normal-Normal model.

---

## 5. Execution Instructions

Once pytest is installed, tests can be run using the following command from the project root:
```bash
pytest -v tests/test_notebook.py
```
If the notebook is not implemented yet, the runner will gracefully skip the tests.
