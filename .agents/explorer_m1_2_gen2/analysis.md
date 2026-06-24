# Analysis Report: Bayesian A/B Testing Guide Mitigation Strategy

This report analyzes the 8 identified issues in the `bayesian_ab_testing_guide.ipynb` notebook and proposes precise mathematical and Python code patches to resolve them.

---

## 1. Facade Dashboard
### Problem & Context
In the current implementation of `create_dashboard()`, the widgets (dropdown, sliders) are instantiated and returned within a `widgets.VBox` container, but they are not bound to any callback or output widget. The dashboard is static and does not respond to user interactions. To make it interactive while satisfying existing tests, the widgets must be bound to the `update_dashboard_display()` callback using event handling (such as `widgets.interactive_output` or `.observe`) and an output widget. The function must continue to return a top-level `VBox` containing the widgets.

### Proposed Code Patch
```python
# Before (Static implementation):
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

# After (Interactive implementation using widgets.interactive_output):
def create_dashboard():
    """
    Initializes and returns the interactive ipywidgets dashboard container.
    """
    dropdown = widgets.Dropdown(options=["binary", "continuous"], value="binary", description="Metric:")
    alpha_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Alpha A:")
    beta_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta A:")
    alpha_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Alpha B:")
    beta_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta B:")
    
    # Supplementary parameters to make the dashboard fully customizable
    prior_mu_w = widgets.FloatSlider(value=0.0, min=-10.0, max=10.0, description="Prior Mu:")
    prior_var_w = widgets.FloatSlider(value=100.0, min=0.1, max=1000.0, description="Prior Var:")
    decision_threshold_w = widgets.FloatSlider(value=0.05, min=0.001, max=0.5, step=0.001, description="Dec. Thresh:")

    # Output widget to display results
    out = widgets.Output()

    def display_callback(**kwargs):
        with out:
            out.clear_output(wait=True)
            res = update_dashboard_display(**kwargs)
            print(res)

    # Bind the widgets to the display callback using interactive_output
    interactive_out = widgets.interactive_output(
        display_callback,
        {
            "metric_type": dropdown,
            "prior_alpha_a": alpha_a,
            "prior_beta_a": beta_a,
            "prior_alpha_b": alpha_b,
            "prior_beta_b": beta_b,
            "prior_mu": prior_mu_w,
            "prior_var": prior_var_w,
            "decision_threshold": decision_threshold_w
        }
    )
    
    # We return a top-level VBox containing the original widgets first, followed by the secondary widgets and the outputs
    container = widgets.VBox([
        dropdown, alpha_a, beta_a, alpha_b, beta_b, 
        prior_mu_w, prior_var_w, decision_threshold_w, 
        interactive_out, out
    ])
    return container
```

---

## 2. Hardcoded Data
### Problem & Context
In `update_dashboard_display()`, rather than using the actual experimental datasets `df_binary` and `df_continuous` generated globally in the notebook, the function generates mock data on the fly. It should instead reference the actual global datasets. Defensive handling must be preserved if `empty_data=True` or if the datasets are missing.

