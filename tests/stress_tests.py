import os
import sys
import time
import numpy as np
import pandas as pd
import scipy.stats as stats
import scipy.integrate as integrate
import statsmodels.api as sm
import nbformat

def load_notebook_ns():
    """
    Loads the bayesian_ab_testing_guide.ipynb notebook and executes its code
    cells to return the namespace, similar to the test fixture.
    """
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    notebook_path = os.path.join(project_root, "bayesian_ab_testing_guide.ipynb")
    
    if not os.path.exists(notebook_path):
        raise FileNotFoundError(f"Notebook not found at {notebook_path}")
        
    with open(notebook_path, "r", encoding="utf-8") as f:
        nb = nbformat.read(f, as_version=4)
        
    # We do NOT set UNDER_TEST = True here, so we get the full sample sizes/runs
    # unless we explicitly control them. We will temporarily set UNDER_TEST = False.
    ns = {
        "UNDER_TEST": False,
        "display": lambda *args, **kwargs: None,
        "get_ipython": lambda: None
    }
    
    for idx, cell in enumerate(nb.cells):
        if cell.cell_type == "code":
            code = cell.source
            if not code.strip():
                continue
            cleaned_lines = []
            for line in code.splitlines():
                stripped = line.strip()
                if stripped.startswith("%") or stripped.startswith("!"):
                    cleaned_lines.append(f"# {line}")
                else:
                    cleaned_lines.append(line)
            cleaned_code = "\n".join(cleaned_lines)
            try:
                exec(cleaned_code, ns, ns)
            except Exception as e:
                print(f"Warning: Cell #{idx+1} execution failed: {e}")
    return ns

def test_scipy_integration_limits(ns):
    """
    Verify numerical stability of calculate_p2bb_scipy under large inputs.
    As alpha and beta scale, pdf and cdf calculations might overflow/underflow,
    or the quad integrator might fail to find the sharp peak.
    """
    print("\n=== Testing SciPy Integration Limits (P2BB) ===")
    calc_scipy = ns["calculate_p2bb_scipy"]
    calc_mc = ns["calculate_p2bb_mc"]
    
    # We will test scaling parameters for A: Beta(alpha, beta) vs B: Beta(alpha * 1.02, beta * 0.98)
    scales = [10, 100, 1000, 5000, 10000, 50000, 100000, 500000]
    results = []
    
    for scale in scales:
        alpha_A = scale
        beta_A = scale * 9
        alpha_B = int(scale * 1.05)
        beta_B = int(scale * 8.95)
        
        # Calculate with scipy
        t0 = time.perf_counter()
        try:
            p_sp = calc_scipy(alpha_A, beta_A, alpha_B, beta_B)
            sp_err = None
            t_sp = time.perf_counter() - t0
        except Exception as e:
            p_sp = float('nan')
            sp_err = str(e)
            t_sp = time.perf_counter() - t0
            
        # Calculate with MC (large sample to be precise)
        t0 = time.perf_counter()
        p_mc = calc_mc(alpha_A, beta_A, alpha_B, beta_B, n_samples=200000)
        t_mc = time.perf_counter() - t0
        
        diff = abs(p_sp - p_mc) if not np.isnan(p_sp) else float('nan')
        status = "PASS" if not np.isnan(p_sp) and diff < 0.01 else "FAIL"
        
        print(f"Scale: {scale:7d} | SciPy: {p_sp:.6f} ({t_sp:.4f}s) | MC: {p_mc:.6f} ({t_mc:.4f}s) | Diff: {diff:.6f} | Status: {status}")
        results.append({
            "scale": scale,
            "scipy_val": p_sp,
            "mc_val": p_mc,
            "diff": diff,
            "status": status,
            "error": sp_err
        })
    return results

