# Mitigation Analysis and Design Report

This report analyzes the 8 reviewer and challenger findings in `bayesian_ab_testing_guide.ipynb` and details the exact mathematical design and python code patches to address them.

---

## 1. Facade Dashboard

### Problem
In `create_dashboard()`, the widgets (dropdown, sliders) are constructed but not bound to any event handlers or callback function. This renders the dashboard completely static and non-interactive.

### Solution Design
We will bind all input widgets to the `update_dashboard_display` callback using `ipywidgets.interactive_output`. 
To ensure the dashboard actually displays the resulting text, the callback will execute within a `widgets.Output` context and print the returned decision string.
The function `create_dashboard` will then return a top-level `widgets.VBox` container containing all the input widgets and the output widget, maintaining compliance with the test suite.

### Proposed Code Change
**Target cell 13** (under `# Interactive Dashboard` markdown cell):

```python
# Before:
def create_dashboard():
    """
    Initializes and returns the ipywidgets dashboard container.
    """
    dropdown = widgets.Dropdown(options=["binary", "continuous"], value="binary", description="Metric:")
    alpha_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Alpha A:")
    beta_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta A:")
    alpha_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta B:")
    beta_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta B:")
    
    container = widgets.VBox([dropdown, alpha_a, beta_a, alpha_b, beta_b])
    return container

# After:
def create_dashboard():
    """
    Initializes and returns the interactive ipywidgets dashboard container.
    """
    dropdown = widgets.Dropdown(options=["binary", "continuous"], value="binary", description="Metric:")
    alpha_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Alpha A:")
    beta_a = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta A:")
    alpha_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta B:")
    beta_b = widgets.FloatSlider(value=1.0, min=0.1, max=10.0, description="Beta B:")
    prior_mu = widgets.FloatSlider(value=0.0, min=-10.0, max=10.0, description="Prior Mu:")
    prior_var = widgets.FloatSlider(value=100.0, min=0.1, max=1000.0, description="Prior Var:")
    decision_threshold = widgets.FloatSlider(value=0.05, min=0.0, max=1.0, step=0.01, description="Threshold:")
    empty_data = widgets.Checkbox(value=False, description="Empty Data")
    
    out_widget = widgets.Output()
    
    def display_callback(metric_type, prior_alpha_a, prior_beta_a, prior_alpha_b, prior_beta_b, prior_mu, prior_var, decision_threshold, empty_data):
        with out_widget:
            out_widget.clear_output(wait=True)
            res = update_dashboard_display(
                metric_type=metric_type,
                prior_alpha_a=prior_alpha_a,
                prior_beta_a=prior_beta_a,
                prior_alpha_b=prior_alpha_b,
                prior_beta_b=prior_beta_b,
                prior_mu=prior_mu,
                prior_var=prior_var,
                decision_threshold=decision_threshold,
                empty_data=empty_data
            )
            print(res)
            
    output = widgets.interactive_output(
        display_callback,
        {
            "metric_type": dropdown,
            "prior_alpha_a": alpha_a,
            "prior_beta_a": beta_a,
            "prior_alpha_b": alpha_b,
            "prior_beta_b": beta_b,
            "prior_mu": prior_mu,
            "prior_var": prior_var,
            "decision_threshold": decision_threshold,
            "empty_data": empty_data
        }
    )
    
    container = widgets.VBox([
        dropdown,
        alpha_a, beta_a,
        alpha_b, beta_b,
        prior_mu, prior_var,
        decision_threshold,
        empty_data,
        output
    ])
    return container
```

---

## 2. Hardcoded Data

### Problem
In `update_dashboard_display()`, rather than using the actual experimental data generated in the notebook, it generates random mock data on the fly (e.g. `successes_A, trials_A = 100, 1000` for binary and drawing new normal samples for continuous).

### Solution Design
We will update `update_dashboard_display()` to access the global variables `df_binary` (for binary) and `df_continuous` (for continuous) using the global workspace dictionary `globals().get()`.
If `empty_data` is `True`, or if the requested dataset is not found in the global namespace, or is empty, we return a defensive error string `"Error: No data available to update display."`.
Otherwise, we compute successes/trials (for binary) or extract revenue arrays (for continuous) directly from these actual datasets.