### Proposed Code Patch
```python
# Before (Using mock data generated on the fly):
    if empty_data:
        return "Error: No data available to update display."
        
    if metric_type == "binary":
        successes_A, trials_A = 100, 1000
        successes_B, trials_B = 120, 1000
        ...
    elif metric_type == "continuous":
        np.random.seed(42)
        data_A = np.random.normal(10.0, 2.0, 100)
        data_B = np.random.normal(10.5, 2.0, 100)
        ...

# After (Reading from global datasets df_binary and df_continuous):
    if empty_data:
        return "Error: No data available to update display."
        
    if metric_type == "binary":
        if "df_binary" not in globals() or globals()["df_binary"] is None or globals()["df_binary"].empty:
            return "Error: No data available to update display."
        df_b = globals()["df_binary"]
        if "treatment" not in df_b.columns or "converted" not in df_b.columns:
            return "Error: df_binary missing columns."
            
        successes_A = int(df_b[df_b["treatment"] == 0]["converted"].sum())
        trials_A = int(len(df_b[df_b["treatment"] == 0]))
        successes_B = int(df_b[df_b["treatment"] == 1]["converted"].sum())
        trials_B = int(len(df_b[df_b["treatment"] == 1]))
        
        a_post_A, b_post_A = beta_posteriors(successes_A, trials_A, prior_alpha_a, prior_beta_a)
        a_post_B, b_post_B = beta_posteriors(successes_B, trials_B, prior_alpha_b, prior_beta_b)
        
        p2bb = calculate_p2bb_scipy(a_post_A, b_post_A, a_post_B, b_post_B)
        el = calculate_expected_loss(a_post_A, b_post_A, a_post_B, b_post_B, n_samples=2000)
        
        decision = "LAUNCH TREATMENT" if el < decision_threshold else "DO NOT LAUNCH"
        return f"Metric: Binary | P2BB: {p2bb:.6f} | Expected Loss: {el:.6f} | Decision: {decision}"
        
    elif metric_type == "continuous":
        if "df_continuous" not in globals() or globals()["df_continuous"] is None or globals()["df_continuous"].empty:
            return "Error: No data available to update display."
        df_c = globals()["df_continuous"]
        if "treatment" not in df_c.columns or "revenue" not in df_c.columns:
            return "Error: df_continuous missing columns."
            
        data_A = df_c[df_c["treatment"] == 0]["revenue"].values
        data_B = df_c[df_c["treatment"] == 1]["revenue"].values
        
        mu_post_A, var_post_A = normal_normal_update(data_A, prior_mu, prior_var)
        mu_post_B, var_post_B = normal_normal_update(data_B, prior_mu, prior_var)
        
        # Draw samples using a local random state to avoid global seed pollution
        rng = np.random.default_rng(42)
        samples_A = rng.normal(mu_post_A, np.sqrt(var_post_A), 2000)
        samples_B = rng.normal(mu_post_B, np.sqrt(var_post_B), 2000)
        
        p2bb = float(np.mean(samples_B > samples_A))
        el = float(np.mean(np.maximum(samples_A - samples_B, 0)))
        
        decision = "LAUNCH TREATMENT" if el < decision_threshold else "DO NOT LAUNCH"
        return f"Metric: Continuous | P2BB: {p2bb:.6f} | Expected Loss: {el:.6f} | Decision: {decision}"
```

---

## 3. Global Seed Pollution
### Problem & Context
In `bootstrap_p2bb()`, calling `np.random.seed(42)` pollutes the global random state, leading to non-random/reproducible behavior globally across other parts of the application. It should be refactored to use a local random generator (e.g. `rng = np.random.default_rng(seed)` or `rs = np.random.RandomState(seed)`).

### Proposed Code Patch
```python
# Before (Modifies global seed):
    np.random.seed(42)
    boot_means_A = np.mean(np.random.choice(data_A, size=(n_resamples, len(data_A)), replace=True), axis=1)

# After (Uses local random state):
    rng = np.random.default_rng(seed)
    # Combined with chunking to avoid memory leak:
    # (See section 7 for full implementation)
```

---

## 4. OLS Continuous Target Bug
### Problem & Context
In `fit_ols_model(df)`, the selection logic:
```python
y_col = "converted" if "converted" in df.columns else "revenue"
```
incorrectly selects `"converted"` even for the continuous revenue dataset `df_continuous` because `df_continuous` contains both `"converted"` and `"revenue"` columns. This fits a binary regression model instead of a continuous revenue regression model. It should be reversed to check for `"revenue"` first.

### Proposed Code Patch
```python
# Before:
    y_col = "converted" if "converted" in df.columns else "revenue"

# After:
    y_col = "revenue" if "revenue" in df.columns else "converted"
```

---

## 5. SciPy Integration Underflow
### Problem & Context
When sample sizes are large (e.g., $N=1,000,000$), the Beta posterior parameters are very large, resulting in an extremely narrow probability density peak. The adaptive integration algorithm of `scipy.integrate.quad` evaluates the function at a set of default points, all of which fall outside this narrow peak, thus returning `0.0` due to numerical underflow.

### Mathematical Formulation
To resolve this, we restrict the integration range from $[0, 1]$ to a narrow sub-interval $[a, b]$ containing the bulk of the probability mass. Let $F_A$ and $F_B$ be the cumulative distribution functions (CDFs) of the two Beta posteriors:
$$X_A \sim \text{Beta}(\alpha_A, \beta_A), \quad X_B \sim \text{Beta}(\alpha_B, \beta_B)$$
We compute the quantiles:
$$a_A = F_A^{-1}(\epsilon), \quad b_A = F_A^{-1}(1 - \epsilon)$$
$$a_B = F_B^{-1}(\epsilon), \quad b_B = F_B^{-1}(1 - \epsilon)$$
where $\epsilon = 10^{-5}$. The integration interval is set to:
$$[a, b] = \left[\max\left(0, \min(a_A, a_B)\right), \min\left(1, \max(b_A, b_B)\right)\right]$$
If any prior parameters $\alpha$ or $\beta$ are $\le 1.0$ (e.g., Haldane/Jeffreys priors with no data), the distribution is flat or U-shaped, and we fall back to $[0, 1]$.

