# Analysis Report: Issue Mitigations for Bayesian A/B Testing Notebook

This report outlines the precise mathematical and programming patches designed to address the 8 issues identified in `bayesian_ab_testing_guide.ipynb`.

---

## 1. Facade Dashboard
### Problem Description
The `create_dashboard()` function instantiates `ipywidgets` (dropdown, sliders) but returns a static UI container. The widgets do not call any update callbacks when their state changes, meaning the dashboard is non-functional and unresponsive.

### Mitigation Design
Use `widgets.interactive_output` to bind the values of the interactive widgets to the `update_dashboard_display` callback. The output of the callback is printed/rendered inside an `Output` widget, which is then returned as part of a top-level `VBox` layout to satisfy existing testing checks.

### Code Patch
**Location:** Cell `47b156da` (lines 566-577)

**Before:**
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

**After:**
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
    
    out = widgets.interactive_output(
        lambda metric_type, prior_alpha_a, prior_beta_a, prior_alpha_b, prior_beta_b: 
            print(update_dashboard_display(
                metric_type=metric_type,
                prior_alpha_a=prior_alpha_a,
                prior_beta_a=prior_beta_a,
                prior_alpha_b=prior_alpha_b,
                prior_beta_b=prior_beta_b
            )),
        {
            "metric_type": dropdown,
            "prior_alpha_a": alpha_a,
            "prior_beta_a": beta_a,
            "prior_alpha_b": alpha_b,
            "prior_beta_b": beta_b
        }
    )
    
    container = widgets.VBox([dropdown, alpha_a, beta_a, alpha_b, beta_b, out])
    return container
```

---

## 2. Hardcoded Data
### Problem Description
In `update_dashboard_display()`, rather than computing metrics on the global variables `df_binary` and `df_continuous` containing the actual experimental data, the code contains hardcoded inputs (e.g. `successes_A, trials_A = 100, 1000` for binary and simulated arrays via `np.random.normal(...)` on the fly for continuous).

### Mitigation Design
Query the global Python context (`globals()`) for `df_binary` and `df_continuous`. Read and aggregate metrics from these active datasets. Keep defensive checks to return an error string if datasets are empty or `empty_data=True`.

### Code Patch
**Location:** Cell `47b156da` (lines 508-565)

**Before:**
```python
def update_dashboard_display(
    metric_type="binary",
    prior_alpha_a=1.0, prior_beta_a=1.0,
    prior_alpha_b=1.0, prior_beta_b=1.0,
    prior_mu=0.0, prior_var=100.0,
    decision_threshold=0.05,
    empty_data=False,
    **kwargs
):
    ...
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
```

**After:**
```python
def update_dashboard_display(
    metric_type="binary",
    prior_alpha_a=1.0, prior_beta_a=1.0,
    prior_alpha_b=1.0, prior_beta_b=1.0,
    prior_mu=0.0, prior_var=100.0,
    decision_threshold=0.05,
    empty_data=False,
    **kwargs
):
    try:
        prior_alpha_a = float(prior_alpha_a)
        prior_beta_a = float(prior_beta_a)
        prior_alpha_b = float(prior_alpha_b)
        prior_beta_b = float(prior_beta_b)
        prior_mu = float(prior_mu)
        prior_var = float(prior_var)
        decision_threshold = float(decision_threshold)
    except (ValueError, TypeError) as e:
        raise ValueError("Invalid non-numeric input parameter.") from e

    df_bin = globals().get("df_binary", None)
    df_cont = globals().get("df_continuous", None)

    if empty_data or df_bin is None or df_cont is None:
        return "Error: No data available to update display."
        
    if metric_type == "binary":
        if df_bin.empty:
            return "Error: No data available to update display."
        successes_A = int(df_bin[df_bin["treatment"] == 0]["converted"].sum())
        trials_A = int((df_bin["treatment"] == 0).sum())
        successes_B = int(df_bin[df_bin["treatment"] == 1]["converted"].sum())
        trials_B = int((df_bin["treatment"] == 1).sum())
        
        a_post_A, b_post_A = beta_posteriors(successes_A, trials_A, prior_alpha_a, prior_beta_a)
        a_post_B, b_post_B = beta_posteriors(successes_B, trials_B, prior_alpha_b, prior_beta_b)
        
        p2bb = calculate_p2bb_scipy(a_post_A, b_post_A, a_post_B, b_post_B)
        el = calculate_expected_loss(a_post_A, b_post_A, a_post_B, b_post_B, n_samples=2000)
        
        decision = "LAUNCH TREATMENT" if el < decision_threshold else "DO NOT LAUNCH"
        return f"Metric: Binary | P2BB: {p2bb:.6f} | Expected Loss: {el:.6f} | Decision: {decision}"
        
    elif metric_type == "continuous":
        if df_cont.empty:
            return "Error: No data available to update display."
        data_A = df_cont[df_cont["treatment"] == 0]["revenue"].values
        data_B = df_cont[df_cont["treatment"] == 1]["revenue"].values
        
        mu_post_A, var_post_A = normal_normal_update(data_A, prior_mu, prior_var)
        mu_post_B, var_post_B = normal_normal_update(data_B, prior_mu, prior_var)
        
        rng = np.random.default_rng(42)
        samples_A = rng.normal(mu_post_A, np.sqrt(var_post_A), 2000)
        samples_B = rng.normal(mu_post_B, np.sqrt(var_post_B), 2000)
        
        p2bb = float(np.mean(samples_B > samples_A))
        el = float(np.mean(np.maximum(samples_A - samples_B, 0)))
        
        decision = "LAUNCH TREATMENT" if el < decision_threshold else "DO NOT LAUNCH"
        return f"Metric: Continuous | P2BB: {p2bb:.6f} | Expected Loss: {el:.6f} | Decision: {decision}"
    else:
        raise ValueError("Invalid metric_type selection.")
