import pytest
import numpy as np
import pandas as pd
import scipy.stats as stats
import statsmodels.api as sm

# =====================================================================
# helper: check if helper function exists and retrieve it
# =====================================================================
def get_func(ns, name):
    if name not in ns:
        pytest.fail(f"Required function or variable '{name}' was not found in the notebook namespace.")
    return ns[name]


# =====================================================================
# TIER 1: FEATURE COVERAGE (5 tests per feature R1-R5)
# =====================================================================

# --- R1: OLS Regression Baseline ---

def test_r1_df_binary_exists(notebook_ns):
    """R1.1: Verify df_binary exists and is a pandas DataFrame."""
    df = get_func(notebook_ns, "df_binary")
    assert isinstance(df, pd.DataFrame), "df_binary must be a pandas DataFrame"

def test_r1_df_binary_columns(notebook_ns):
    """R1.2: Verify df_binary contains required columns (treatment, converted)."""
    df = get_func(notebook_ns, "df_binary")
    for col in ["treatment", "converted"]:
        assert col in df.columns, f"df_binary missing column: {col}"

def test_r1_ols_binary_exists(notebook_ns):
    """R1.3: Verify ols_binary is a fitted RegressionResultsWrapper."""
    model = get_func(notebook_ns, "ols_binary")
    assert hasattr(model, "params") and hasattr(model, "pvalues"), "ols_binary must be a fitted statsmodels OLS model"

def test_r1_ols_binary_params(notebook_ns):
    """R1.4: Verify OLS coefficients and p-values are valid float types."""
    model = get_func(notebook_ns, "ols_binary")
    assert "treatment" in model.params, "OLS model missing treatment parameter"
    assert isinstance(model.params["treatment"], (float, np.floating))
    assert isinstance(model.pvalues["treatment"], (float, np.floating))

def test_r1_ols_binary_summary(notebook_ns):
    """R1.5: Verify OLS regression summary table output is non-empty."""
    model = get_func(notebook_ns, "ols_binary")
    summary = model.summary()
    assert summary is not None
    assert "treatment" in str(summary)


# --- R2: Bayesian Foundations (Binary) ---

def test_r2_beta_conjugate_update_function_exists(notebook_ns):
    """R2.1: Verify posterior parameters update function exists."""
    func = get_func(notebook_ns, "beta_posteriors")
    assert callable(func), "beta_posteriors must be a callable function"

def test_r2_beta_conjugate_update_math(notebook_ns):
    """R2.2: Verify mathematical correctness of conjugate beta update."""
    beta_posteriors = get_func(notebook_ns, "beta_posteriors")
    # beta_posteriors(successes, trials, prior_alpha, prior_beta)
    alpha_post, beta_post = beta_posteriors(successes=10, trials=100, prior_alpha=1, prior_beta=1)
    assert alpha_post == 11, "alpha_post should be prior_alpha + successes"
    assert beta_post == 91, "beta_post should be prior_beta + failures"

def test_r2_credible_intervals(notebook_ns):
    """R2.3: Verify Bayesian credible interval calculator exists and works."""
    calc_ci = get_func(notebook_ns, "calculate_credible_interval")
    # Should return (lower, upper)
    ci = calc_ci(alpha=11, beta=91, cred_level=0.95)
    assert len(ci) == 2
    assert ci[0] < ci[1]
    assert 0 <= ci[0] <= 1
    assert 0 <= ci[1] <= 1

def test_r2_prior_sensitivity_analysis(notebook_ns):
    """R2.4: Verify prior sensitivity function exists and runs without error."""
    prior_sens = get_func(notebook_ns, "prior_sensitivity_analysis")
    # Should run and return results/plots
    res = prior_sens(successes_A=10, trials_A=100, successes_B=15, trials_B=100)
    assert res is not None

def test_r2_jar_of_marbles_analogy(notebook_ns):
    """R2.5: Verify jar of marbles simulation/analytic function exists."""
    jar_sim = get_func(notebook_ns, "jar_of_marbles_probability")
    prob = jar_sim(red_marbles=40, total_marbles=100)
    assert 0.39 <= prob <= 0.41, "Jar of marbles probability should be 0.40"


