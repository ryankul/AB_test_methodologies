# Handoff Report: Bayesian A/B Testing Guide Verification

## 1. Observation

- **Notebook path**: `C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb`
- **Unit/Integration Test Execution**: We ran the existing test suite:
  ```powershell
  pytest -v tests/test_notebook.py
  ```
  Result: `60 passed in 4.71s`. All tests passed.
- **Stress-Test Execution**: We created and ran a stress testing script:
  ```powershell
  python tests/stress_tests.py
  ```
  And observed the following verbatim results:
  - **SciPy Integration Limits**:
    - `Scale: 10000 | SciPy: 0.999886 | MC: 0.999880 | Diff: 0.000006 | Status: PASS`
    - `Scale: 50000 | SciPy: 0.000000 | MC: 1.000000 | Diff: 1.000000 | Status: FAIL`
    - `Scale: 100000 | SciPy: 0.000000 | MC: 1.000000 | Diff: 1.000000 | Status: FAIL`
    - `Scale: 500000 | SciPy: 0.000000 | MC: 1.000000 | Diff: 1.000000 | Status: FAIL`
  - **Case 5 (trials = 10,000,000, successes = 1,000,000)**:
    - `P2BB SciPy: 0.000000 | P2BB MC: 1.000000` (Mismatch of 1.0, FAIL)
  - **Case 6 (N=1 observation in Continuous Update)**:
    - `Normal update with N=1: mu=10.499999999895, var=9.9999999999e-10`
    - `Lognormal update with N=1: mu=2.351375257139964, var=9.9999999999e-10`
  - **Bootstrap memory allocation**:
    - The code `np.random.choice(data_A, size=(n_samples, len(data_A)), replace=True)` allocates a single matrix of size `n_samples * len(data_A)`. At $N=100,000$ users and $100,000$ resamples, this requires $10^{10}$ elements ($\approx 80$ GB of RAM).
  - **Monte Carlo Convergence**:
    - Standard deviation of MC estimates across 50 runs:
      - `Samples: 10` -> `Std Dev: 0.132605` (Theoretical: `0.125640`)
      - `Samples: 100000` -> `Std Dev: 0.001283` (Theoretical: `0.001256`)
      - Average execution time for 500,000 draws was `0.11570s`.

---

## 2. Logic Chain

1. In `calculate_p2bb_scipy`, `scipy.integrate.quad` integrates the product of the Beta PDF and CDF over $[0, 1]$.
2. As the sample size scales (e.g. $\ge 50,000$), the Beta PDF becomes an extremely narrow spike centered around the mean conversion rate (e.g., width of $\approx 10^{-4}$).
3. Because the integrator uses standard adaptive quadrature starting with a few test points across $[0, 1]$, if none of the test points land within the peak of width $\approx 10^{-4}$, the integrator evaluates the function as $0.0$ everywhere.
4. Hence, `quad` returns `0.0` with `abserr = 0.0` without any warnings. This represents a silent numerical failure where a true probability of $1.0$ is reported as $0.0$.
5. We proved this by restricting the integration range to `[x_min, x_max]` corresponding to the non-zero probability support of both distributions ($10^{-12}$ percentile), which resolved the error and returned `0.999999999999071` (matching Monte Carlo).
6. In `normal_normal_update` and `lognormal_update`, when $N=1$, the sample variance $s^2$ is undefined (or 0) and is hardcoded to `1e-9`. The conjugate model interprets this as a known population variance of $10^{-9}$, returning a posterior variance of $10^{-9}$ for the mean, which represents absolute certainty based on a single point.
7. In `bootstrap_p2bb`, the full matrix allocation of shape `(n_samples, len(data_A))` is done in one step, creating an $O(N_{\text{samples}} \times N_{\text{data}})$ memory footprint. For large scale datasets, this exceeds common system RAM and leads to an out-of-memory error.

---

## 3. Caveats

- Interactive widgets rendering and slider behaviors were only checked statically using unit tests; real-world browser response times under rapid parameter updates were not evaluated.
- Alternative integrators or other numerical library wrappers were not investigated as the code relies exclusively on `scipy.integrate.quad`.

---

## 4. Conclusion

- The notebook is computationally correct and passes all 60 standard tests, but it contains **critical numerical, scalability, and statistical weaknesses**:
  1. **Analytical Integration Bug**: Silent quad failures return $0.0$ instead of $1.0$ for large datasets ($N \ge 50,000$), leading to inverted launch decisions.
  2. **Memory Bottleneck**: The Bootstrap function will crash with OOM errors on large datasets due to $O(N_{\text{samples}} \times N_{\text{data}})$ matrix allocation.
  3. **Overconfidence Anomaly**: Continuous updates for $N=1$ report near-zero posterior variance due to arbitrary $1e-9$ variance imputation.
- All three issues can be fully resolved with simple mitigations:
  - Integration: Restrict bounds to the distribution support using `stats.beta.ppf`.
  - Bootstrap: Implement chunk-based aggregation.
  - Continuous: Impose a constraint of $N \ge 2$ or use a conjugate Normal-Inverse-Gamma model.

---

## 5. Verification Method

- To reproduce the analytical integration failure, execute:
  ```powershell
  python -c "import scipy.integrate as integrate, scipy.stats as stats; p, _ = integrate.quad(lambda x: stats.beta.pdf(x, 52500, 447500) * stats.beta.cdf(x, 50000, 450000), 0, 1); print('P2BB:', p)"
  ```
  *Expected result (Incorrect)*: `P2BB: 2.965467710058568e-20` (should be $\approx 1.0$).
- To run the stress test runner and see the full analysis:
  ```powershell
  python tests/stress_tests.py
  ```
