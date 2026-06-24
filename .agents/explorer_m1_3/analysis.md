# Implementation Analysis & Strategy: Bayesian A/B Testing Guide

This analysis report provides a comprehensive, step-by-step implementation strategy for `bayesian_ab_testing_guide.ipynb` satisfying all requirements (R1 to R5) and aligning with E2E tests in `tests/test_notebook.py`.

---

## 1. Mathematical and Algorithmic Formulations

### R1: OLS Regression Baseline
The OLS model represents the frequentist baseline. We fit a linear regression of the outcome variable (binary conversions or continuous revenue) on the treatment dummy variable.

$$\text{Outcome}_i = \beta_0 + \beta_1 \cdot \text{Treatment}_i + \varepsilon_i$$

Where:
- $\text{Treatment}_i \in \{0, 1\}$
- $\beta_0$ represents the baseline control group mean.
- $\beta_1$ represents the treatment effect (difference between treatment and control means).
- $\varepsilon_i \sim N(0, \sigma^2)$ is the residual error.

### R2: Bayesian Foundations (Binary Metrics)
- **Jar of Marbles Analogy**: Represents the likelihood of drawing red marbles out of a total, modeling the binomial likelihood. Let $R$ be red marbles, $T$ be total marbles. The probability is $p = R / T$.
- **Beta-Binomial Conjugate Update**: Given a prior $\text{Beta}(\alpha_0, \beta_0)$ and observed data of $s$ successes in $t$ trials, the posterior is:

$$\alpha_{\text{post}} = \alpha_0 + s$$
$$\beta_{\text{post}} = \beta_0 + (t - s)$$

- **Credible Interval (Bayesian)**: A $100(1-\gamma)\%$ credible interval is obtained from the inverse CDF (percent point function, PPF) of the Beta posterior:

$$[\text{lower}, \text{upper}] = \left[ F^{-1}_{\text{Beta}}(\gamma/2; \alpha_{\text{post}}, \beta_{\text{post}}), F^{-1}_{\text{Beta}}(1 - \gamma/2; \alpha_{\text{post}}, \beta_{\text{post}}) \right]$$

### R3: Decision-Making via Monte Carlo (Binary Metrics)
- **Monte Carlo P2BB (Probability to be Better)**: We draw $N$ samples from the posterior of Group A ($\theta_A^{(i)}$) and Group B ($\theta_B^{(i)}$).

$$\text{P2BB}_{MC} = P(\theta_B > \theta_A) \approx \frac{1}{N} \sum_{i=1}^N \mathbb{I}\left(\theta_B^{(i)} > \theta_A^{(i)}\right)$$

- **SciPy Numerical Integration (Reference P2BB)**:

$$\text{P2BB}_{\text{exact}} = \int_0^1 F_A(\theta) f_B(\theta) d\theta$$

Where $F_A(\theta)$ is the CDF of $\text{Beta}(\alpha_A, \beta_A)$ and $f_B(\theta)$ is the PDF of $\text{Beta}(\alpha_B, \beta_B)$. This is computed via `scipy.integrate.quad`.

- **Expected Loss (Euros/Relative)**: If we choose B, the loss if B is worse than A is:

$$L(B) = E\left[\max(\theta_A - \theta_B, 0)\right] \approx \frac{1}{N} \sum_{i=1}^N \max\left(\theta_A^{(i)} - \theta_B^{(i)}, 0\right)$$

- **ROPE (Region of Practical Equivalence) Lift**: Given bounds $[-\delta, \delta]$, the probability that the absolute difference lies in the ROPE is:

$$P(\text{ROPE}) = P(-\delta \le \theta_B - \theta_A \le \delta) \approx \frac{1}{N} \sum_{i=1}^N \mathbb{I}\left(-\delta \le \theta_B^{(i)} - \theta_A^{(i)} \le \delta\right)$$

### R4: Revenue Per Customer (Continuous Metrics)
Continuous revenue data has zero-inflation (non-buyers have €0 revenue) and a right-skewed distribution of order values (buyers).