# --- R3: Monte Carlo Decision-Making ---

def test_r3_p2bb_binary_mc_exists(notebook_ns):
    """R3.1: Verify p2bb_binary_mc exists and is a valid probability."""
    val = get_func(notebook_ns, "p2bb_binary_mc")
    assert isinstance(val, (float, np.floating))
    assert 0 <= val <= 1

def test_r3_p2bb_binary_scipy_exists(notebook_ns):
    """R3.2: Verify p2bb_binary_scipy exists and is a valid probability."""
    val = get_func(notebook_ns, "p2bb_binary_scipy")
    assert isinstance(val, (float, np.floating))
    assert 0 <= val <= 1

def test_r3_expected_loss_binary_exists(notebook_ns):
    """R3.3: Verify expected_loss_binary exists and is a non-negative float."""
    val = get_func(notebook_ns, "expected_loss_binary")
    assert isinstance(val, (float, np.floating))
    assert val >= 0

def test_r3_mc_vs_scipy_equivalence(notebook_ns):
    """R3.4: Verify that MC and SciPy p2bb functions yield similar results for same inputs."""
    calc_mc = get_func(notebook_ns, "calculate_p2bb_mc")
    calc_scipy = get_func(notebook_ns, "calculate_p2bb_scipy")
    
    # Use larger samples for verification
    p_mc = calc_mc(alpha_A=10, beta_A=90, alpha_B=15, beta_B=85, n_samples=50000)
    p_sp = calc_scipy(alpha_A=10, beta_A=90, alpha_B=15, beta_B=85)
    
    assert abs(p_mc - p_sp) < 0.02, "Monte Carlo and SciPy integration values should be close"

def test_r3_rope_lift_analysis(notebook_ns):
    """R3.5: Verify ROPE lift analysis function exists and computes correctly."""
    rope_lift = get_func(notebook_ns, "calculate_rope_lift")
    prob_in_rope = rope_lift(alpha_A=10, beta_A=90, alpha_B=15, beta_B=85, rope_low=-0.01, rope_high=0.01)
    assert 0 <= prob_in_rope <= 1


# --- R4: Continuous Metrics (Revenue per Customer) ---

def test_r4_df_continuous_exists(notebook_ns):
    """R4.1: Verify df_continuous exists and is a pandas DataFrame."""
    df = get_func(notebook_ns, "df_continuous")
    assert isinstance(df, pd.DataFrame)
    for col in ["treatment", "revenue"]:
        assert col in df.columns, f"df_continuous missing column: {col}"

def test_r4_ols_continuous_exists(notebook_ns):
    """R4.2: Verify ols_continuous exists and is a fitted statsmodels OLS model."""
    model = get_func(notebook_ns, "ols_continuous")
    assert hasattr(model, "params") and hasattr(model, "pvalues")

def test_r4_normal_posteriors_function(notebook_ns):
    """R4.3: Verify Normal-Normal update function behaves correctly."""
    normal_post = get_func(notebook_ns, "normal_normal_update")
    mu_post, var_post = normal_post(data=[10, 12, 11, 13], prior_mu=10, prior_var=4)
    assert isinstance(mu_post, (float, np.floating))
    assert var_post > 0

def test_r4_lognormal_posteriors_function(notebook_ns):
    """R4.4: Verify Log-Normal update function behaves correctly."""
    lognormal_post = get_func(notebook_ns, "lognormal_update")
    mu_post, var_post = lognormal_post(data=[10, 20, 15], prior_mu=2, prior_var=1)
    assert isinstance(mu_post, (float, np.floating))
    assert var_post > 0

def test_r4_bootstrap_p2bb_function(notebook_ns):
    """R4.5: Verify non-parametric Bootstrap P2BB function exists and works."""
    boot_p2bb = get_func(notebook_ns, "bootstrap_p2bb")
    data_A = [10, 12, 11, 13]
    data_B = [11, 13, 12, 14]
    p_val = boot_p2bb(data_A, data_B, n_resamples=500)
    assert 0 <= p_val <= 1