def test_mc_convergence(ns):
    """
    Validate the MC convergence funnel as draws scale.
    We fix the distribution parameters and vary n_samples from 10 to 1,000,000.
    We check the standard deviation of estimates across 50 runs for each size.
    """
    print("\n=== Testing MC Convergence Funnel ===")
    calc_mc = ns["calculate_p2bb_mc"]
    calc_scipy = ns["calculate_p2bb_scipy"]
    
    # Moderate parameters
    alpha_A, beta_A = 20, 80
    alpha_B, beta_B = 25, 75
    
    # Analytical true value
    p_true = calc_scipy(alpha_A, beta_A, alpha_B, beta_B)
    print(f"True SciPy P2BB: {p_true:.6f}")
    
    sample_sizes = [10, 50, 200, 1000, 5000, 20000, 100000, 500000]
    n_runs = 50
    
    results = []
    print(f"{'Samples':10s} | {'Mean Est':10s} | {'Bias':10s} | {'Std Dev':10s} | {'Theoretical SE':14s} | {'Time (avg)':10s}")
    for n_samples in sample_sizes:
        estimates = []
        t_start = time.perf_counter()
        for _ in range(n_runs):
            est = calc_mc(alpha_A, beta_A, alpha_B, beta_B, n_samples)
            estimates.append(est)
        t_avg = (time.perf_counter() - t_start) / n_runs
        
        mean_est = np.mean(estimates)
        bias = mean_est - p_true
        std_est = np.std(estimates)
        
        # Theoretical standard error of Bernoulli average:
        # P(B > A) has true probability p. A single MC draw has variance p*(1-p).
        # Standard error of mean of n_samples is sqrt(p*(1-p)/n_samples).
        theoretical_se = np.sqrt(p_true * (1 - p_true) / n_samples)
        
        print(f"{n_samples:10d} | {mean_est:10.6f} | {bias:+10.6f} | {std_est:10.6f} | {theoretical_se:14.6f} | {t_avg:.5f}s")
        results.append({
            "samples": n_samples,
            "mean_est": mean_est,
            "bias": bias,
            "std_est": std_est,
            "theoretical_se": theoretical_se
        })
    return results

def test_extreme_inputs(ns):
    """
    Test edge-case and extreme parameters:
    - 100% conversion (successes == trials)
    - 0% conversion (successes == 0)
    - Haldane priors (0, 0)
    - Very large datasets (N = 10,000,000)
    """
    print("\n=== Testing Extreme Inputs and Parameters ===")
    beta_post = ns["beta_posteriors"]
    calc_sp = ns["calculate_p2bb_scipy"]
    calc_mc = ns["calculate_p2bb_mc"]
    calc_el = ns["calculate_expected_loss"]
    calc_ci = ns["calculate_credible_interval"]
    normal_update = ns["normal_normal_update"]
    lognormal_update = ns["lognormal_update"]
    
    # Case 1: 100% conversions A vs B
    print("Case 1: 100% conversions in both groups (1000/1000)")
    a_A, b_A = beta_post(1000, 1000, 1.0, 1.0)
    a_B, b_B = beta_post(1000, 1000, 1.0, 1.0)
    p_sp = calc_sp(a_A, b_A, a_B, b_B)
    p_mc = calc_mc(a_A, b_A, a_B, b_B, 10000)
    el = calc_el(a_A, b_A, a_B, b_B, 10000)
    print(f"  Posteriors: A({a_A},{b_A}), B({a_B},{b_B})")
    print(f"  P2BB SciPy: {p_sp:.6f} | P2BB MC: {p_mc:.6f} | Expected Loss: {el:.6f}")
    
    # Case 2: 0% conversions A vs B
    print("Case 2: 0% conversions in both groups (0/1000)")
    a_A, b_A = beta_post(0, 1000, 1.0, 1.0)
    a_B, b_B = beta_post(0, 1000, 1.0, 1.0)
    p_sp = calc_sp(a_A, b_A, a_B, b_B)
    p_mc = calc_mc(a_A, b_A, a_B, b_B, 10000)
    el = calc_el(a_A, b_A, a_B, b_B, 10000)
    print(f"  Posteriors: A({a_A},{b_A}), B({a_B},{b_B})")
    print(f"  P2BB SciPy: {p_sp:.6f} | P2BB MC: {p_mc:.6f} | Expected Loss: {el:.6f}")

    # Case 3: Complete Separation (A: 0/1000, B: 1000/1000)
    print("Case 3: Complete Separation (A: 0/1000, B: 1000/1000)")
    a_A, b_A = beta_post(0, 1000, 1.0, 1.0)
    a_B, b_B = beta_post(1000, 1000, 1.0, 1.0)
    p_sp = calc_sp(a_A, b_A, a_B, b_B)
    p_mc = calc_mc(a_A, b_A, a_B, b_B, 10000)
    el = calc_el(a_A, b_A, a_B, b_B, 10000)
    print(f"  Posteriors: A({a_A},{b_A}), B({a_B},{b_B})")
    print(f"  P2BB SciPy: {p_sp:.6f} | P2BB MC: {p_mc:.6f} | Expected Loss: {el:.6f}")

    # Case 4: Extreme Priors (very small or very large)
    print("Case 4: Extreme Priors (prior_alpha, prior_beta = 1e-5)")
    try:
        a_A, b_A = beta_post(10, 100, 1e-5, 1e-5)
        print(f"  Haldane-like beta update success: A({a_A},{b_A})")
        ci = calc_ci(a_A, b_A, 0.95)
        print(f"  CI: {ci}")
    except Exception as e:
        print(f"  Error with small priors: {e}")

    # Case 5: Large updates
    print("Case 5: Very large dataset updates (trials = 10,000,000, successes = 1,000,000)")
    a_A, b_A = beta_post(1000000, 10000000, 1.0, 1.0)
    a_B, b_B = beta_post(1020000, 10000000, 1.0, 1.0)
    t0 = time.perf_counter()
    p_sp = calc_sp(a_A, b_A, a_B, b_B)
    t_sp = time.perf_counter() - t0
    t0 = time.perf_counter()
    p_mc = calc_mc(a_A, b_A, a_B, b_B, 10000)
    t_mc = time.perf_counter() - t0
    print(f"  P2BB SciPy: {p_sp:.6f} ({t_sp:.4f}s) | P2BB MC: {p_mc:.6f} ({t_mc:.4f}s)")
    
    # Case 6: Lognormal update with empty / N=1 datasets
    print("Case 6: Continuous model edge cases (N=0, N=1)")
    try:
        mu, var = normal_update([], 0.0, 100.0)
        print(f"  Normal update with empty data: mu={mu}, var={var}")
    except Exception as e:
        print(f"  Error normal update empty data: {e}")
        
    try:
        mu, var = normal_update([10.5], 0.0, 100.0)
        print(f"  Normal update with N=1: mu={mu}, var={var}")
    except Exception as e:
        print(f"  Error normal update N=1: {e}")
        
    try:
        mu, var = lognormal_update([10.5], 0.0, 100.0)
        print(f"  Lognormal update with N=1: mu={mu}, var={var}")
    except Exception as e:
        print(f"  Error lognormal update N=1: {e}")