```

---

## 3. Global Seed Pollution
### Problem Description
The bootstrap functions call `np.random.seed(42)`, modifying the global NumPy random state. This pollutes the global random state for any cells executed subsequently in the notebook and breaks experimental rigor.

### Mitigation Design
Instantiate local random generators using `rng = np.random.default_rng(seed)`. Draw all choices and samples from this generator object.

### Code Patch
Implemented as part of Issue 7's clean implementation below to optimize memory.

---

## 4. OLS Continuous Target Bug
### Problem Description
In `fit_ols_model(df)`, the selection logic checks if `"converted"` is in the column index and uses it, even if the dataframe contains both `"converted"` and `"revenue"`. Because `df_continuous` contains both columns, OLS runs incorrectly on the binary conversion target instead of the continuous revenue metric.

### Mitigation Design
Invert the selection order to check for `"revenue"` first.

### Code Patch
**Location:** Cell `f173de78` (lines 92-94)

**Before:**
```python
    y_col = "converted" if "converted" in df.columns else "revenue"
```

**After:**
```python
    y_col = "revenue" if "revenue" in df.columns else "converted"
```

---

## 5. SciPy Integration Underflow
### Problem Description
When sample sizes are very large (e.g., $N=1,000,000$), the Beta PDF peak becomes extremely narrow and concentrated. When integrating over $[0, 1]$, SciPy's `integrate.quad` does not evaluate enough points within this narrow peak, missing the density entirely and returning `0.0`.

### Mitigation Design
Calculate the `0.00001` and `0.99999` quantiles for both beta distributions, and use the union of these intervals (clipped to $[0, 1]$) as the integration range. This forces `scipy.integrate.quad` to only sample within the peak region. Add a defensive fallback to $[0, 1]$ for edge cases where $\alpha$ or $\beta \le 1$ (such as when there is no data or when using Haldane priors).

### Code Patch
**Location:** Cell `e10a90ac` (lines 209-217)

**Before:**
```python
def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
    """
    Computes P2BB using SciPy numerical integration.
    """
    p2bb, _ = integrate.quad(
        lambda x: stats.beta.pdf(x, alpha_B, beta_B) * stats.beta.cdf(x, alpha_A, beta_A),
        0, 1
    )
    return float(p2bb)
```

**After:**
```python
def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
    """
    Computes P2BB using SciPy numerical integration.
    """
    low, high = 0.0, 1.0
    if alpha_A > 1 and beta_A > 1 and alpha_B > 1 and beta_B > 1:
        try:
            low_A = stats.beta.ppf(1e-5, alpha_A, beta_A)
            high_A = stats.beta.ppf(1.0 - 1e-5, alpha_A, beta_A)
            low_B = stats.beta.ppf(1e-5, alpha_B, beta_B)
            high_B = stats.beta.ppf(1.0 - 1e-5, alpha_B, beta_B)
            low = max(0.0, min(low_A, low_B))
            high = min(1.0, max(high_A, high_B))
        except Exception:
            low, high = 0.0, 1.0

    p2bb, _ = integrate.quad(
        lambda x: stats.beta.pdf(x, alpha_B, beta_B) * stats.beta.cdf(x, alpha_A, beta_A),
        low, high
    )
    return float(p2bb)