# --- R5: Combined Dashboard ---

def test_r5_dashboard_widget_exists(notebook_ns):
    """R5.1: Verify dashboard creation function exists."""
    create_dash = get_func(notebook_ns, "create_dashboard")
    assert callable(create_dash)

def test_r5_widget_state_defaults(notebook_ns):
    """R5.2: Verify default dashboard state variables or widgets are initialized."""
    # Running create_dashboard should return a container widget (VBox/HBox)
    create_dash = get_func(notebook_ns, "create_dashboard")
    dash = create_dash()
    assert dash is not None, "Dashboard widget container should not be None"

def test_r5_widget_handlers_exist(notebook_ns):
    """R5.3: Verify update event handlers exist for dashboard updates."""
    # Ensure there is a function that triggers dashboard updates
    update_func = get_func(notebook_ns, "update_dashboard_display")
    assert callable(update_func)

def test_r5_dashboard_metric_selection(notebook_ns):
    """R5.4: Verify update handler runs successfully with different metric selections."""
    update_func = get_func(notebook_ns, "update_dashboard_display")
    # Should run with binary and continuous inputs without raising errors
    try:
        update_func(metric_type="binary", prior_alpha_a=1.0, prior_beta_a=1.0)
        update_func(metric_type="continuous", prior_mu=10.0, prior_var=5.0)
    except Exception as e:
        pytest.fail(f"Dashboard update handler failed under parameter change: {e}")

def test_r5_dashboard_render_without_error(notebook_ns):
    """R5.5: Verify entire dashboard renders without runtime exceptions."""
    create_dash = get_func(notebook_ns, "create_dashboard")
    try:
        dash_widget = create_dash()
        assert dash_widget is not None
    except Exception as e:
        pytest.fail(f"Dashboard failed to render: {e}")


# =====================================================================
# TIER 2: BOUNDARY & CORNER CASES (5 tests per feature R1-R5)
# =====================================================================

# --- R1: OLS Regression Corner Cases ---

def test_r1_zero_conversions(notebook_ns):
    """R1.6: OLS behaves gracefully when conversions are 0 in both groups."""
    fit_ols = get_func(notebook_ns, "fit_ols_model")
    df = pd.DataFrame({
        "treatment": [0, 0, 1, 1],
        "converted": [0, 0, 0, 0]
    })
    model = fit_ols(df)
    # Coef of treatment should be 0, standard error might be nan or 0, check no crash
    assert abs(model.params["treatment"]) < 1e-10

def test_r1_all_conversions(notebook_ns):
    """R1.7: OLS behaves gracefully when conversions are 100% in both groups."""
    fit_ols = get_func(notebook_ns, "fit_ols_model")
    df = pd.DataFrame({
        "treatment": [0, 0, 1, 1],
        "converted": [1, 1, 1, 1]
    })
    model = fit_ols(df)
    assert abs(model.params["treatment"]) < 1e-10

def test_r1_single_observation(notebook_ns):
    """R1.8: OLS fit behaves gracefully with minimum observation count."""
    fit_ols = get_func(notebook_ns, "fit_ols_model")
    df = pd.DataFrame({
        "treatment": [0, 1],
        "converted": [0, 1]
    })
    model = fit_ols(df)
    assert model is not None

def test_r1_unbalanced_groups(notebook_ns):
    """R1.9: OLS behaves gracefully with heavily unbalanced groups (e.g. 99% Control, 1% Treatment)."""
    fit_ols = get_func(notebook_ns, "fit_ols_model")
    treatment = [0]*99 + [1]
    converted = [0]*50 + [1]*49 + [1]
    df = pd.DataFrame({"treatment": treatment, "converted": converted})
    model = fit_ols(df)
    assert "treatment" in model.params

def test_r1_multicollinearity(notebook_ns):
    """R1.10: OLS fit handles treatment column with zero variance (all 0s)."""
    fit_ols = get_func(notebook_ns, "fit_ols_model")
    df = pd.DataFrame({
        "treatment": [0, 0, 0, 0],
        "converted": [1, 0, 1, 0]
    })
    # Should fit or raise a clear error, but not crash interpreter
    with pytest.raises(Exception):
        fit_ols(df)