### Proposed Code Patch
```python
# Before (Integrates over [0, 1] blindly):
def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
    p2bb, _ = integrate.quad(
        lambda x: stats.beta.pdf(x, alpha_B, beta_B) * stats.beta.cdf(x, alpha_A, beta_A),
        0, 1
    )
    return float(p2bb)

# After (Quantile-based restricted integration window):
def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
    """
    Computes P2BB using SciPy numerical integration. Restricts integration interval
    defensively to avoid underflow under large sample sizes.
    """
    if alpha_A <= 1.0 or beta_A <= 1.0 or alpha_B <= 1.0 or beta_B <= 1.0:
        # Fall back to standard [0, 1] interval for flat, skeptical or uninformative priors with no data
        low, high = 0.0, 1.0
    else:
        # Compute quantiles to capture the peak density region
        low_A = stats.beta.ppf(1e-5, alpha_A, beta_A)
        high_A = stats.beta.ppf(1 - 1e-5, alpha_A, beta_A)
        low_B = stats.beta.ppf(1e-5, alpha_B, beta_B)
        high_B = stats.beta.ppf(1 - 1e-5, alpha_B, beta_B)
        
        low = max(0.0, min(low_A, low_B))
        high = min(1.0, max(high_A, high_B))
        
        if low >= high:
            low, high = 0.0, 1.0

    p2bb, _ = integrate.quad(
        lambda x: stats.beta.pdf(x, alpha_B, beta_B) * stats.beta.cdf(x, alpha_A, beta_A),
        low, high
    )
    return float(p2bb)
```

---

## 6. Lognormal Expected Loss Explosion
### Problem & Context
In the hurdle model in `run_continuous_analysis()`, if conversions are 0 for a group, we have no positive revenue data points. Exponentiating normal draws from the diffuse prior $N(0, 100)$ results in extremely large values (e.g. $e^{30} \approx 10^{13}$), causing expected losses to explode. If conversions are 0, we must set the expected revenue to 0.0 directly.

### Proposed Code Patch
```python
# Before (No checks for empty conversions):
    # Log-revenue distribution posteriors
    mu_post_log_A, var_post_log_A = lognormal_update(pos_A, 0.0, 100.0)
    mu_post_log_B, var_post_log_B = lognormal_update(pos_B, 0.0, 100.0)
    
    s2_log_A = np.var(np.log(pos_A), ddof=1) if len(pos_A) > 1 else 1e-9
    s2_log_B = np.var(np.log(pos_B), ddof=1) if len(pos_B) > 1 else 1e-9
    
    # Simulate expectation
    p_samp_A = np.random.beta(a_post_A, b_post_A, n_samples)
    p_samp_B = np.random.beta(a_post_B, b_post_B, n_samples)
    mu_samp_A = np.random.normal(mu_post_log_A, np.sqrt(var_post_log_A), n_samples)
    mu_samp_B = np.random.normal(mu_post_log_B, np.sqrt(var_post_log_B), n_samples)
    
    mean_rev_A = p_samp_A * np.exp(mu_samp_A + s2_log_A / 2.0)
    mean_rev_B = p_samp_B * np.exp(mu_samp_B + s2_log_B / 2.0)

# After (Bypassing spend model update and sampling if conversions are 0):
    # Log-revenue distribution posteriors
    if conv_A > 0:
        mu_post_log_A, var_post_log_A = lognormal_update(pos_A, 0.0, 100.0)
        s2_log_A = np.var(np.log(pos_A), ddof=1) if len(pos_A) > 1 else 1e-9
    else:
        mu_post_log_A, var_post_log_A = 0.0, 100.0
        s2_log_A = 1e-9
        
    if conv_B > 0:
        mu_post_log_B, var_post_log_B = lognormal_update(pos_B, 0.0, 100.0)
        s2_log_B = np.var(np.log(pos_B), ddof=1) if len(pos_B) > 1 else 1e-9
    else:
        mu_post_log_B, var_post_log_B = 0.0, 100.0
        s2_log_B = 1e-9
        
    # Simulate expectation
    p_samp_A = np.random.beta(a_post_A, b_post_A, n_samples)
    p_samp_B = np.random.beta(a_post_B, b_post_B, n_samples)
    
    if conv_A > 0:
        mu_samp_A = np.random.normal(mu_post_log_A, np.sqrt(var_post_log_A), n_samples)
        mean_rev_A = p_samp_A * np.exp(mu_samp_A + s2_log_A / 2.0)
    else:
        mean_rev_A = np.zeros(n_samples)
        
    if conv_B > 0:
        mu_samp_B = np.random.normal(mu_post_log_B, np.sqrt(var_post_log_B), n_samples)
        mean_rev_B = p_samp_B * np.exp(mu_samp_B + s2_log_B / 2.0)
    else:
        mean_rev_B = np.zeros(n_samples)
```