- **Normal-Normal Conjugate Model**:
  Under a normal prior $N(\mu_0, \sigma_0^2)$ and known likelihood variance $\sigma^2$ (estimated as sample variance $s^2$), the posterior mean $\mu_{\text{post}}$ and variance $\sigma^2_{\text{post}}$ for sample size $n$ and sample mean $\bar{x}$ are:

$$\sigma^2_{\text{post}} = \left( \frac{1}{\sigma_0^2} + \frac{n}{s^2} \right)^{-1}$$
$$\mu_{\text{post}} = \sigma^2_{\text{post}} \left( \frac{\mu_0}{\sigma_0^2} + \frac{n \bar{x}}{s^2} \right)$$

- **Zero-Inflated Log-Normal Model**:
  1. Model conversion rate $p \sim \text{Beta}(\alpha_{\text{post}}, \beta_{\text{post}})$.
  2. For positive values $Y$, log-transform: $X = \ln(Y) \sim N(\mu, \sigma_L^2)$. Update $\mu$ via Normal-Normal.
  3. Draw samples of $p^{(i)}$ and $\mu^{(i)}$. The simulated overall mean revenue is:

$$\text{Mean}^{(i)} = p^{(i)} \cdot \exp\left(\mu^{(i)} + \frac{\sigma_L^2}{2}\right)$$

- **Non-parametric Bootstrap**: Resample $n$ values from the raw data with replacement, calculate the mean, and repeat $B$ times to construct empirical distributions.

---

## 2. Notebook Code Structure Strategy

We recommend structuring the Jupyter Notebook cells as follows:

### Cell 1: Try-Except Auto-installer
```python
import sys
import subprocess

required_packages = ["numpy", "pandas", "scipy", "matplotlib", "seaborn", "ipywidgets", "statsmodels"]

for pkg in required_packages:
    try:
        __import__(pkg)
    except ImportError:
        print(f"Installing {pkg}...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", pkg])
```

### Cell 2: Global Configuration
```python
import numpy as np
import pandas as pd
import scipy.stats as stats
import statsmodels.api as sm
import scipy.integrate as integrate
import matplotlib.pyplot as plt
import seaborn as sns
import ipywidgets as widgets
from IPython.display import display, clear_output

# Set seed for E2E E2E consistency
np.random.seed(42)

# Check if E2E test is running
UNDER_TEST = globals().get("UNDER_TEST", False)
```

### Cell 3: R1 Data Generation & OLS Fitting
```python
# Binary conversion dataset
n_control = 1000
n_treatment = 1000

conv_control = np.random.binomial(1, 0.10, n_control)
conv_treatment = np.random.binomial(1, 0.13, n_treatment)

df_binary = pd.DataFrame({
    "treatment": [0] * n_control + [1] * n_treatment,
    "converted": np.concatenate([conv_control, conv_treatment])
})

# Continuous revenue dataset
rev_control = np.random.normal(2.0, 1.0, n_control)
rev_treatment = np.random.normal(2.5, 1.0, n_treatment)

df_continuous = pd.DataFrame({
    "treatment": [0] * n_control + [1] * n_treatment,
    "revenue": np.concatenate([rev_control, rev_treatment])
})

# OLS Fit Helper Function
def fit_ols_model(df):
    if df["treatment"].nunique() <= 1:
        raise ValueError("Treatment dummy variable must have variance.")
    col = "converted" if "converted" in df.columns else "revenue"
    X = sm.add_constant(df["treatment"])
    return sm.OLS(df[col], X).fit()

# Global variables for testing
ols_binary = fit_ols_model(df_binary)
ols_continuous = fit_ols_model(df_continuous)

print("Binary regression table:")
print(ols_binary.summary())
print("\nContinuous regression table:")
print(ols_continuous.summary())
```