def test_performance_boot_ols(ns):
    """
    Stress test performance of Bootstrap resamples and OLS fits.
    We test dataset sizes n = [1000, 10000, 100000].
    """
    print("\n=== Performance Stress Testing (Bootstrap & OLS) ===")
    fit_ols = ns["fit_ols_model"]
    bootstrap = ns["bootstrap_p2bb"]
    run_continuous = ns["run_continuous_analysis"]
    wolt_gen = ns["generate_wolt_data"]
    
    sizes = [1000, 10000, 100000]
    for size in sizes:
        print(f"Dataset Size: {size}")
        
        # Generate Wolt continuous data
        t0 = time.perf_counter()
        df_A = wolt_gen(size // 2, conversion_rate=0.10, log_mu=2.5, log_sigma=0.5, seed=42)
        df_A["treatment"] = 0
        df_B = wolt_gen(size // 2, conversion_rate=0.12, log_mu=2.6, log_sigma=0.4, seed=43)
        df_B["treatment"] = 1
        df_combined = pd.concat([df_A, df_B], ignore_index=True)
        t_gen = time.perf_counter() - t0
        
        # 1. OLS Fit
        t0 = time.perf_counter()
        ols_res = fit_ols(df_combined)
        t_ols = time.perf_counter() - t0
        
        # 2. Bootstrap P2BB (100 resamples for speed under large n)
        t0 = time.perf_counter()
        p_boot = bootstrap(df_combined[df_combined["treatment"]==0]["revenue"], 
                           df_combined[df_combined["treatment"]==1]["revenue"], 
                           n_resamples=100)
        t_boot = time.perf_counter() - t0
        
        # 3. Continuous Analysis (with 1000 samples for time check)
        t0 = time.perf_counter()
        res = run_continuous(df_combined, n_samples=1000)
        t_cont = time.perf_counter() - t0
        
        print(f"  Data Gen:  {t_gen:.4f}s")
        print(f"  OLS Fit:   {t_ols:.4f}s (Beta Treatment: {ols_res.params['treatment']:.4f}, p: {ols_res.pvalues['treatment']:.4f})")
        print(f"  Bootstrap: {t_boot:.4f}s (P2BB: {p_boot:.4f})")
        print(f"  Cont Anal: {t_cont:.4f}s")

if __name__ == "__main__":
    print("Loading notebook namespace...")
    ns = load_notebook_ns()
    print("Notebook namespace loaded successfully.")
    
    test_scipy_integration_limits(ns)
    test_mc_convergence(ns)
    test_extreme_inputs(ns)
    test_performance_boot_ols(ns)
