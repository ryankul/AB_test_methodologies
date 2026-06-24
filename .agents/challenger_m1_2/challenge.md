# Challenge Report: Bayesian A/B Testing Guide Verification

## Challenge Summary

**Overall risk assessment**: **HIGH**

During empirical verification of `bayesian_ab_testing_guide.ipynb`, we identified a **critical silent numerical failure** in the analytical P2BB SciPy integration function, a **severe memory scalability bottleneck** in the Bootstrap sampler, and a **statistical anomaly** in the continuous posterior update when $N=1$. 

---

## Challenges

### [Critical] Challenge 1: Silent Numerical Integration Failure in `calculate_p2bb_scipy`

- **Assumption challenged**: Assumed that SciPy's adaptive quadrature integrator (`scipy.integrate.quad`) over the static interval $[0, 1]$ will always compute the Probability to be Better (P2BB) accurately for any valid Beta distribution parameters.
- **Attack scenario**: When the sample sizes/priors are large (e.g., $N \ge 50,000$ per group, which is standard in high-traffic online experiments), the Beta distributions become extremely narrow spikes. Because SciPy's integrator uses a set of initial test points across $[0, 1]$, if the peak of the PDF (width $\approx 10^{-4}$) falls between these initial test points, the integrator evaluates the function as $0.0$ everywhere.
- **Blast radius**: The integrator terminates immediately and returns `0.000000` with **zero warnings or errors**. For a highly successful treatment group (where the true P2BB is $\approx 1.0$), the guide will report a P2BB of $0.0$, indicating that the treatment is worse, causing a major business error (rejecting a highly successful feature).
- **Mitigation**: Restrict the integration domain to the actual non-zero support of the Beta distributions using high-coverage percentiles (e.g., from the $10^{-12}$ percentile of the minimum distribution to the $1 - 10^{-12}$ percentile of the maximum distribution). This forces the integrator to sample within the narrow peak region, resolving the failure completely.

### [High] Challenge 2: Memory/OOM Bottleneck in Bootstrap Calculation

- **Assumption challenged**: Assumed that the NumPy matrix-based bootstrap implementation (`np.random.choice` generating a 2D array of shape `(n_resamples, len(data))`) is scalable to real-world A/B testing datasets.
- **Attack scenario**: If a visitor dataset has $100,000$ users per group, running the default bootstrap analysis with $100,000$ resamples requires allocating a matrix of size $100,000 \times 100,000 = 10,000,000,000$ floats.
- **Blast radius**: Generating this single matrix consumes **80 Gigabytes of RAM**, which will trigger an immediate Out-Of-Memory (OOM) error and crash the Jupyter kernel/runner.
- **Mitigation**: Implement bootstrapping in chunks (mini-batches) or via loop-based aggregation (e.g. processing 1,000 resamples at a time), which reduces the memory overhead to $O(N_{\text{chunk}} \times N_{\text{data}})$ and bounds peak memory usage to a few megabytes.

### [Medium] Challenge 3: Statistical Over-confidence when $N=1$ in Continuous Conjugate Models

- **Assumption challenged**: Assumed that plugging the sample variance $s^2$ (or a minimum default value of `1e-9` when variance is zero) into the conjugate Normal-Normal model works robustly for all sample sizes.
- **Attack scenario**: When a treatment or control group has exactly $N=1$ observation, the sample variance cannot be estimated and defaults to `1e-9`. The model interprets this as a known, extremely low data variance, leading to a posterior variance of $10^{-9}$ for the mean.
- **Blast radius**: The model incorrectly concludes that it is $100\%$ confident in the population mean after seeing a single observation, violating basic statistical principles of uncertainty under small samples.
- **Mitigation**: Enforce a minimum sample size constraint ($N \ge 2$) before fitting the Normal-Normal or Log-Normal updates, or use a proper conjugate prior where the variance is treated as unknown (e.g., Normal-Inverse-Gamma distribution).

---

## Stress Test Results

### 1. SciPy Analytical Integration vs Monte Carlo P2BB