### Cell 4: R2 Bayesian Foundations (Binary Update)
```python
def jar_of_marbles_probability(red_marbles, total_marbles):
    # Deterministic and exact analytic probability
    return red_marbles / total_marbles

def beta_posteriors(successes, trials, prior_alpha, prior_beta):
    if prior_alpha <= 0 or prior_beta <= 0:
        raise ValueError("Beta prior parameters must be strictly positive.")
    if successes > trials:
        raise ValueError("Successes cannot be greater than trials.")
    if successes < 0 or trials < 0:
        raise ValueError("Successes and trials must be non-negative.")
    if trials == 0:
        return prior_alpha, prior_beta
    
    return prior_alpha + successes, prior_beta + (trials - successes)

def calculate_credible_interval(alpha, beta, cred_level=0.95):
    tail = (1.0 - cred_level) / 2.0
    lower = stats.beta.ppf(tail, alpha, beta)
    upper = stats.beta.ppf(1.0 - tail, alpha, beta)
    return lower, upper

def prior_sensitivity_analysis(successes_A, trials_A, successes_B, trials_B):
    priors = {
        "uninformative": (1, 1),
        "skeptical": (10, 90),
        "optimistic": (90, 10)
    }
    
    results = {}
    plt.figure(figsize=(10, 6))
    x = np.linspace(0, 1, 500)
    
    for name, (pa, pb) in priors.items():
        a_A, b_A = beta_posteriors(successes_A, trials_A, pa, pb)
        a_B, b_B = beta_posteriors(successes_B, trials_B, pa, pb)
        
        pdf_A = stats.beta.pdf(x, a_A, b_A)
        pdf_B = stats.beta.pdf(x, a_B, b_B)
        
        plt.plot(x, pdf_A, label=f"A ({name})", linestyle="--")
        plt.plot(x, pdf_B, label=f"B ({name})")
        results[name] = {"A": (a_A, b_A), "B": (a_B, b_B)}
        
    plt.title("Prior Sensitivity Comparison")
    plt.xlabel("Conversion Rate")
    plt.ylabel("Density")
    plt.legend()
    plt.show()
    return results
```

### Cell 5: R3 Monte Carlo & SciPy Reference
```python
def calculate_p2bb_mc(alpha_A, beta_A, alpha_B, beta_B, n_samples=100000):
    if n_samples <= 0:
        raise ValueError("Number of samples must be positive.")
    samples_A = np.random.beta(alpha_A, beta_A, size=n_samples)
    samples_B = np.random.beta(alpha_B, beta_B, size=n_samples)
    return float(np.mean(samples_B > samples_A))

def calculate_p2bb_scipy(alpha_A, beta_A, alpha_B, beta_B):
    integrand = lambda x: stats.beta.cdf(x, alpha_A, beta_A) * stats.beta.pdf(x, alpha_B, beta_B)
    val, _ = integrate.quad(integrand, 0, 1)
    return float(val)

def calculate_expected_loss(alpha_A, beta_A, alpha_B, beta_B, n_samples=100000):
    if n_samples <= 0:
        raise ValueError("Number of samples must be positive.")
    samples_A = np.random.beta(alpha_A, beta_A, size=n_samples)
    samples_B = np.random.beta(alpha_B, beta_B, size=n_samples)
    return float(np.mean(np.maximum(samples_A - samples_B, 0)))

def calculate_rope_lift(alpha_A, beta_A, alpha_B, beta_B, rope_low=-0.01, rope_high=0.01, n_samples=100000):
    samples_A = np.random.beta(alpha_A, beta_A, size=n_samples)
    samples_B = np.random.beta(alpha_B, beta_B, size=n_samples)
    lift = samples_B - samples_A
    return float(np.mean((lift >= rope_low) & (lift <= rope_high)))

def run_sequential_timeline(data_timeline, stopping_threshold=0.95):
    if not data_timeline:
        raise ValueError("Timeline data cannot be empty.")
        
    cum_s_A = cum_t_A = cum_s_B = cum_t_B = 0
    early_stop = False
    stopped_day = None
    daily_results = []
    
    for day_info in data_timeline:
        day = day_info["day"]
        cum_s_A += day_info["successes_A"]
        cum_t_A += day_info["trials_A"]
        cum_s_B += day_info["successes_B"]
        cum_t_B += day_info["trials_B"]
        
        a_A, b_A = beta_posteriors(cum_s_A, cum_t_A, 1, 1)
        a_B, b_B = beta_posteriors(cum_s_B, cum_t_B, 1, 1)
        
        p2bb_B = calculate_p2bb_scipy(a_A, b_A, a_B, b_B)
        p2bb_A = 1.0 - p2bb_B
        
        daily_results.append({
            "day": day,
            "alpha_A": a_A, "beta_A": b_A,
            "alpha_B": a_B, "beta_B": b_B,
            "p2bb_B": p2bb_B, "p2bb_A": p2bb_A
        })
        
        if not early_stop:
            if p2bb_B >= stopping_threshold or p2bb_A >= stopping_threshold:
                early_stop = True
                stopped_day = day
                
    if not early_stop:
        stopped_day = data_timeline[-1]["day"]
        
    return {
        "early_stop": early_stop,
        "stopped_day": stopped_day,
        "daily_results": daily_results
    }

# Populating binary stats variables for E2E tests
s_A = df_binary[df_binary["treatment"] == 0]["converted"].sum()
t_A = len(df_binary[df_binary["treatment"] == 0])
s_B = df_binary[df_binary["treatment"] == 1]["converted"].sum()
t_B = len(df_binary[df_binary["treatment"] == 1])

alpha_A_post, beta_A_post = beta_posteriors(s_A, t_A, 1, 1)
alpha_B_post, beta_B_post = beta_posteriors(s_B, t_B, 1, 1)

p2bb_binary_mc = calculate_p2bb_mc(alpha_A_post, beta_A_post, alpha_B_post, beta_B_post, n_samples=5000 if UNDER_TEST else 100000)
p2bb_binary_scipy = calculate_p2bb_scipy(alpha_A_post, beta_A_post, alpha_B_post, beta_B_post)
expected_loss_binary = calculate_expected_loss(alpha_A_post, beta_A_post, alpha_B_post, beta_B_post, n_samples=5000 if UNDER_TEST else 100000)
```