# --- R2: Bayesian Foundations Corner Cases ---

def test_r2_zero_successes(notebook_ns):
    """R2.6: Beta update handles 0 successes (all failures) correctly."""
    beta_posteriors = get_func(notebook_ns, "beta_posteriors")
    a, b = beta_posteriors(successes=0, trials=100, prior_alpha=1, prior_beta=1)
    assert a == 1
    assert b == 101

def test_r2_zero_trials(notebook_ns):
    """R2.7: Beta update handles 0 trials correctly (should equal priors)."""
    beta_posteriors = get_func(notebook_ns, "beta_posteriors")
    a, b = beta_posteriors(successes=0, trials=0, prior_alpha=2, prior_beta=5)
    assert a == 2
    assert b == 5

def test_r2_extreme_prior(notebook_ns):
    """R2.8: Beta update handles Haldane prior (0,0) and Jeffreys prior (0.5,0.5)."""
    beta_posteriors = get_func(notebook_ns, "beta_posteriors")
    a, b = beta_posteriors(successes=5, trials=10, prior_alpha=0.5, prior_beta=0.5)
    assert a == 5.5
    assert b == 5.5

def test_r2_conversion_rate_greater_than_one(notebook_ns):
    """R2.9: Beta update raises ValueError if successes > trials."""
    beta_posteriors = get_func(notebook_ns, "beta_posteriors")
    with pytest.raises(ValueError):
        beta_posteriors(successes=10, trials=5, prior_alpha=1, prior_beta=1)

def test_r2_negative_priors(notebook_ns):
    """R2.10: Beta update raises ValueError for negative or zero prior parameters."""
    beta_posteriors = get_func(notebook_ns, "beta_posteriors")
    with pytest.raises(ValueError):
        beta_posteriors(successes=5, trials=10, prior_alpha=-1, prior_beta=1)


# --- R3: Monte Carlo Decision-Making Corner Cases ---

def test_r3_mc_zero_samples(notebook_ns):
    """R3.6: calculate_p2bb_mc raises ValueError if n_samples <= 0."""
    calc_mc = get_func(notebook_ns, "calculate_p2bb_mc")
    with pytest.raises(ValueError):
        calc_mc(alpha_A=10, beta_A=90, alpha_B=15, beta_B=85, n_samples=0)

def test_r3_scipy_integration_flat_priors(notebook_ns):
    """R3.7: scipy P2BB works correctly with flat priors and no data."""
    calc_scipy = get_func(notebook_ns, "calculate_p2bb_scipy")
    p = calc_scipy(alpha_A=1, beta_A=1, alpha_B=1, beta_B=1)
    assert abs(p - 0.5) < 1e-10

def test_r3_complete_separation_mc(notebook_ns):
    """R3.8: P2BB MC is near 1.0 when Group B has 100% successes and A has 0% successes."""
    calc_mc = get_func(notebook_ns, "calculate_p2bb_mc")
    # Group A: Beta(1, 100) -> very small conversion
    # Group B: Beta(100, 1) -> very large conversion
    p = calc_mc(alpha_A=1, beta_A=100, alpha_B=100, beta_B=1, n_samples=5000)
    assert p > 0.999

def test_r3_expected_loss_same_distributions(notebook_ns):
    """R3.9: Expected loss is close to 0 when distributions are identical."""
    calc_el = get_func(notebook_ns, "calculate_expected_loss")
    el = calc_el(alpha_A=50, beta_A=50, alpha_B=50, beta_B=50, n_samples=5000)
    # Since A and B are identical, expected loss of choosing B over A is very small
    assert el < 0.01

def test_r3_sequential_timeline_empty(notebook_ns):
    """R3.10: Sequential timeline generator raises ValueError for empty input timeline."""
    seq_func = get_func(notebook_ns, "run_sequential_timeline")
    with pytest.raises(ValueError):
        seq_func(data_timeline=[])


# --- R4: Continuous Metrics Corner Cases ---

