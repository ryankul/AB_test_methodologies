# Original User Request

## Initial Request — 2026-06-24T21:44:50+02:00

An interactive Jupyter Notebook (`bayesian_ab_testing_guide.ipynb`) that acts as a go-to reference and playground for a frequentist analyst to learn Bayesian A/B testing methodology. It progresses from binary metrics (Beta-Binomial) to continuous metrics (Revenue per Customer: Normal-Normal, Log-Normal, Bootstrap), providing both standard library implementations (using `scipy.stats`, `statsmodels`) and manual "from-scratch" implementations for educational transparency.

Working directory: `C:\Users\erhan\Documents\GitHub\AB_testing_practices`
Integrity mode: development

## Requirements

### R1. OLS Regression Baseline
- Generate synthetic binary conversion and continuous revenue data inline.
- Fit OLS treatment dummy models on binary conversions and continuous revenue data using `statsmodels` OLS regression.
- Print standard summary tables and interpret treatment coefficients, p-values, and 95% confidence intervals.

### R2. Act 1: Bayesian Foundations (Binary Metrics)
- Explain Beta distribution using "Jar of Marbles" analogy.
- Illustrate conjugate update: $\text{Beta}(\alpha_{\text{prior}} + s, \beta_{\text{prior}} + f)$.
- Provide concrete calculations transitioning from a prior to posterior (both using `scipy.stats.beta` and manually showing parameter updates).
- Add an interactive widget to adjust prior and observed data.
- Contrast Confidence Intervals vs. Credible Intervals side-by-side with shaded plots.
- Show Prior Sensitivity by plotting posteriors under multiple priors.

### R3. Act 2: Decision-Making via Monte Carlo (Binary Metrics)
- Explain Monte Carlo (guess-and-count, why/when, pros/cons, iteration effects, standard error scaling).
- Plot convergence funnel of P2BB as draws scale from 100 to 1,000,000.
- Compute P2BB and Expected Loss:
  - Provide a manual implementation using NumPy's random number generator and direct mean/maximum logic.
  - Provide a reference comparison using SciPy numerical integration if applicable.
  - Print step-by-step calculation tables.
- Plot Expected Loss over time.
- Simulate sequential updating over 14 days and plot cumulative posteriors, P2BB, Expected Loss, and p-values.
- Explain and calculate ROPE (Region of Practical Equivalence) with a shaded lift distribution plot.

### R4. Act 3: Revenue Per Customer (Continuous Metrics)
- Explain why continuous metrics are harder.
- Implement Normal-Normal Conjugate model (CLT approach) with step-by-step posterior calculations (both via formulas and standard library).
- Implement Log-Normal Model for right-skewed data.
- Implement Non-parametric Bootstrap.
- Simulate realistic Wolt-like revenue data (spike at €0 + log-normal order values) to run these models on.
- Compute P2BB and Expected Loss in Euros for all three methods.

### R5. Act 4: Interactive Dashboard
- Combined `ipywidgets` dashboard with dropdown to choose metric type, sliders for priors, inputs, and thresholds, and live plots/decisions.

## Acceptance Criteria

### Execution & Structure
- [ ] Notebook is saved at `C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb`.
- [ ] First cell contains the try-except auto-install code for dependencies (`numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `ipywidgets`, `statsmodels`).
- [ ] All cells execute sequentially without errors.

### Visualizations & Explanations
- [ ] Clean, professional seaborn/matplotlib plots (prior vs posterior, CI vs credible interval, MC convergence, expected loss over time, daily sequential evolution, ROPE regions, skewed vs log-normal revenue histograms).
- [ ] Clear ELI5 explanations for every mathematical concept.