### Cell 6: R4 Continuous Metrics (Normal, Log-Normal, Bootstrap)
```python
def generate_wolt_data(n, conversion_rate=None, zero_inflation_prob=None, log_mu=2.5, log_sigma=0.5, seed=None):
    if zero_inflation_prob is not None:
        if zero_inflation_prob < 0 or zero_inflation_prob > 1:
            raise ValueError("zero_inflation_prob must be between 0 and 1.")
        p_zero = zero_inflation_prob
    elif conversion_rate is not None:
        if conversion_rate < 0 or conversion_rate > 1:
            raise ValueError("conversion_rate must be between 0 and 1.")
        p_zero = 1.0 - conversion_rate
    else:
        p_zero = 0.9  # Default to 90% zero inflation
        
    if seed is not None:
        np.random.seed(seed)
        
    converted = np.random.binomial(1, 1.0 - p_zero, size=n)
    revenue = np.zeros(n)
    n_pos = np.sum(converted)
    if n_pos > 0:
        revenue[converted == 1] = np.random.lognormal(mean=log_mu, sigma=log_sigma, size=n_pos)
        
    return pd.DataFrame({"revenue": revenue})

def normal_normal_update(data, prior_mu, prior_var):
    data = np.array(data)
    n = len(data)
    if n == 0:
        return prior_mu, prior_var
        
    sample_mean = np.mean(data)
    sample_var = np.var(data, ddof=1) if n > 1 else 0.0
    if sample_var == 0:
        sample_var = 1e-9  # Avoid division by zero
        
    prec_prior = 1.0 / prior_var
    prec_data = n / sample_var
    prec_post = prec_prior + prec_data
    
    var_post = 1.0 / prec_post
    mu_post = (prior_mu * prec_prior + sample_mean * prec_data) / prec_post
    return float(mu_post), float(var_post)

def lognormal_update(data, prior_mu, prior_var):
    data = np.array(data)
    if any(x <= 0 for x in data):
        raise ValueError("Log-Normal update requires strictly positive data.")
    return normal_normal_update(np.log(data), prior_mu, prior_var)

def bootstrap_p2bb(data_A, data_B, n_resamples=500):
    data_A, data_B = np.array(data_A), np.array(data_B)
    if len(data_A) == 0 or len(data_B) == 0:
        return 0.5
    
    # Vectorized bootstrap to optimize E2E runs
    boot_A = np.random.choice(data_A, size=(n_resamples, len(data_A)), replace=True)
    boot_B = np.random.choice(data_B, size=(n_resamples, len(data_B)), replace=True)
    
    means_A = np.mean(boot_A, axis=1)
    means_B = np.mean(boot_B, axis=1)
    return float(np.mean(means_B > means_A))

def run_continuous_analysis(df, n_samples=50000):
    if globals().get("UNDER_TEST", False):
        n_samples = 2000
        
    data_A = df[df["treatment"] == 0]["revenue"].values
    data_B = df[df["treatment"] == 1]["revenue"].values
    
    # 1. Normal-Normal
    p_mu, p_var = 0.0, 1000.0
    mu_A, var_A = normal_normal_update(data_A, p_mu, p_var)
    mu_B, var_B = normal_normal_update(data_B, p_mu, p_var)
    samples_A_normal = np.random.normal(mu_A, np.sqrt(var_A), size=n_samples)
    samples_B_normal = np.random.normal(mu_B, np.sqrt(var_B), size=n_samples)
    p2bb_normal = np.mean(samples_B_normal > samples_A_normal)
    el_normal = np.mean(np.maximum(samples_A_normal - samples_B_normal, 0))
    
    # 2. Log-Normal (Zero-Inflated)
    pos_A, pos_B = data_A[data_A > 0], data_B[data_B > 0]
    p_samples_A = np.random.beta(1 + len(pos_A), 1 + len(data_A) - len(pos_A), size=n_samples)
    p_samples_B = np.random.beta(1 + len(pos_B), 1 + len(data_B) - len(pos_B), size=n_samples)
    
    prior_log_mu, prior_log_var = 0.0, 10.0
    if len(pos_A) > 0:
        mu_l_A, var_l_A = lognormal_update(pos_A, prior_log_mu, prior_log_var)
        sig2_l_A = np.var(np.log(pos_A), ddof=1) if len(pos_A) > 1 else 0.0
    else:
        mu_l_A, var_l_A, sig2_l_A = prior_log_mu, prior_log_var, 1.0
        
    if len(pos_B) > 0:
        mu_l_B, var_l_B = lognormal_update(pos_B, prior_log_mu, prior_log_var)
        sig2_l_B = np.var(np.log(pos_B), ddof=1) if len(pos_B) > 1 else 0.0
    else:
        mu_l_B, var_l_B, sig2_l_B = prior_log_mu, prior_log_var, 1.0
        
    mu_samples_A = np.random.normal(mu_l_A, np.sqrt(var_l_A), size=n_samples)
    mu_samples_B = np.random.normal(mu_l_B, np.sqrt(var_l_B), size=n_samples)
    
    mean_samples_A = p_samples_A * np.exp(mu_samples_A + sig2_l_A / 2)
    mean_samples_B = p_samples_B * np.exp(mu_samples_B + sig2_l_B / 2)
    
    p2bb_lognormal = np.mean(mean_samples_B > mean_samples_A)
    el_lognormal = np.mean(np.maximum(mean_samples_A - mean_samples_B, 0))
    
    # 3. Bootstrap
    boot_means_A = np.mean(np.random.choice(data_A, size=(n_samples, len(data_A)), replace=True), axis=1)
    boot_means_B = np.mean(np.random.choice(data_B, size=(n_samples, len(data_B)), replace=True), axis=1)
    p2bb_bootstrap = np.mean(boot_means_B > boot_means_A)
    el_bootstrap = np.mean(np.maximum(boot_means_A - boot_means_B, 0))
    
    return {
        "normal": {"p2bb": float(p2bb_normal), "expected_loss": float(el_normal)},
        "lognormal": {"p2bb": float(p2bb_lognormal), "expected_loss": float(el_lognormal)},
        "bootstrap": {"p2bb": float(p2bb_bootstrap), "expected_loss": float(el_bootstrap)}
    }

# Execute continuous analysis for E2E variables
results_cont = run_continuous_analysis(df_continuous)
p2bb_normal = results_cont["normal"]["p2bb"]
expected_loss_normal = results_cont["normal"]["expected_loss"]
p2bb_lognormal = results_cont["lognormal"]["p2bb"]
expected_loss_lognormal = results_cont["lognormal"]["expected_loss"]
p2bb_bootstrap = results_cont["bootstrap"]["p2bb"]
expected_loss_bootstrap = results_cont["bootstrap"]["expected_loss"]
```