### Proposed Code Change
**Target cell 13**:

```python
# Before:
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

# After:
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

    if empty_data:
        return "Error: No data available to update display."
        
    if metric_type == "binary":
        df_bin = globals().get("df_binary", None)
        if df_bin is None or df_bin.empty:
            return "Error: No data available to update display."
            
        df_A = df_bin[df_bin["treatment"] == 0]
        df_B = df_bin[df_bin["treatment"] == 1]
        
        successes_A = int(df_A["converted"].sum())
        trials_A = len(df_A)
        successes_B = int(df_B["converted"].sum())
        trials_B = len(df_B)
        
        a_post_A, b_post_A = beta_posteriors(successes_A, trials_A, prior_alpha_a, prior_beta_a)
        a_post_B, b_post_B = beta_posteriors(successes_B, trials_B, prior_alpha_b, prior_beta_b)
        
        p2bb = calculate_p2bb_scipy(a_post_A, b_post_A, a_post_B, b_post_B)
        el = calculate_expected_loss(a_post_A, b_post_A, a_post_B, b_post_B, n_samples=2000)
        
        decision = "LAUNCH TREATMENT" if el < decision_threshold else "DO NOT LAUNCH"
        return f"Metric: Binary | P2BB: {p2bb:.6f} | Expected Loss: {el:.6f} | Decision: {decision}"
        
    elif metric_type == "continuous":
        df_cont = globals().get("df_continuous", None)
        if df_cont is None or df_cont.empty:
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

### Problem
Calling `np.random.seed(42)` inside helper functions like `bootstrap_p2bb()` resets the global NumPy random number generator. This pollutes user/notebook namespace and breaks experiments relying on sequential random state.

### Solution Design
We will replace all `np.random.seed(seed)` calls inside functions with local random generators (e.g. `rng = np.random.default_rng(seed)`).
For `bootstrap_p2bb(data_A, data_B, n_resamples=500)`, we will add an optional `seed=42` parameter and use `rng.choice(...)` to draw the resamples.

### Proposed Code Change
**Target cell 10** (`bootstrap_p2bb` function):
```python
# Before:
def bootstrap_p2bb(data_A, data_B, n_resamples=500):
    ...
    np.random.seed(42)
    boot_means_A = np.mean(np.random.choice(data_A, size=(n_resamples, len(data_A)), replace=True), axis=1)
    ...

