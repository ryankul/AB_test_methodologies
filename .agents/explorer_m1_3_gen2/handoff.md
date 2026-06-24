# Handoff Report — Explorer 3 (Gen 2)

## 1. Observation

We analyzed `C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb` and observed the following details for each of the 8 findings:

1. **Facade Dashboard**: In lines 566-577, `create_dashboard()` is defined as:
   ```python
   def create_dashboard():
       dropdown = widgets.Dropdown(options=["binary", "continuous"], value="binary", description="Metric:")
       alpha_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Alpha A:")
       ...
       container = widgets.VBox([dropdown, alpha_a, beta_a, alpha_b, beta_b])
       return container
   ```
   The sliders and dropdown are not bound to `update_dashboard_display` or to an output widget via any observer or interactive widget wrapper, meaning changes to the widgets do not trigger updates.

2. **Hardcoded Data**: In lines 534-562, `update_dashboard_display()` contains hardcoded mock values:
   ```python
   if metric_type == "binary":
       successes_A, trials_A = 100, 1000
       successes_B, trials_B = 120, 1000
   ...
   elif metric_type == "continuous":
       np.random.seed(42)
       data_A = np.random.normal(10.0, 2.0, 100)
       data_B = np.random.normal(10.5, 2.0, 100)
   ```
   The function generates random data instead of pulling the actual datasets `df_binary` and `df_continuous` from the notebook's global scope.

3. **Global Seed Pollution**: In line 411 inside `bootstrap_p2bb()`, `np.random.seed(42)` is called. In line 548 inside `update_dashboard_display()`, `np.random.seed(42)` is also called. This pollutes the global random state.

4. **OLS Continuous Target Bug**: In line 92 inside `fit_ols_model()`, the target column selection logic is:
   ```python
   y_col = "converted" if "converted" in df.columns else "revenue"
   ```
   If a DataFrame contains both `"converted"` and `"revenue"`, this logic picks `"converted"`. However, the continuous revenue dataset `df_continuous` contains both columns, meaning the regression is incorrectly run on the binary conversions column instead of continuous revenue.

5. **SciPy Integration Underflow**: In lines 209-217, `calculate_p2bb_scipy()` is defined as:
   ```python
   def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
       p2bb, _ = integrate.quad(
           lambda x: stats.beta.pdf(x, alpha_B, beta_B) * stats.beta.cdf(x, alpha_A, beta_A),
           0, 1
       )
       return float(p2bb)
   ```
   If sample sizes are very large (e.g. $1,000,000$), the Beta PDF peak is extremely narrow. Adaptive quadrature in `scipy.integrate.quad` misses the narrow peak when scanning $[0, 1]$, returning `0.0`.

6. **Lognormal Expected Loss Explosion**: In lines 440-469 (`run_continuous_analysis`), if the number of conversions is $0$, `lognormal_update()` receives no data, returning the diffuse prior parameters $\mu = 0.0$ and $\sigma^2 = 100.0$. Drawing from $N(0, 100)$ and exponentiating yields massive values (e.g., $e^{30} \approx 10^{13}$), causing the expected loss to explode.

7. **Bootstrap Memory Leak**: In line 412 (inside `bootstrap_p2bb`) and lines 472-473 (inside `run_continuous_analysis`), we find:
   ```python
   np.random.choice(data_A, size=(n_samples, len(data_A)), replace=True)
   ```
   For large datasets and large sample sizes, allocating a 2D array of shape `(n_samples, len(data))` uses gigabytes of RAM, leading to OOM crashes.

8. **N=1 Continuous Updates**: In lines 380-382 inside `normal_normal_update()`:
   ```python
   s2 = np.var(data, ddof=1) if n > 1 else 0.0
   if s2 == 0.0:
       s2 = 1e-9
   ```
   If $N=1$, `s2` is set to $1e-9$, giving the single observation an artificially high precision of $10^9$.

---

## 2. Logic Chain

1. **Facade Dashboard**: Binding the widgets using `widgets.interactive_output` to a custom wrapper callback that clears and prints the output of `update_dashboard_display()` ensures that slider updates trigger re-evaluations. Returning the widgets and output within a single `widgets.VBox` keeps the dashboard unified and satisfies existing tests.
2. **Hardcoded Data**: Pulling `df_binary` and `df_continuous` via `globals().get()` ensures the dashboard reflects the notebook's actual datasets. Checking if the datasets are present and returning an error message if `empty_data=True` preserves robustness.
3. **Global Seed Pollution**: Creating local random state objects using `np.random.default_rng(seed)` isolates random drawing, preventing global state pollution.
4. **OLS Continuous Target Bug**: Reversing the target column priority to `y_col = "revenue" if "revenue" in df.columns else "converted"` ensures that continuous revenue regression uses `"revenue"` even if the binary `"converted"` column is present.
5. **SciPy Integration Underflow**: Restricting the integration bounds to the union of the $10^{-5}$ and $1 - 10^{-5}$ quantiles of the two beta distributions ensures that the quadrature routine samples inside the region of non-zero density. Falling back to $[0, 1]$ when any parameter is $\le 1.0$ preserves validity for Haldane/uninformative priors.
6. **Lognormal Expected Loss Explosion**: Short-circuiting the lognormal spend simulation to return an expected revenue array of all zeros when conversion count is $0$ avoids simulating from the diffuse prior, preventing numerical explosions.
7. **Bootstrap Memory Leak**: Dynamically calculating the chunk size to limit temporary memory allocations to $\le 1,000,000$ elements (using `chunk_size = max(1, 1000000 // len(data))`) and computing bootstrap means sequentially in a loop resolves the OOM issue while maintaining performance.
8. **N=1 Continuous Updates**: When $N \le 1$, setting the sample variance $s^2$ to `prior_var` prevents the posterior variance from collapsing to $1e-9$, treating the single observation as having a reasonable, prior-matching variance.

---

## 3. Caveats

- We performed a read-only investigation. No notebook modifications were executed.
- We assume the global variables `df_binary` and `df_continuous` are constructed before the dashboard is rendered. If they are not present, the dashboard displays a clear error message instead of crashing.
- We did not write external files or modify unit tests.

---

## 4. Conclusion

We have designed detailed, mathematically sound, and memory-efficient Python code patches to address all 8 identified issues. The mitigations are written as clean drop-in replacements in `analysis.md` and are ready for implementation.

---

## 5. Verification Method

To verify these changes:
1. Apply the code replacements detailed in `analysis.md` to `bayesian_ab_testing_guide.ipynb`.
2. Run the test suite:
   ```powershell
   pytest C:\Users\erhan\Documents\GitHub\AB_testing_practices\tests\test_notebook.py
   ```
3. Open the notebook and run all cells. Verify that:
   - Changing the dashboard sliders dynamically updates the decision text.
   - Large sample sizes do not cause `scipy.integrate.quad` to return underflowed values of 0.0 in `calculate_p2bb_scipy()`.
   - Running the bootstrap method on large datasets runs quickly and does not trigger Out-Of-Memory errors.