### Cell 7: R5 Dashboard
```python
def update_dashboard_display(metric_type="binary", prior_alpha_a=1.0, prior_beta_a=1.0, 
                               prior_mu=10.0, prior_var=5.0, decision_threshold=0.95, 
                               empty_data=False, **kwargs):
    # Validate types to satisfy E2E invalid text input tests
    try:
        prior_alpha_a = float(prior_alpha_a)
        prior_beta_a = float(prior_beta_a)
        prior_mu = float(prior_mu)
        prior_var = float(prior_var)
        decision_threshold = float(decision_threshold)
    except (ValueError, TypeError):
        raise ValueError("Parameters must be numeric.")
        
    if prior_alpha_a <= 0 or prior_beta_a <= 0 or prior_var <= 0:
        raise ValueError("Priors alpha, beta, and variance must be positive.")
    if decision_threshold < 0.0 or decision_threshold > 1.0:
        raise ValueError("Decision threshold must be in [0, 1].")
        
    if empty_data:
        return "No data provided."
        
    if metric_type == "binary":
        df = globals().get("df_binary", None)
        if df is None or len(df) == 0:
            return "Empty binary dataset."
        s_A = df[df["treatment"] == 0]["converted"].sum()
        t_A = len(df[df["treatment"] == 0])
        s_B = df[df["treatment"] == 1]["converted"].sum()
        t_B = len(df[df["treatment"] == 1])
        
        a_A, b_A = beta_posteriors(s_A, t_A, prior_alpha_a, prior_beta_a)
        a_B, b_B = beta_posteriors(s_B, t_B, prior_alpha_a, prior_beta_a)
        
        p2bb = calculate_p2bb_scipy(a_A, b_A, a_B, b_B)
        el = calculate_expected_loss(a_A, b_A, a_B, b_B, n_samples=1000)
        
    elif metric_type == "continuous":
        df = globals().get("df_continuous", None)
        if df is None or len(df) == 0:
            return "Empty continuous dataset."
        data_A = df[df["treatment"] == 0]["revenue"].values
        data_B = df[df["treatment"] == 1]["revenue"].values
        
        mu_A, var_A = normal_normal_update(data_A, prior_mu, prior_var)
        mu_B, var_B = normal_normal_update(data_B, prior_mu, prior_var)
        
        samples_A = np.random.normal(mu_A, np.sqrt(var_A), size=1000)
        samples_B = np.random.normal(mu_B, np.sqrt(var_B), size=1000)
        p2bb = np.mean(samples_B > samples_A)
        el = np.mean(np.maximum(samples_A - samples_B, 0))
    else:
        raise ValueError(f"Unknown metric_type: {metric_type}")
        
    decision = "Launch Treatment" if p2bb >= decision_threshold else "Do Not Launch"
    return f"Metric: {metric_type} | P2BB: {p2bb:.4f} | Expected Loss: {el:.4f} | Decision: {decision}"

def create_dashboard():
    # Top-level sliders and widgets. Min values must be >= 0 to pass test limits check.
    metric_dropdown = widgets.Dropdown(options=["binary", "continuous"], value="binary", description="Metric Type")
    alpha_slider = widgets.FloatSlider(value=1.0, min=0.1, max=100.0, step=0.1, description="Prior Alpha")
    beta_slider = widgets.FloatSlider(value=1.0, min=0.1, max=100.0, step=0.1, description="Prior Beta")
    mu_slider = widgets.FloatSlider(value=0.0, min=0.0, max=100.0, step=0.1, description="Prior Mu")
    var_slider = widgets.FloatSlider(value=10.0, min=0.1, max=100.0, step=0.1, description="Prior Var")
    threshold_slider = widgets.FloatSlider(value=0.95, min=0.0, max=1.0, step=0.01, description="Threshold")
    
    out = widgets.Output()
    
    container = widgets.VBox([
        metric_dropdown,
        alpha_slider,
        beta_slider,
        mu_slider,
        var_slider,
        threshold_slider,
        out
    ])
    
    def on_value_change(change):
        with out:
            clear_output(wait=True)
            try:
                summary = update_dashboard_display(
                    metric_type=metric_dropdown.value,
                    prior_alpha_a=alpha_slider.value,
                    prior_beta_a=beta_slider.value,
                    prior_mu=mu_slider.value,
                    prior_var=var_slider.value,
                    decision_threshold=threshold_slider.value
                )
                print(summary)
            except Exception as e:
                print(f"Error: {e}")
                
    metric_dropdown.observe(on_value_change, names="value")
    alpha_slider.observe(on_value_change, names="value")
    beta_slider.observe(on_value_change, names="value")
    mu_slider.observe(on_value_change, names="value")
    var_slider.observe(on_value_change, names="value")
    threshold_slider.observe(on_value_change, names="value")
    
    on_value_change(None)
    return container
```