# After:
def bootstrap_p2bb(data_A, data_B, n_resamples=500, seed=42):
    if globals().get("UNDER_TEST", False):
        n_resamples = min(n_resamples, 100)
    data_A = np.array(data_A)
    data_B = np.array(data_B)
    
    rng = np.random.default_rng(seed)
    
    # Chunked implementation to also address Issue 7:
    def get_boot_means(data, n_res):
        n = len(data)
        if n == 0:
            return np.zeros(n_res)
        chunk_size = max(1, 1000000 // n)
        means = np.empty(n_res)
        for i in range(0, n_res, chunk_size):
            this_chunk = min(chunk_size, n_res - i)
            means[i:i+this_chunk] = np.mean(
                rng.choice(data, size=(this_chunk, n), replace=True),
                axis=1
            )
        return means

    boot_means_A = get_boot_means(data_A, n_resamples)
    boot_means_B = get_boot_means(data_B, n_resamples)
    return float(np.mean(boot_means_B > boot_means_A))
```

---

## 4. OLS Continuous Target Bug

### Problem
In `fit_ols_model(df)`, the selection logic is:
`y_col = "converted" if "converted" in df.columns else "revenue"`
If a DataFrame contains both `"converted"` and `"revenue"` (like `df_continuous`), this logic prioritizes `"converted"`, which is binary, causing the OLS continuous regression to run on the binary indicator instead of continuous revenue.

### Solution Design
Invert the selection order to prioritize `"revenue"` over `"converted"`.

### Proposed Code Patch
**Target cell 3** (`fit_ols_model` function):
```python
# Before:
    y_col = "converted" if "converted" in df.columns else "revenue"

# After:
    y_col = "revenue" if "revenue" in df.columns else "converted"
```

---

## 5. SciPy Integration Underflow

### Problem
In `calculate_p2bb_scipy()`, when sample sizes are large (e.g. $N = 1,000,000$), the Beta PDF peak becomes extremely narrow. `scipy.integrate.quad` uses adaptive quadrature, starting with broad points across $[0, 1]$. Because the peak width is smaller than the sampling step, all initial points evaluate to $0.0$, making `quad` miss the distribution completely and return $0.0$ without warning.

### Solution Design
Restructure `calculate_p2bb_scipy()` to integrate over a narrow region enclosing the probability mass. We compute the $0.00001$ and $0.99999$ quantiles of both beta distributions, and set the integration interval to $[\max(0, \min(q_{0.00001}^A, q_{0.00001}^B)), \min(1, \max(q_{0.99999}^A, q_{0.99999}^B))]$.
For Haldane prior/no-data edge cases where any prior/posterior parameters $\alpha, \beta \le 1.0$, we fall back to $[0, 1]$ since the densities are concentrated near the boundaries rather than a single narrow peak in the middle.

### Proposed Code Patch
**Target cell 7** (`calculate_p2bb_scipy` function):
```python
# Before:
def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
    """
    Computes P2BB using SciPy numerical integration.
    """
    p2bb, _ = integrate.quad(
        lambda x: stats.beta.pdf(x, alpha_B, beta_B) * stats.beta.cdf(x, alpha_A, beta_A),
        0, 1
    )
    return float(p2bb)

# After:
def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
    """
    Computes P2BB using SciPy numerical integration, avoiding underflow on narrow peaks.
    """
    if alpha_A <= 1.0 or beta_A <= 1.0 or alpha_B <= 1.0 or beta_B <= 1.0:
        low, high = 0.0, 1.0
    else:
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
    return min(max(float(p2bb), 0.0), 1.0)
```

---

## 6. Lognormal Expected Loss Explosion

### Problem
In `run_continuous_analysis()`, if a group has 0 conversions (successes), `lognormal_update()` receives no data, so it returns the diffuse prior parameters ($\mu = 0.0, \sigma^2 = 100.0$). Exponentiating normal draws from $N(0, 100)$ draws extremely large values (e.g. $e^{30} \approx 10^{13}$), causing the expected loss to explode.

### Solution Design
If conversions (`conv_A` or `conv_B`) are $0$, we set their expected revenue array `mean_rev_A` or `mean_rev_B` to all zeros. This represents the reality of $0$ conversions without simulating the lognormal parameters.

### Proposed Code Patch
**Target cell 10** (`run_continuous_analysis` function):
```python
# Before:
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

# After:
    # 2. Log-Normal Hurdle Model
    pos_A = data_A[data_A > 0]
    pos_B = data_B[data_B > 0]
    
    # Conversion probability posteriors
    conv_A, trials_A = len(pos_A), len(data_A)
    conv_B, trials_B = len(pos_B), len(data_B)
    a_post_A, b_post_A = beta_posteriors(conv_A, trials_A, 1.0, 1.0)
    a_post_B, b_post_B = beta_posteriors(conv_B, trials_B, 1.0, 1.0)
    
    # Simulate expectation
    p_samp_A = np.random.beta(a_post_A, b_post_A, n_samples)
    p_samp_B = np.random.beta(a_post_B, b_post_B, n_samples)
    
    if conv_A == 0:
        mean_rev_A = np.zeros(n_samples)
    else:
        mu_post_log_A, var_post_log_A = lognormal_update(pos_A, 0.0, 100.0)
        s2_log_A = np.var(np.log(pos_A), ddof=1) if len(pos_A) > 1 else 1e-9
        mu_samp_A = np.random.normal(mu_post_log_A, np.sqrt(var_post_log_A), n_samples)
        mean_rev_A = p_samp_A * np.exp(mu_samp_A + s2_log_A / 2.0)
        
    if conv_B == 0:
        mean_rev_B = np.zeros(n_samples)
    else:
        mu_post_log_B, var_post_log_B = lognormal_update(pos_B, 0.0, 100.0)
        s2_log_B = np.var(np.log(pos_B), ddof=1) if len(pos_B) > 1 else 1e-9
        mu_samp_B = np.random.normal(mu_post_log_B, np.sqrt(var_post_log_B), n_samples)
        mean_rev_B = p_samp_B * np.exp(mu_samp_B + s2_log_B / 2.0)
```

---

## 7. Bootstrap Memory Leak

### Problem
Executing `np.random.choice(..., size=(n_samples, len(data)))` allocates a $2$D array of shape `(n_samples, len(data))`. For large $N$ (e.g. $N = 100,000$ and sample size $10,000$), this allocates an array of size $10^9$ elements, exceeding system memory and causing Out-Of-Memory (OOM) crashes.

### Solution Design
Implement a memory-efficient chunked generator for drawing bootstrap means. We set a max allocation limit of $1,000,000$ floats per chunk (approx. $8$ MB) by computing `chunk_size = max(1, 1000000 // len(data))`. We then calculate means sequentially in chunks, yielding a massive memory reduction while leveraging fast vectorized arithmetic inside each chunk.

### Proposed Code Patch
**Target cell 10** (`run_continuous_analysis` function):
```python
# Before:
    # 3. Bootstrap Model
    boot_means_A = np.mean(np.random.choice(data_A, size=(n_samples, len(data_A)), replace=True), axis=1)
    boot_means_B = np.mean(np.random.choice(data_B, size=(n_samples, len(data_B)), replace=True), axis=1)
    
    results["bootstrap"] = {
        "p2bb": float(np.mean(boot_means_B > boot_means_A)),
        "expected_loss": float(np.mean(np.maximum(boot_means_A - boot_means_B, 0)))
    }

# After:
    # 3. Bootstrap Model
    rng = np.random.default_rng(42)
    def get_boot_means(data, n_res):
        n = len(data)
        if n == 0:
            return np.zeros(n_res)
        chunk_size = max(1, 1000000 // n)
        means = np.empty(n_res)
        for i in range(0, n_res, chunk_size):
            this_chunk = min(chunk_size, n_res - i)
            means[i:i+this_chunk] = np.mean(
                rng.choice(data, size=(this_chunk, n), replace=True),
                axis=1
            )
        return means

    boot_means_A = get_boot_means(data_A, n_samples)
    boot_means_B = get_boot_means(data_B, n_samples)
    
    results["bootstrap"] = {
        "p2bb": float(np.mean(boot_means_B > boot_means_A)),
        "expected_loss": float(np.mean(np.maximum(boot_means_A - boot_means_B, 0)))
    }
```

This chunked design is also applied to `bootstrap_p2bb()` (see Section 3).

---

## 8. N=1 Continuous Updates

### Problem
In `normal_normal_update(data, prior_mu, prior_var)`, if $N \le 1$ (e.g. a single user observation), the sample variance is $0$ or undefined. The fallback `s2 = 1e-9` gives this single observation massive precision ($10^9$), overriding any prior and setting posterior variance to almost zero, which is statistically incorrect.

### Solution Design
If $N \le 1$, set the data variance $s^2$ equal to the prior variance `prior_var`. This treats the single observation as having uncertainty equal to the prior, yielding a mathematically sound, non-overconfident posterior update.

### Proposed Code Patch
**Target cell 10** (`normal_normal_update` function):
```python
# Before:
    x_bar = np.mean(data)
    s2 = np.var(data, ddof=1) if n > 1 else 0.0
    if s2 == 0.0:
        s2 = 1e-9  # Handle zero-variance elegantly

# After:
    x_bar = np.mean(data)
    if n <= 1:
        s2 = prior_var
    else:
        s2 = np.var(data, ddof=1)
        if s2 == 0.0:
            s2 = 1e-9  # Handle zero-variance elegantly
```