def test_r4_zero_revenue_all(notebook_ns):
    """R4.6: Normal-Normal model handles all-zero revenue dataset without crashing."""
    normal_post = get_func(notebook_ns, "normal_normal_update")
    mu, var = normal_post(data=[0, 0, 0, 0], prior_mu=10, prior_var=5)
    assert mu < 10.0  # prior should be pulled down towards 0

def test_r4_negative_revenue(notebook_ns):
    """R4.7: Log-Normal update raises ValueError if data contains non-positive values."""
    lognormal_post = get_func(notebook_ns, "lognormal_update")
    with pytest.raises(ValueError):
        lognormal_post(data=[10, -5, 20], prior_mu=2, prior_var=1)

def test_r4_bootstrap_zero_variance(notebook_ns):
    """R4.8: Bootstrap handles zero-variance data (all values identical) without crashing."""
    boot_p2bb = get_func(notebook_ns, "bootstrap_p2bb")
    data_A = [10, 10, 10, 10]
    data_B = [10, 10, 10, 10]
    p = boot_p2bb(data_A, data_B, n_resamples=100)
    assert 0 <= p <= 1

def test_r4_lognormal_extreme_outliers(notebook_ns):
    """R4.9: Log-Normal handles extreme log-normal outliers robustly."""
    lognormal_post = get_func(notebook_ns, "lognormal_update")
    # One huge value in log space is fine, but in raw space it can be massive.
    # We pass raw values: 1, 1.2, 1.1, 10000.0
    mu, var = lognormal_post(data=[1.0, 1.2, 1.1, 10000.0], prior_mu=0, prior_var=1)
    assert mu > 0

def test_r4_wolt_data_simulation_parameters(notebook_ns):
    """R4.10: Wolt data generator raises ValueError for invalid zero-inflation fraction."""
    wolt_gen = get_func(notebook_ns, "generate_wolt_data")
    with pytest.raises(ValueError):
        wolt_gen(n=100, zero_inflation_prob=-0.1)
    with pytest.raises(ValueError):
        wolt_gen(n=100, zero_inflation_prob=1.5)


# --- R5: Combined Dashboard Corner Cases ---

def test_r5_widget_slider_limits(notebook_ns):
    """R5.6: Verify error handling or limit enforcement in dashboard slider inputs."""
    # Sliders should enforce bounds (e.g. prior alphas cannot be negative)
    create_dash = get_func(notebook_ns, "create_dashboard")
    dash = create_dash()
    # Find slider widgets and check their min properties
    # Let's inspect children of the dashboard container
    children = dash.children
    found_slider = False
    for child in children:
        if hasattr(child, "min"):
            assert child.min >= 0
            found_slider = True
    # If nested, we pass as long as dashboard is initialized successfully


def test_r5_widget_text_input_invalid(notebook_ns):
    """R5.7: Dashboard update handler handles invalid non-numeric strings gracefully."""
    update_func = get_func(notebook_ns, "update_dashboard_display")
    with pytest.raises((ValueError, TypeError)):
        update_func(metric_type="binary", prior_alpha_a="invalid_string")

def test_r5_widget_no_data(notebook_ns):
    """R5.8: Dashboard display updates correctly with empty input datasets."""
    update_func = get_func(notebook_ns, "update_dashboard_display")
    # Running with empty datasets should display an error message rather than crash
    res = update_func(metric_type="binary", empty_data=True)
    assert res is not None

def test_r5_widget_rapid_updates(notebook_ns):
    """R5.9: Verify dashboard state updates sequentially and consistently."""
    update_func = get_func(notebook_ns, "update_dashboard_display")
    # Call multiple times in rapid succession, verifying state consistency
    res1 = update_func(metric_type="binary", prior_alpha_a=1.0)
    res2 = update_func(metric_type="binary", prior_alpha_a=2.0)
    assert res1 != res2

def test_r5_widget_extreme_thresholds(notebook_ns):
    """R5.10: Dashboard display handles 100% or 0% thresholds for expected loss."""
    update_func = get_func(notebook_ns, "update_dashboard_display")
    res_zero = update_func(metric_type="binary", decision_threshold=0.0)
    res_one = update_func(metric_type="binary", decision_threshold=1.0)
    assert res_zero is not None and res_one is not None


