import os
import time
import nbformat
import numpy as np
import pandas as pd
import scipy.stats as stats
import scipy.integrate as integrate
import statsmodels.api as sm

def load_notebook(notebook_path):
    with open(notebook_path, "r", encoding="utf-8") as f:
        nb = nbformat.read(f, as_version=4)
    ns = {
        "UNDER_TEST": False,  # Run with full size for stress tests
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
                # We log the cell index that failed, but continue as core functions might be loaded
                print(f"Warning: Cell {idx} failed to execute: {e}")
    return ns

def run_stress_tests():
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    notebook_path = os.path.join(project_root, "bayesian_ab_testing_guide.ipynb")
    print(f"Loading notebook from {notebook_path}...")
    ns = load_notebook(notebook_path)
    print("Notebook loaded. Starting stress tests...")
    
    results = {}
    
    # 1. OLS Model Stress Tests
    print("\n--- Running OLS Model Stress Tests ---")
    fit_ols = ns["fit_ols_model"]
    
    # Test 1.1: 100% conversion in both groups
    df_100 = pd.DataFrame({"treatment": [0, 0, 1, 1], "converted": [1, 1, 1, 1]})
    model_100 = fit_ols(df_100)
    print(f"OLS 100% conversion Treatment Coef: {model_100.params['treatment']:.4f}, p-value: {model_100.pvalues['treatment']:.4f}")
    
    # Test 1.2: 0% conversion in both groups
    df_0 = pd.DataFrame({"treatment": [0, 0, 1, 1], "converted": [0, 0, 0, 0]})
    model_0 = fit_ols(df_0)
    print(f"OLS 0% conversion Treatment Coef: {model_0.params['treatment']:.4f}, p-value: {model_0.pvalues['treatment']:.4f}")
    
    # Test 1.3: Zero variance treatment (should raise ValueError)
    df_no_var_treat = pd.DataFrame({"treatment": [1, 1, 1, 1], "converted": [1, 0, 1, 0]})
    try:
        fit_ols(df_no_var_treat)
        print("OLS Zero variance treatment: FAIL (did not raise ValueError)")
        results["OLS_zero_variance_treatment"] = "FAIL"
    except ValueError as e:
        print(f"OLS Zero variance treatment: PASS (raised ValueError: {e})")
        results["OLS_zero_variance_treatment"] = "PASS"
        
    # Test 1.4: Large dataset input
    print("Testing OLS on 1,000,000 rows...")
    t0 = time.time()
    df_large = pd.DataFrame({
        "treatment": np.random.binomial(1, 0.5, 1000000),
        "converted": np.random.binomial(1, 0.1, 1000000)
    })
    model_large = fit_ols(df_large)
    t_large = time.time() - t0
    print(f"OLS Large Dataset (1M rows) Time: {t_large:.4f}s")
    print(f"OLS Large Dataset Coef: {model_large.params['treatment']:.6f}, p-value: {model_large.pvalues['treatment']:.6f}")
    
    # 2. Bayesian Update & Credible Interval Stress Tests
    print("\n--- Running Bayesian Posterior & Credible Interval Stress Tests ---")
    beta_post = ns["beta_posteriors"]
    calc_ci = ns["calculate_credible_interval"]
    
    # Test 2.1: Haldane prior (very close to 0)
    print("Testing Haldane prior updates...")
    a, b = beta_post(successes=10, trials=100, prior_alpha=1e-9, prior_beta=1e-9)
    print(f"Haldane Prior updates: Alpha Post={a}, Beta Post={b}")
    
    # Test 2.2: Credible Interval with extreme parameters
    print("Testing Credible Interval with extreme small parameters...")
    # Haldane prior with 0 successes and 0 trials
    try:
        ci_haldane = calc_ci(alpha=1e-9, beta=1e-9, cred_level=0.95)
        print(f"Haldane Prior CI (0 data): {ci_haldane}")
        results["haldane_ci"] = f"PASS: {ci_haldane}"
    except Exception as e:
        print(f"Haldane Prior CI (0 data) FAILED: {e}")
        results["haldane_ci"] = f"FAIL: {e}"
        
    print("Testing Credible Interval with extremely large parameters...")
    try:
        ci_huge = calc_ci(alpha=1e9, beta=1e9, cred_level=0.95)
        print(f"Large Alpha/Beta CI (1e9, 1e9): {ci_huge}")
        results["large_params_ci"] = f"PASS: {ci_huge}"
    except Exception as e:
        print(f"Large Alpha/Beta CI FAILED: {e}")
        results["large_params_ci"] = f"FAIL: {e}"

    # 3. Monte Carlo vs SciPy Integration Extreme Cases
    print("\n--- Running P2BB Monte Carlo vs SciPy Integration Stress Tests ---")
    p2bb_mc = ns["calculate_p2bb_mc"]
    p2bb_scipy = ns["calculate_p2bb_scipy"]
    el_mc = ns["calculate_expected_loss"]
    rope_mc = ns["calculate_rope_lift"]
    
    # Test 3.1: Extremely large alpha/beta (e.g. 1e6)
    print("Testing P2BB with very large parameters (alpha=1e6, beta=9e6 vs alpha=1.01e6, beta=8.99e6)...")
    a_A, b_A = 1000000, 9000000
    a_B, b_B = 1010000, 8990000
    
    t0 = time.time()
    try:
        p_scipy = p2bb_scipy(a_A, b_A, a_B, b_B)
        t_scipy = time.time() - t0
        print(f"SciPy P2BB: {p_scipy:.8f} (Time: {t_scipy:.4f}s)")
        results["large_scipy"] = f"PASS: {p_scipy}"
    except Exception as e:
        print(f"SciPy P2BB FAILED on large parameters: {e}")
        results["large_scipy"] = f"FAIL: {e}"
        
    t0 = time.time()
    try:
        p_mc_val = p2bb_mc(a_A, b_A, a_B, b_B, n_samples=100000)
        t_mc = time.time() - t0
        print(f"MC P2BB (100k samples): {p_mc_val:.8f} (Time: {t_mc:.4f}s)")
        results["large_mc"] = f"PASS: {p_mc_val}"
    except Exception as e:
        print(f"MC P2BB FAILED on large parameters: {e}")
        results["large_mc"] = f"FAIL: {e}"
        
    # Test 3.2: Complete separation
    print("Testing Complete Separation (A=0% conv, B=100% conv)...")
    try:
        p_scipy_sep = p2bb_scipy(1, 1000, 1000, 1)
        p_mc_sep = p2bb_mc(1, 1000, 1000, 1, 100000)
        print(f"Complete Separation: SciPy={p_scipy_sep:.6f}, MC={p_mc_sep:.6f}")
        results["complete_separation"] = "PASS"
    except Exception as e:
        print(f"Complete Separation FAILED: {e}")
        results["complete_separation"] = f"FAIL: {e}"

    # Test 3.3: Haldane priors with zero data
    print("Testing Haldane priors with zero data (alpha_A=beta_A=alpha_B=beta_B=1e-9)...")
    try:
        p_scipy_hald = p2bb_scipy(1e-9, 1e-9, 1e-9, 1e-9)
        p_mc_hald = p2bb_mc(1e-9, 1e-9, 1e-9, 1e-9, 100000)
        print(f"Haldane Prior Zero Data P2BB: SciPy={p_scipy_hald}, MC={p_mc_hald}")
        results["haldane_p2bb"] = "PASS"
    except Exception as e:
        print(f"Haldane Prior Zero Data P2BB FAILED: {e}")
        results["haldane_p2bb"] = f"FAIL: {e}"

    # 4. Monte Carlo Convergence Funnel Validation
    print("\n--- Validating MC Convergence Funnel ---")
    # Ground truth via SciPy
    a_A, b_A = 50, 450
    a_B, b_B = 60, 440
    true_p2bb = p2bb_scipy(a_A, b_A, a_B, b_B)
    print(f"Analytical Ground Truth P2BB: {true_p2bb:.8f}")
    
    draw_sizes = [10, 100, 1000, 10000, 100000, 1000000]
    funnel_results = []
    
    for n in draw_sizes:
        errors = []
        t0 = time.time()
        # Run multiple trials to compute empirical MAE
        n_trials = 100 if n <= 10000 else 20
        for _ in range(n_trials):
            est = p2bb_mc(a_A, b_A, a_B, b_B, n)
            errors.append(abs(est - true_p2bb))
        mae = np.mean(errors)
        std_err = np.std(errors)
        t_elapsed = time.time() - t0
        print(f"Draws: {n:7d} | MAE: {mae:.6f} | StdErr of Estimate: {std_err:.6f} | Avg Time: {t_elapsed/n_trials:.6f}s")
        funnel_results.append((n, mae, std_err))
        
    # Check if MAE decreases at roughly 1/sqrt(N) rate
    print("Checking if MAE scales as 1/sqrt(N)...")
    for i in range(len(funnel_results) - 1):
        n1, mae1, _ = funnel_results[i]
        n2, mae2, _ = funnel_results[i+1]
        ratio_mae = mae1 / mae2
        ratio_theoretical = np.sqrt(n2 / n1)
        print(f"Ratio of draws {n2}/{n1}: Empirical MAE reduction = {ratio_mae:.2f}x (Theoretical = {ratio_theoretical:.2f}x)")

    # 5. Normal / Log-Normal Posterior Update Stress Tests
    print("\n--- Running Normal/Log-Normal Update Stress Tests ---")
    norm_update = ns["normal_normal_update"]
    lognorm_update = ns["lognormal_update"]
    
    # Test 5.1: Normal update with empty data
    mu_p, var_p = norm_update([], prior_mu=10.0, prior_var=5.0)
    print(f"Normal update empty data: mu={mu_p}, var={var_p} (Expected: 10.0, 5.0)")
    
    # Test 5.2: Normal update with zero variance
    mu_p_zv, var_p_zv = norm_update([10.0, 10.0, 10.0], prior_mu=5.0, prior_var=2.0)
    print(f"Normal update zero variance: mu={mu_p_zv:.4f}, var={var_p_zv:.4f}")
    
    # Test 5.3: Log-Normal update with zero variance
    try:
        mu_ln_zv, var_ln_zv = lognorm_update([5.0, 5.0, 5.0], prior_mu=1.0, prior_var=2.0)
        print(f"Log-Normal update zero variance: mu={mu_ln_zv:.4f}, var={var_ln_zv:.4f}")
        results["lognormal_zero_variance"] = "PASS"
    except Exception as e:
        print(f"Log-Normal update zero variance FAILED: {e}")
        results["lognormal_zero_variance"] = f"FAIL: {e}"
        
    # Test 5.4: Log-Normal update with invalid non-positive numbers (e.g. 0)
    try:
        lognorm_update([1.0, 2.0, 0.0, 3.0], prior_mu=1.0, prior_var=2.0)
        print("Log-Normal update with 0: FAIL (did not raise ValueError)")
        results["lognormal_invalid_zero"] = "FAIL"
    except ValueError as e:
        print(f"Log-Normal update with 0: PASS (raised ValueError: {e})")
        results["lognormal_invalid_zero"] = "PASS"
        
    try:
        lognorm_update([1.0, 2.0, -1.0, 3.0], prior_mu=1.0, prior_var=2.0)
        print("Log-Normal update with negative number: FAIL (did not raise ValueError)")
        results["lognormal_invalid_neg"] = "FAIL"
    except ValueError as e:
        print(f"Log-Normal update with negative number: PASS (raised ValueError: {e})")
        results["lognormal_invalid_neg"] = "PASS"

    # Test 5.5: Normal/Log-Normal update on extremely large inputs
    print("Testing Normal/Log-Normal update on 1,000,000 inputs...")
    large_norm_data = np.random.normal(10.0, 2.0, 1000000)
    t0 = time.time()
    mu_p_lg, var_p_lg = norm_update(large_norm_data, prior_mu=0.0, prior_var=100.0)
    t_lg_norm = time.time() - t0
    print(f"Normal update large data Time: {t_lg_norm:.4f}s | Posterior: mu={mu_p_lg:.6f}, var={var_p_lg:.6f}")
    
    # 6. Bootstrap Resampling Stress Tests
    print("\n--- Running Bootstrap Resampling Stress Tests ---")
    boot_p2bb = ns["bootstrap_p2bb"]
    
    # Test 6.1: Bootstrap with zero variance in inputs
    try:
        p_boot_zv = boot_p2bb([10.0]*50, [10.0]*50, n_resamples=500)
        print(f"Bootstrap zero-variance input P2BB: {p_boot_zv}")
        results["bootstrap_zero_variance"] = "PASS"
    except Exception as e:
        print(f"Bootstrap zero-variance input FAILED: {e}")
        results["bootstrap_zero_variance"] = f"FAIL: {e}"
        
    # Test 6.2: Scaling of bootstrap resamples on dataset sizes
    print("Testing bootstrap runtime scaling...")
    sizes = [100, 1000, 10000]
    for s in sizes:
        data_A = np.random.normal(10.0, 2.0, s)
        data_B = np.random.normal(10.2, 2.0, s)
        t0 = time.time()
        p_b = boot_p2bb(data_A, data_B, n_resamples=500)
        t_elapsed = time.time() - t0
        print(f"Dataset size: {s:5d} | Resamples: 500 | P2BB: {p_b:.4f} | Time: {t_elapsed:.4f}s")
        
    print("\nStress testing complete!")

if __name__ == "__main__":
    run_stress_tests()
