# Handoff Report - explorer_m1_1_gen2

## 1. Observation
- Target file: `C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb`
- Verified the following structures and code locations:
  - **Facade Dashboard:** lines 566-577, static layout setup in `create_dashboard()` returning a static VBox container without any event handlers.
  - **Hardcoded Data:** lines 508-565, in `update_dashboard_display()`, manual numbers (`100, 1000` / `120, 1000`) and mock normal samples are generated on-the-fly.
  - **Global Seed Pollution:** line 411, `np.random.seed(42)` in `bootstrap_p2bb()`.
  - **OLS Continuous Target Bug:** lines 92-94, in `fit_ols_model()`, target column logic: `y_col = "converted" if "converted" in df.columns else "revenue"`.
  - **SciPy Integration Underflow:** lines 209-217, `calculate_p2bb_scipy()` integrating over `[0, 1]`. Run verified in shell via temporary test script:
    - Old implementation on $N=1,000,000$ returned underflow: `1.0110932599007432e-156` (incorrect).
    - New implementation using restricted integration intervals returned `0.9906486836360432` (correct).
  - **Lognormal Expected Loss Explosion:** lines 440-470, `run_continuous_analysis()` directly calling `lognormal_update` on positive spends without verifying if any conversions/positive spends exist.
  - **Bootstrap Memory Leak:** lines 412-413 and 472-473, arrays of size `n_samples * len(data)` are allocated at once.
  - **N=1 continuous updates:** lines 379-383, `s2` is set to `0.0` and overridden to `1e-9` when $N \le 1$.

## 2. Logic Chain
- **Facade Dashboard:** By binding the interactive elements to `update_dashboard_display` using `widgets.interactive_output`, we can route the outputs dynamically to an output widget within the returned VBox layout. This makes it interactive while preserving the API layout expectations.
- **Hardcoded Data:** Accessing the global namespace via `globals().get(...)` allows the function to use the actual `df_binary` and `df_continuous` datasets generated in the notebook.
- **Global Seed Pollution & Bootstrap Memory Leak:** A local random state via `np.random.default_rng` prevents global seed side-effects. By calculating bootstrap means in chunks that limit the maximum active elements in a 2D allocation to $1,000,000$, we keep memory footprint small (~8MB) and avoid OOM.
- **OLS Continuous Target Bug:** Prioritizing `"revenue"` check over `"converted"` in OLS target selection ensures continuous targets are handled correctly when both columns exist.
- **SciPy Integration Underflow:** The density of the beta distribution for large samples is incredibly narrow. Restricting the integration bounds to the range `[low_quantile, high_quantile]` focuses the numerical integrator on the peak, avoiding underflow.
- **Lognormal Expected Loss Explosion:** If a group has $0$ conversions, the lognormal hurdle model has no data to update the log-revenue portion. Using a guard check to immediately assign zero expected revenue and zero expected loss removes prior-driven mathematical artifacts.
- **N=1 updates:** If $N \le 1$, setting $s^2$ to `prior_var` prevents precision from artificially blowing up to $10^9$ and properly integrates the single observation with the prior.

## 3. Caveats
- The integration interval restriction relies on the quantiles of the Beta distributions. Haldane priors ($\alpha, \beta \le 1$) must fall back to $[0, 1]$ to avoid infinite density issues at endpoints.
- Global variable access via `globals()` assumes `df_binary` and `df_continuous` are defined in the notebook prior to dashboard execution.

## 4. Conclusion
All 8 bugs have been mathematically and programmatically addressed. A complete list of target code changes is provided in `analysis.md`. Implementing these patches will resolve the dashboard interactivity, OLS modeling, numerical stability, OOM risk, and edge-case issues in Bayesian A/B testing guide.

## 5. Verification Method
- Execute the Jupyter Notebook cells after applying the patches listed in `analysis.md`.
- Run E2E/Notebook validation tests to ensure layout checks are satisfied and output values match expected results.
- Verify large-sample SciPy integration by running `calculate_p2bb_scipy(100001, 900001, 101001, 899001)` and confirming it outputs `~0.99` instead of `0.0`.