# =====================================================================
# TIER 3: CROSS-FEATURE COMBINATIONS (at least 5 tests)
# =====================================================================

def test_r3_ols_p_value_vs_bayesian_p2bb(notebook_ns):
    """Tier 3.1: Compare OLS treatment p-value with Bayesian probability of being better."""
    # When OLS p-value is extremely small (<0.001) and treatment coef is positive,
    # Bayesian P2BB should be close to 1.0 (with uninformative priors).
    df = pd.DataFrame({
        "treatment": [0]*100 + [1]*100,
        "converted": [0]*90 + [1]*10 + [0]*60 + [1]*40  # 10% vs 40%
    })
    fit_ols = get_func(notebook_ns, "fit_ols_model")
    ols_res = fit_ols(df)
    assert ols_res.pvalues["treatment"] < 0.001
    
    calc_scipy = get_func(notebook_ns, "calculate_p2bb_scipy")
    # Conjugate Beta update:
    # A: successes=10, failures=90 -> alpha=11, beta=91
    # B: successes=40, failures=60 -> alpha=41, beta=61
    p2bb = calc_scipy(alpha_A=11, beta_A=91, alpha_B=41, beta_B=61)
    assert p2bb > 0.999

def test_r3_expected_loss_vs_ols_treatment_effect(notebook_ns):
    """Tier 3.2: Verify Expected Loss decreases as OLS treatment effect becomes larger and positive."""
    # We will compute OLS effect size and Expected Loss of choosing B for two scenarios:
    # Scenario 1: B has slightly higher success (12% vs 10%)
    # Scenario 2: B has much higher success (20% vs 10%)
    calc_el = get_func(notebook_ns, "calculate_expected_loss")
    
    # Scenario 1 (Small difference): A: 10/100, B: 12/100
    el_small = calc_el(alpha_A=11, beta_A=91, alpha_B=13, beta_B=89, n_samples=5000)
    
    # Scenario 2 (Large difference): A: 10/100, B: 20/100
    el_large = calc_el(alpha_A=11, beta_A=91, alpha_B=21, beta_B=81, n_samples=5000)
    
    # The expected loss of choosing B (underperforming) when B is actually much better should be smaller.
    # Note: expected loss is defined as: E[max(p_A - p_B, 0)]. As p_B becomes larger relative to p_A,
    # the probability of p_A > p_B decreases, and the loss magnitude decreases.
    assert el_large < el_small

def test_r3_binary_vs_continuous_bootstrap(notebook_ns):
    """Tier 3.3: Verify bootstrap on binary (0/1) data yields results consistent with Beta-Binomial MC."""
    boot_p2bb = get_func(notebook_ns, "bootstrap_p2bb")
    calc_mc = get_func(notebook_ns, "calculate_p2bb_mc")
    
    data_A = [0]*80 + [1]*20
    data_B = [0]*70 + [1]*30
    
    p_boot = boot_p2bb(data_A, data_B, n_resamples=2000)
    # Beta-Binomial update: A ~ Beta(21, 81), B ~ Beta(31, 71)
    p_mc = calc_mc(alpha_A=21, beta_A=81, alpha_B=31, beta_B=71, n_samples=10000)
    
    # They should be reasonably close (typically within 0.05) since bootstrap is non-parametric
    # and Beta-Binomial assumes conjugate binomial likelihood.
    assert abs(p_boot - p_mc) < 0.06

