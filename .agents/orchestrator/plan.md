# Project: Bayesian A/B Testing Guide

## Architecture
This project is an interactive Jupyter Notebook (`bayesian_ab_testing_guide.ipynb`) that acts as a go-to reference and playground for A/B testing methodologies.
It contains the following key components:
1. **Dependency Auto-installer**: Try-except installation block for `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `ipywidgets`, `statsmodels`.
2. **OLS Regression Baseline**: Synthetic data generation, dummy treatment OLS fit via statsmodels, confidence intervals, p-values, and summary tables.
3. **Bayesian Foundations (Binary)**: Explanation, Beta distribution analogy, conjugate updates, widget-based updates, CI vs. Credible interval comparisons (shaded plots), and prior sensitivity analysis.
4. **Monte Carlo Decision-Making**: Convergence funnels, P2BB & Expected Loss (NumPy manual vs. SciPy integration), sequential updates (14-day timeline), and ROPE lift analysis.
5. **Continuous Metrics (Revenue per Customer)**: Wolt-like data simulation (zero-inflation + lognormal order values), Normal-Normal conjugate model, Log-Normal model, and non-parametric Bootstrap.
6. **Unified Interactive Dashboard**: Complete widget-based console selecting metric type, sliders for priors, inputs, thresholds, and displaying live updates/decisions.

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| T1 | Test Suite Setup | Create TEST_INFRA.md and E2E test script (`tests/test_notebook.py`) | None | DONE |
| M1 | Notebook Implementation (R1-R5) | Full implementation of the notebook including OLS baseline, Bayesian foundations, Monte Carlo, Revenue per Customer, and widgets | T1 | IN_PROGRESS (ce839e7a-152c-41fc-a4ae-e17561fac04b) |
| M2 | Adversarial Hardening (Tier 5) | Challenger coverage audits, fix edge cases, robust testing | M1 | PLANNED |

## Interface Contracts
- **Notebook File**: `bayesian_ab_testing_guide.ipynb`
- **Output Variable Conventions (for tests)**:
  - Synthetic datasets: `df_binary`, `df_continuous`
  - OLS models: `ols_binary`, `ols_continuous`
  - Binary stats: `p2bb_binary_mc`, `p2bb_binary_scipy`, `expected_loss_binary`
  - Continuous stats: `p2bb_normal`, `expected_loss_normal`, `p2bb_lognormal`, `expected_loss_lognormal`, `p2bb_bootstrap`, `expected_loss_bootstrap`
- **Dashboards**: Must run inside a Jupyter notebook environment using standard `ipywidgets`.

## Code Layout
- `bayesian_ab_testing_guide.ipynb` - The primary guide/playground notebook.
- `tests/test_notebook.py` - Opaque-box E2E test suite.
- `tests/conftest.py` - Test fixtures.