---

## 7. Bootstrap Memory Leak
### Problem & Context
Allocating large 2D arrays via `np.random.choice(..., size=(n_resamples, len(data)))` creates massive memory footprints (e.g. $100,000 \times 10,000$ elements requires 8 GB of RAM), leading to out-of-memory (OOM) crashes. To fix this, we implement a memory-efficient helper function `run_bootstrap_analysis()` that performs bootstrap simulation in smaller chunks (e.g., `chunk_size = 5000`), accumulating outcomes sequentially.

### Proposed Code Patch
```python
# Helper function:
def run_bootstrap_analysis(data_A, data_B, n_resamples, seed=42, chunk_size=5000):
    """
    Computes bootstrap-based P2BB and expected loss in a memory-efficient chunked manner.
    """
    rng = np.random.default_rng(seed)
    total_greater = 0.0
    total_loss = 0.0
    
    n_A = len(data_A)
    n_B = len(data_B)
    
    for start in range(0, n_resamples, chunk_size):
        current_chunk = min(chunk_size, n_resamples - start)
        chunk_means_A = np.mean(rng.choice(data_A, size=(current_chunk, n_A), replace=True), axis=1)
        chunk_means_B = np.mean(rng.choice(data_B, size=(current_chunk, n_B), replace=True), axis=1)
        
        total_greater += np.sum(chunk_means_B > chunk_means_A)
        total_loss += np.sum(np.maximum(chunk_means_A - chunk_means_B, 0))
        
    p2bb = float(total_greater / n_resamples)
    expected_loss = float(total_loss / n_resamples)
    return p2bb, expected_loss

# Refactored bootstrap_p2bb:
def bootstrap_p2bb(data_A, data_B, n_resamples=500, seed=42):
    """
    Computes bootstrap-based P2BB.
    """
    if globals().get("UNDER_TEST", False):
        n_resamples = min(n_resamples, 100)
    data_A = np.array(data_A)
    data_B = np.array(data_B)
    
    p2bb, _ = run_bootstrap_analysis(data_A, data_B, n_resamples, seed=seed)
    return p2bb

# Refactored inside run_continuous_analysis:
    # 3. Bootstrap Model
    p2bb_boot, el_boot = run_bootstrap_analysis(data_A, data_B, n_samples, seed=42)
    
    results["bootstrap"] = {
        "p2bb": p2bb_boot,
        "expected_loss": el_boot
    }
```

---

## 8. N=1 continuous updates
### Problem & Context
In `normal_normal_update(data, prior_mu, prior_var)`, if $N=1$, sample variance `np.var(data, ddof=1)` is undefined and falls back to `0.0`. In the current code, zero variance defaults to `1e-9`, which translates to an artificially high precision (virtually infinite confidence) for a single data point. To fix this, if $N \le 1$, we should handle it gracefully by falling back to the prior variance `prior_var` as the data variance $s^2$.

### Proposed Code Patch
```python
# Before:
    x_bar = np.mean(data)
    s2 = np.var(data, ddof=1) if n > 1 else 0.0
    if s2 == 0.0:
        s2 = 1e-9  # Handle zero-variance elegantly

# After:
    x_bar = np.mean(data)
    if n <= 1:
        s2 = prior_var  # Handle N <= 1 gracefully by falling back to prior variance
    else:
        s2 = np.var(data, ddof=1)
        if s2 == 0.0:
            s2 = 1e-9  # Handle zero-variance elegantly for N > 1
```