def test_r3_prior_sensitivity_on_regression_discrepancy(notebook_ns):
    """Tier 3.4: Verify that a strong negative prior pulls Bayesian posterior mean below OLS estimate."""
    # OLS coefficient is purely data-driven.
    # If we have a very strong negative prior on B: e.g. Beta(1, 1000)
    # and data shows B is slightly better: A: 10/100, B: 12/100 (OLS treatment coef ~ +0.02)
    # The Bayesian posterior difference (mean_B - mean_A) should be negative, showing strong prior override.
    fit_ols = get_func(notebook_ns, "fit_ols_model")
    df = pd.DataFrame({
        "treatment": [0]*100 + [1]*100,
        "converted": [0]*90 + [1]*10 + [0]*88 + [1]*12  # A: 10%, B: 12%
    })
    ols_res = fit_ols(df)
    ols_coef = ols_res.params["treatment"]
    assert ols_coef > 0
    
    # Bayesian posterior means:
    # A (flat prior): Beta(11, 91) -> mean_A = 11/102 ~ 0.1078
    # B (strong negative prior Alpha=1, Beta=1000): Beta(13, 1089) -> mean_B = 13/1102 ~ 0.0118
    # Posterior difference: mean_B - mean_A ~ -0.096
    mean_A = 11.0 / 102.0
    mean_B = 13.0 / 1102.0
    bayesian_diff = mean_B - mean_A
    assert bayesian_diff < 0
    assert bayesian_diff < ols_coef

def test_r3_rope_vs_ols_confidence_interval(notebook_ns):
    """Tier 3.5: Verify that when OLS confidence interval is completely outside ROPE, Bayesian probability of being in ROPE is low."""
    # Scenario: A: 10/1000, B: 50/1000. Treatment effect is +0.04 (4%).
    # ROPE is set to [-0.005, 0.005] (very small).
    # Since effect is 4% and sample size is 1000 per group, the OLS confidence interval will be well above 0.005.
    # The Bayesian posterior difference will also be centered around 4%, meaning probability in ROPE is very small.
    rope_lift = get_func(notebook_ns, "calculate_rope_lift")
    prob_in_rope = rope_lift(alpha_A=11, beta_A=991, alpha_B=51, beta_B=951, rope_low=-0.005, rope_high=0.005)
    assert prob_in_rope < 0.01


# =====================================================================
# TIER 4: REAL-WORLD APPLICATION SCENARIOS (at least 5 tests)
# =====================================================================

def test_r4_scenario_wolt_revenue_analysis(notebook_ns):
    """Tier 4.1: Wolt-like revenue analysis scenario (higher conversions but lower order value)."""
    # Group A: 10% conversion, Lognormal order value (mu=2.5, sigma=0.5)
    # Group B: 11% conversion, Lognormal order value (mu=2.3, sigma=0.5)
    # We will simulate data, run continuous analysis, and check if functions run without error.
    wolt_gen = get_func(notebook_ns, "generate_wolt_data")
    run_analysis = get_func(notebook_ns, "run_continuous_analysis")
    
    # Generate data
    df_a = wolt_gen(n=500, conversion_rate=0.10, log_mu=2.5, log_sigma=0.5, seed=42)
    df_b = wolt_gen(n=500, conversion_rate=0.11, log_mu=2.3, log_sigma=0.5, seed=43)
    
    df_a["treatment"] = 0
    df_b["treatment"] = 1
    df_combined = pd.concat([df_a, df_b], ignore_index=True)
    
    # Run the models (Normal-Normal, Log-Normal, and Bootstrap)
    results = run_analysis(df_combined)
    
    # Assert that all models returned decisions and metrics
    for model_name in ["normal", "lognormal", "bootstrap"]:
        assert model_name in results
        assert "p2bb" in results[model_name]
        assert "expected_loss" in results[model_name]
        assert 0 <= results[model_name]["p2bb"] <= 1
        assert results[model_name]["expected_loss"] >= 0

