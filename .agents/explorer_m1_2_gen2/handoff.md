# Handoff Report — Explorer 2 (Gen 2)

## 1. Observation
I directly observed the following implementations in `C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb`:

* **Observation 1 (Facade Dashboard):** Lines 566-578 of the notebook contain:
  ```python
  def create_dashboard():
      """
      Initializes and returns the ipywidgets dashboard container.
      """
      dropdown = widgets.Dropdown(options=["binary", "continuous"], value="binary", description="Metric:")
      alpha_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Alpha A:")
      beta_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta A:")
      alpha_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Alpha B:")
      beta_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta B:")
      
      container = widgets.VBox([dropdown, alpha_a, beta_a, alpha_b, beta_b])
      return container
  ```
  The widgets are created and placed in a container but never bound to the callback or an output widget.

* **Observation 2 (Hardcoded Data):** Lines 534-562 of the notebook contain:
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
  These values are hardcoded or generated on the fly, completely ignoring the global datasets `df_binary` and `df_continuous`.

* **Observation 3 (Global Seed Pollution):** Lines 411-413 contain:
  ```python
      np.random.seed(42)
      boot_means_A = np.mean(np.random.choice(data_A, size=(n_resamples, len(data_A)), replace=True), axis=1)
  ```
  The direct call to `np.random.seed(42)` alters the global numpy random state.

* **Observation 4 (OLS Continuous Target Bug):** Line 92 contains:
  ```python
      y_col = "converted" if "converted" in df.columns else "revenue"
  ```
  Since `df_continuous` contains both `"converted"` and `"revenue"`, this line resolves to `"converted"` instead of `"revenue"`.

* **Observation 5 (SciPy Integration Underflow):** Lines 209-217 contain:
  ```python
  def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
      p2bb, _ = integrate.quad(
          lambda x: stats.beta.pdf(x, alpha_B, beta_B) * stats.beta.cdf(x, alpha_A, beta_A),
          0, 1
      )
      return float(p2bb)
  ```
  The integration is run over the entire range `[0, 1]`, which misses narrow peaks for large sample sizes.

* **Observation 6 (Lognormal Expected Loss Explosion):** Lines 451-468 contain updates and expectation calculations without any checks for zero conversions:
  ```python
      mu_post_log_A, var_post_log_A = lognormal_update(pos_A, 0.0, 100.0)
      ...
      mean_rev_A = p_samp_A * np.exp(mu_samp_A + s2_log_A / 2.0)
  ```
  This leads to massive expected loss values when conversions are zero due to sampling from the prior.

* **Observation 7 (Bootstrap Memory Leak):** Line 412 (in `bootstrap_p2bb`) and Line 472 (in `run_continuous_analysis`) construct 2D arrays:
  ```python
  np.random.choice(data_A, size=(n_samples, len(data_A)), replace=True)
  ```
  When `n_samples` or `len(data)` is large, this results in huge allocations.

* **Observation 8 (N=1 continuous updates):** Lines 380-382 contain:
  ```python
      s2 = np.var(data, ddof=1) if n > 1 else 0.0
      if s2 == 0.0:
          s2 = 1e-9  # Handle zero-variance elegantly
  ```
  For `n=1`, `s2` is set to `1e-9`, which represents near-infinite precision from a single observation.

---

## 2. Logic Chain
1. **Facade Dashboard**: The lack of event bindings in `create_dashboard()` means the returned widgets are visually present but non-interactive. Linking them via `widgets.interactive_output` allows widgets to dynamically trigger updates.
2. **Hardcoded Data**: The hardcoded successes/trials/data inside `update_dashboard_display` override any actual user-generated datasets. Reading from `globals()` ensures that the dashboard reflects the state of the notebook's actual experiments.
3. **Global Seed Pollution**: Calling `np.random.seed(42)` globally affects subsequent random operations in the Python process. Using a local generator `np.random.default_rng(seed)` confines the seed to the function scope.
4. **OLS Continuous Target Bug**: The OLS continuous regression checks for the column `"converted"` first. If both exist, it uses `"converted"`, which is binary, causing regression on the wrong variable. Checking for `"revenue"` first fixes this behavior.
5. **SciPy Integration Underflow**: Large sample sizes yield extremely narrow Beta density peaks. Restricting the integration bounds to the union of the $10^{-5}$ and $1 - 10^{-5}$ quantiles of the two distributions keeps the integration window focused on non-zero density.
6. **Lognormal Expected Loss Explosion**: Zero conversions mean no log-revenue observations. The posterior parameters remain equal to the diffuse prior (variance of 100). Drawing from this wide normal and exponentiating results in massive expected revenue, inflating the expected loss. A check `if conv == 0` that sets expected revenue to `0.0` prevents this.
7. **Bootstrap Memory Leak**: Single large 2D allocations cause memory exhaustion. Splitting the bootstrap iterations into smaller chunks (e.g. 5000 at a time) keeps the allocation small while keeping vectorization benefits.
8. **N=1 continuous updates**: Setting $s^2 = 10^{-9}$ for $n=1$ treats a single data point as highly certain. Falling back to the prior variance `prior_var` correctly represents the uncertainty of a single draw.

---

## 3. Caveats
* **Widget Environment**: The interactive dashboard relies on `ipywidgets` and an active widget-rendering environment (like Jupyter Notebook or JupyterLab). Standard CLI executions of the notebook will not render the visual UI.
* **Prior Parameters**: In Issue 5, falling back to `[0, 1]` is limited to cases where any beta prior parameter is $\le 1.0$, which covers Haldane/Jeffreys/flat priors when no data has been observed.
* **Global Variables**: Reading `df_binary` and `df_continuous` from `globals()` requires that those cells have been successfully executed prior to rendering/interacting with the dashboard.

---

## 4. Conclusion
The implementation changes outlined in `analysis.md` address all 8 issues directly and robustly:
1. Linking dashboard sliders to `update_dashboard_display` using `widgets.interactive_output`.
2. Retrieving experimental data from `df_binary` and `df_continuous` in the global namespace.
3. Switching to local random state generator `default_rng` in `bootstrap_p2bb`.
4. Prioritizing `"revenue"` check in `fit_ols_model`.
5. Restricting SciPy integration interval to quantile-based limits `[low, high]`.
6. Handling zero conversion counts by setting lognormal expected revenues to `0.0`.
7. Chunking bootstrap resamples to prevent OOM errors.
8. Falling back to `prior_var` for $s^2$ when $N=1$.

These changes will improve statistical robustness, memory safety, and visual interactivity without breaking the existing test signatures.

---

## 5. Verification Method
1. **Unit and Integration Tests**:
   Run the pytest suite to ensure no existing tests are broken:
   `pytest -v tests/test_notebook.py`
2. **Visual Inspection**:
   Run the notebook cells in a Jupyter environment, interact with the sliders, and check that the decision text updates dynamically with the selections.
3. **Large Sample Stress Test**:
   Execute `calculate_p2bb_scipy` with large parameters (e.g., `alpha_A = 100000, beta_A = 900000`) and verify that it returns a correct float instead of `0.0` or throwing an error.