```

---

## 6. Lognormal Expected Loss Explosion
### Problem Description
In `run_continuous_analysis()`, if conversions are 0, we have an empty dataset for positive spend. When updating the log-normal parameters, we get the diffuse prior parameters ($\mu_0 = 0, \sigma_0^2 = 100$). Exponentiating normal draws from $N(0, 100)$ generates extreme values (e.g. $e^{30} \approx 10^{13}$) which result in huge expected revenues and astronomical expected losses, even though there were no conversions.

### Mitigation Design
Add defensive checks in `run_continuous_analysis()` to see if conversions are 0 for a group. If so, directly assign `mean_rev` as an array of zeros.

### Code Patch
**Location:** Cell `71db50a3` (lines 440-470)

**Before:**
```python
    # 2. Log-Normal Hurdle Model
    pos_A = data_A[data_A > 0]
    pos_B = data_B[data_B > 0]
    
    # Conversion probability posteriors
    conv_A, trials_A = len(pos_A), len(data_A)
    conv_B, trials_B = len(pos_B), len(data_B)
    a_post_A, b_post_A = beta_posteriors(conv_A, trials_A, 1.0, 1.0)
    a_post_B, b_post_B = beta_posteriors(conv_B, trials_B, 1.0, 1.0)
    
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
    
    results["lognormal"] = {
        "p2bb": float(np.mean(mean_rev_B > mean_rev_A)),
        "expected_loss": float(np.mean(np.maximum(mean_rev_A - mean_rev_B, 0)))
    }
```

**After:**
```python
    # 2. Log-Normal Hurdle Model
    pos_A = data_A[data_A > 0]
    pos_B = data_B[data_B > 0]
    
    # Group A spend simulation
    if len(pos_A) == 0:
        mean_rev_A = np.zeros(n_samples)
    else:
        conv_A, trials_A = len(pos_A), len(data_A)
        a_post_A, b_post_A = beta_posteriors(conv_A, trials_A, 1.0, 1.0)
        mu_post_log_A, var_post_log_A = lognormal_update(pos_A, 0.0, 100.0)
        s2_log_A = np.var(np.log(pos_A), ddof=1) if len(pos_A) > 1 else 1e-9
        
        p_samp_A = np.random.beta(a_post_A, b_post_A, n_samples)
        mu_samp_A = np.random.normal(mu_post_log_A, np.sqrt(var_post_log_A), n_samples)
        mean_rev_A = p_samp_A * np.exp(mu_samp_A + s2_log_A / 2.0)
        
    # Group B spend simulation
    if len(pos_B) == 0:
        mean_rev_B = np.zeros(n_samples)
    else:
        conv_B, trials_B = len(pos_B), len(data_B)
        a_post_B, b_post_B = beta_posteriors(conv_B, trials_B, 1.0, 1.0)
        mu_post_log_B, var_post_log_B = lognormal_update(pos_B, 0.0, 100.0)
        s2_log_B = np.var(np.log(pos_B), ddof=1) if len(pos_B) > 1 else 1e-9
        
        p_samp_B = np.random.beta(a_post_B, b_post_B, n_samples)
        mu_samp_B = np.random.normal(mu_post_log_B, np.sqrt(var_post_log_B), n_samples)
        mean_rev_B = p_samp_B * np.exp(mu_samp_B + s2_log_B / 2.0)
        
    results["lognormal"] = {
        "p2bb": float(np.mean(mean_rev_B > mean_rev_A)),
        "expected_loss": float(np.mean(np.maximum(mean_rev_A - mean_rev_B, 0)))
    }
```

---

## 7. Bootstrap Memory Leak
### Problem Description
The call `np.random.choice(data, size=(n_resamples, len(data)), replace=True)` allocates a full 2D array. For large datasets (e.g. $N=1,000,000$ and $100,000$ samples), the 2D array contains $10^{11}$ elements which leads to out-of-memory errors.

### Mitigation Design
Implement chunked bootstrap evaluation. Dynamically determine the maximum `chunk_size` such that the size of any single 2D array allocation does not exceed $1,000,000$ elements (approx. 8MB). Loop over chunks sequentially to compute sample means. Use a local `np.random.default_rng(seed)` generator for both memory and seed safety.

### Code Patch
**Location:** Cell `71db50a3` (lines 402-414 and lines 472-478)

**Before `bootstrap_p2bb`:**
```python
def bootstrap_p2bb(data_A, data_B, n_resamples=500):
    """
    Computes bootstrap-based P2BB.
    """
    if globals().get("UNDER_TEST", False):
        n_resamples = min(n_resamples, 100)
    data_A = np.array(data_A)
    data_B = np.array(data_B)
    
    np.random.seed(42)
    boot_means_A = np.mean(np.random.choice(data_A, size=(n_resamples, len(data_A)), replace=True), axis=1)
    boot_means_B = np.mean(np.random.choice(data_B, size=(n_resamples, len(data_B)), replace=True), axis=1)
    return float(np.mean(boot_means_B > boot_means_A))