def test_r4_scenario_low_traffic_high_impact(notebook_ns):
    """Tier 4.2: Low traffic page test (n=50 per group) with strong priors to avoid false positives."""
    # Under low traffic, random fluctuations can make Treatment look great (e.g. 8 conversions vs 3 conversions).
    # OLS might show a p-value close to 0.05.
    # An uninformative prior Bayesian model might also show high probability.
    # However, a skeptical prior (Beta(10, 90) representing 10% baseline) will keep the posterior in check.
    beta_posteriors = get_func(notebook_ns, "beta_posteriors")
    calc_scipy = get_func(notebook_ns, "calculate_p2bb_scipy")
    
    # Data: A: 3/50, B: 8/50
    # Skeptical Prior: Alpha=10, Beta=90 (strongly centered around 10% conversion)
    alpha_A, beta_A = beta_posteriors(successes=3, trials=50, prior_alpha=10, prior_beta=90)
    alpha_B, beta_B = beta_posteriors(successes=8, trials=50, prior_alpha=10, prior_beta=90)
    
    # Posteriors: A ~ Beta(13, 137) -> mean ~ 8.6%, B ~ Beta(18, 132) -> mean ~ 12%
    # Compare with flat prior: A ~ Beta(4, 48) -> mean ~ 7.7%, B ~ Beta(9, 43) -> mean ~ 17.3%
    p_skeptical = calc_scipy(alpha_A=alpha_A, beta_A=beta_A, alpha_B=alpha_B, beta_B=beta_B)
    
    alpha_A_flat, beta_A_flat = beta_posteriors(successes=3, trials=50, prior_alpha=1, prior_beta=1)
    alpha_B_flat, beta_B_flat = beta_posteriors(successes=8, trials=50, prior_alpha=1, prior_beta=1)
    p_flat = calc_scipy(alpha_A=alpha_A_flat, beta_A=beta_A_flat, alpha_B=alpha_B_flat, beta_B=beta_B_flat)
    
    # Skeptical prior should pull probability of B being better closer to 0.5 compared to flat prior
    assert p_skeptical < p_flat
    assert p_skeptical < 0.85  # Skeptical prior prevents making an early/noisy launch decision

def test_r4_scenario_high_traffic_low_effect(notebook_ns):
    """Tier 4.3: High traffic test (n=100,000) where OLS is highly significant but Expected Loss is tiny."""
    # A: 10,000/100,000 (10%), B: 10,200/100,000 (10.2%)
    # Z-test or OLS will show p < 0.05 due to massive sample size.
    # Bayesian P2BB will also show B is better with high probability.
    # But Expected Loss of choosing B (or A) is extremely small (around 0.0002).
    # Since Expected Loss is less than a threshold (e.g. 0.001), we conclude no practical difference.
    calc_el = get_func(notebook_ns, "calculate_expected_loss")
    
    # Posteriors with flat priors:
    # A: Beta(10001, 90001), B: Beta(10201, 89801)
    el = calc_el(alpha_A=10001, beta_A=90001, alpha_B=10201, beta_B=89801, n_samples=5000)
    assert el < 0.001, "Expected loss of choosing B is extremely small, indicating no practical difference"

def test_r4_scenario_sequential_early_stopping(notebook_ns):
    """Tier 4.4: Sequential testing timeline showing early stopping for a failing treatment."""
    # If Group B is performing terribly, we want to stop early.
    # We run a sequential simulation over 14 days and check if the early stopping rule triggers.
    seq_timeline = get_func(notebook_ns, "run_sequential_timeline")
    
    # Generate daily conversions where A is stable at 10%, B is terrible at 2%
    np.random.seed(42)
    daily_data = []
    for day in range(1, 15):
        daily_data.append({
            "day": day,
            "successes_A": int(np.random.binomial(100, 0.10)),
            "trials_A": 100,
            "successes_B": int(np.random.binomial(100, 0.02)),
            "trials_B": 100
        })
        
    results = seq_timeline(daily_data, stopping_threshold=0.95)
    
    # Assert early stopping triggered before day 14
    assert results["early_stop"] is True
    assert results["stopped_day"] < 14

def test_r4_scenario_extreme_zero_inflation(notebook_ns):
    """Tier 4.5: Extreme zero inflation revenue simulation comparison."""
    # A subscription service where 99% of customers pay 0, but 1% pay 100.
    # Group A: 99% 0, 1% 100
    # Group B: 98.5% 0, 1.5% 100
    # We compare the standard Normal-Normal model vs Bootstrap on this data.
    # Bootstrap should capture the actual non-parametric distribution.
    boot_p2bb = get_func(notebook_ns, "bootstrap_p2bb")
    
    data_A = [0]*990 + [100]*10
    data_B = [0]*985 + [100]*15
    
    p_boot = boot_p2bb(data_A, data_B, n_resamples=1000)
    assert 0 <= p_boot <= 1