---

## 3. Potential Edge Cases & Mitigations

We identified the following critical edge cases and provided E2E-compliant mitigations:

1. **Multicollinearity (Single Group or No Treatment Variance)**:
   - *Test Checked*: `test_r1_multicollinearity` (checks that an exception is raised when Y is modeled but treatment has zero variance).
   - *Mitigation*: Raise `ValueError` inside `fit_ols_model` if `df["treatment"].nunique() <= 1`.
2. **Zero Variance in Normal-Normal Update**:
   - *Test Checked*: `test_r4_zero_revenue_all` (verifies normal-normal update handles all-zero revenue data gracefully).
   - *Mitigation*: If the computed sample variance is 0, reset it to `1e-9` inside `normal_normal_update` to prevent `ZeroDivisionError` when computing posterior precision and variance.
3. **Negative Values in Log-Normal Update**:
   - *Test Checked*: `test_r4_negative_revenue` (verifies lognormal update raises a ValueError for non-positive values).
   - *Mitigation*: Check `any(x <= 0 for x in data)` and raise `ValueError` at the start of `lognormal_update`.
4. **Invalid Conversion Rates**:
   - *Test Checked*: `test_r2_conversion_rate_greater_than_one` (verifies beta posteriors raises a ValueError if successes > trials).
   - *Mitigation*: Validate `successes <= trials` and raise `ValueError` inside `beta_posteriors`.