```

**After `bootstrap_p2bb`:**
```python
def bootstrap_p2bb(data_A, data_B, n_resamples=500, seed=42):
    """
    Computes bootstrap-based P2BB.
    """
    if globals().get("UNDER_TEST", False):
        n_resamples = min(n_resamples, 100)
    data_A = np.array(data_A)
    data_B = np.array(data_B)
    
    rng = np.random.default_rng(seed)
    
    def get_boot_means(data, resamples):
        n = len(data)
        if n == 0:
            return np.zeros(resamples)
        chunk_size = max(1, 1000000 // n)
        means = np.empty(resamples)
        for i in range(0, resamples, chunk_size):
            curr_chunk = min(chunk_size, resamples - i)
            means[i:i+curr_chunk] = np.mean(rng.choice(data, size=(curr_chunk, n), replace=True), axis=1)
        return means
        
    boot_means_A = get_boot_means(data_A, n_resamples)
    boot_means_B = get_boot_means(data_B, n_resamples)
    return float(np.mean(boot_means_B > boot_means_A))
```

**Before `run_continuous_analysis` (Bootstrap part):**
```python
    # 3. Bootstrap Model
    boot_means_A = np.mean(np.random.choice(data_A, size=(n_samples, len(data_A)), replace=True), axis=1)
    boot_means_B = np.mean(np.random.choice(data_B, size=(n_samples, len(data_B)), replace=True), axis=1)
    
    results["bootstrap"] = {
        "p2bb": float(np.mean(boot_means_B > boot_means_A)),
        "expected_loss": float(np.mean(np.maximum(boot_means_A - boot_means_B, 0)))
    }
```

**After `run_continuous_analysis` (Bootstrap part):**
```python
    # 3. Bootstrap Model
    rng = np.random.default_rng(42)
    def get_boot_means(data, resamples):
        n = len(data)
        if n == 0:
            return np.zeros(resamples)
        chunk_size = max(1, 1000000 // n)
        means = np.empty(resamples)
        for i in range(0, resamples, chunk_size):
            curr_chunk = min(chunk_size, resamples - i)
            means[i:i+curr_chunk] = np.mean(rng.choice(data, size=(curr_chunk, n), replace=True), axis=1)
        return means

    boot_means_A = get_boot_means(data_A, n_samples)
    boot_means_B = get_boot_means(data_B, n_samples)
    
    results["bootstrap"] = {
        "p2bb": float(np.mean(boot_means_B > boot_means_A)),
        "expected_loss": float(np.mean(np.maximum(boot_means_A - boot_means_B, 0)))
    }
```

---

## 8. N=1 continuous updates
### Problem Description
In `normal_normal_update(data, prior_mu, prior_var)`, if $N \le 1$, the sample variance $s^2$ is set to $0.0$ and then overridden to $10^{-9}$. This makes the data precision parameter $\text{prec\_data} = 10^9$ which collapses the posterior variance to $\approx 10^{-9}$ and pulls the posterior mean exactly to the single data point. This erroneously claims absolute certainty on a single user's observation.

### Mitigation Design
If $N \le 1$, set $s^2$ to `prior_var` (representing the prior estimate of the population variance). Under standard conjugate updates, this updates the precision gracefully to $\sigma_0^2 / 2$ for $N=1$.

### Code Patch
**Location:** Cell `71db50a3` (lines 379-383)

**Before:**
```python
    x_bar = np.mean(data)
    s2 = np.var(data, ddof=1) if n > 1 else 0.0
    if s2 == 0.0:
        s2 = 1e-9  # Handle zero-variance elegantly
```

**After:**
```python
    x_bar = np.mean(data)
    if n > 1:
        s2 = np.var(data, ddof=1)
        if s2 == 0.0:
            s2 = 1e-9  # Handle zero-variance elegantly
    else:
        s2 = prior_var  # Handle N <= 1 gracefully by using prior variance
```