We tested $A \sim \text{Beta}(\text{scale}, 9 \times \text{scale})$ and $B \sim \text{Beta}(1.05 \times \text{scale}, 8.95 \times \text{scale})$ (corresponding to $10.0\%$ vs $10.5\%$ conversion rates) as the sample scale increased:

| Scale (Trials per Group) | SciPy P2BB Estimate | Monte Carlo P2BB (200k samples) | Difference | Status |
| :--- | :--- | :--- | :--- | :--- |
| 10 | 0.509384 | 0.508400 | 0.000984 | **PASS** |
| 100 | 0.646875 | 0.646770 | 0.000105 | **PASS** |
| 1,000 | 0.878181 | 0.877575 | 0.000606 | **PASS** |
| 5,000 | 0.995429 | 0.995180 | 0.000249 | **PASS** |
| 10,000 | 0.999886 | 0.999880 | 0.000006 | **PASS** |
| **50,000** | **0.000000** | **1.000000** | **1.000000** | ❌ **FAIL** (Silent integration failure) |
| **100,000** | **0.000000** | **1.000000** | **1.000000** | ❌ **FAIL** (Silent integration failure) |
| **500,000** | **0.000000** | **1.000000** | **1.000000** | ❌ **FAIL** (Silent integration failure) |

- **Observation**: At a scale of 50,000 and above, SciPy integration fails completely, reporting 0.0 probability that Group B is better, whereas the true probability is 1.0 (as correctly estimated by Monte Carlo).

### 2. Monte Carlo Convergence Funnel Validation

For $A \sim \text{Beta}(20, 80)$ and $B \sim \text{Beta}(25, 75)$ (True SciPy P2BB = `0.803555`), we evaluated the mean estimate, empirical bias, and standard deviation across 50 independent runs for each sample size:

| MC Samples ($N$) | Mean Estimate | Empirical Bias | Empirical Std Dev | Theoretical SE | Time (Avg) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 10 | 0.796000 | -0.007555 | 0.132605 | 0.125640 | 0.00002s |
| 50 | 0.799200 | -0.004355 | 0.056704 | 0.056188 | 0.00003s |
| 200 | 0.803600 | +0.000045 | 0.031844 | 0.028094 | 0.00007s |
| 1,000 | 0.802960 | -0.000595 | 0.012906 | 0.012564 | 0.00028s |
| 5,000 | 0.803808 | +0.000253 | 0.004937 | 0.005619 | 0.00123s |
| 20,000 | 0.803307 | -0.000248 | 0.002832 | 0.002809 | 0.00432s |
| 100,000 | 0.803426 | -0.000129 | 0.001283 | 0.001256 | 0.02132s |
| 500,000 | 0.803553 | -0.000002 | 0.000595 | 0.000562 | 0.11570s |

- **Observation**: The Monte Carlo estimate converges as expected at the rate of $O(1/\sqrt{N})$, and the empirical standard deviation aligns closely with the theoretical standard error.

### 3. Performance Scalability under Large Datasets

We ran the synthetic Wolt continuous revenue generator ($10\%$ conversion vs $12\%$ conversion) and measured execution speed:

| Dataset Size ($N$) | Data Gen Time | OLS Fit Time | Bootstrap P2BB (100 runs) | Continuous Analysis Time |
| :--- | :--- | :--- | :--- | :--- |
| 1,000 | 0.0014s | 0.0016s | 0.0017s | 0.0178s |
| 10,000 | 0.0020s | 0.0031s | 0.0332s | 0.2439s |
| 100,000 | 0.0064s | 0.0089s | 0.1944s | 1.8233s |

- **Observation**: The execution times grow linearly and remain well within practical limits for typical notebook usage.

---

## Unchallenged Areas

- **Dashboard UI Interactivity**: The actual responsiveness of the Jupyter ipywidgets in a browser (e.g., rendering lag, interactive slider updates) was not tested because the test runner operates headlessly.
- **Alternative Integration Routines**: We did not stress-test alternative numerical integration routines in SciPy (e.g., `romberg`, `simpson`) since the notebook specifically uses `quad`.