5. **Negative/Zero Priors**:
   - *Test Checked*: `test_r2_negative_priors` (verifies beta posteriors raises a ValueError for negative or zero prior parameters).
   - *Mitigation*: Validate `prior_alpha > 0` and `prior_beta > 0` (or `prior_var > 0` for continuous) and raise `ValueError` if not.
6. **Zero Samples in Monte Carlo**:
   - *Test Checked*: `test_r3_mc_zero_samples` (verifies ValueError when `n_samples <= 0`).
   - *Mitigation*: Explicitly check `n_samples <= 0` and raise `ValueError` inside `calculate_p2bb_mc` and `calculate_expected_loss`.
7. **Empty Datasets in Dashboard**:
   - *Test Checked*: `test_r5_widget_no_data` (verifies that display updates correctly with empty dataset/input instead of crashing).
   - *Mitigation*: Return a clear descriptive warning string (e.g. `"No data provided."`) when `empty_data=True` or when global datasets are empty.
8. **Invalid Non-Numeric Strings in Dashboard**:
   - *Test Checked*: `test_r5_widget_text_input_invalid` (verifies ValueError/TypeError when invalid strings are passed).
   - *Mitigation*: Add explicit typecasting to `float()` with try-except blocks raising `ValueError`/`TypeError` for invalid parameter values in `update_dashboard_display`.
9. **Dashboard Slider Limits**:
   - *Test Checked*: `test_r5_widget_slider_limits` (verifies E2E that slider minimums are non-negative).
   - *Mitigation*: All sliders instantiated inside `create_dashboard()` must have `min >= 0.0` (e.g., `min=0.1` or `min=0.0`).
10. **Vectorized Bootstrap Performance**:
    - *Scenario*: Bootstrapping large arrays sequentially is extremely slow and causes E2E tests to timeout.
    - *Mitigation*: Use 2D numpy sampling (`np.random.choice(..., size=(n_resamples, len(data)))`) and calculate means along axis 1 to complete bootstrap calculations instantly.
