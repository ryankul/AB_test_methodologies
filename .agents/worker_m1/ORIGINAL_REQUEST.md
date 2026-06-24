## 2026-06-24T19:51:05Z

You are the Worker for the Bayesian A/B testing guide notebook implementation.
Your working directory is: C:\Users\erhan\Documents\GitHub\AB_testing_practices\.agents\worker_m1\
Your parent is: 2229bf84-0c2e-4eb2-8326-3d5bacb08746

Mission:
Implement the Jupyter Notebook `bayesian_ab_testing_guide.ipynb` at the project root satisfying requirements R1 to R5 and passing all E2E tests in `tests/test_notebook.py`.

Instructions:
1. Read the Explorer 1's analysis at C:\Users\erhan\Documents\GitHub\AB_testing_practices\.agents\explorer_m1_1\analysis.md which contains the exact function signatures, variable names, mathematical formulas, and code snippets.
2. Read the E2E tests at C:\Users\erhan\Documents\GitHub\AB_testing_practices\tests\test_notebook.py to ensure your implementation perfectly satisfies all test cases.
3. Write the notebook at C:\Users\erhan\Documents\GitHub\AB_testing_practices\bayesian_ab_testing_guide.ipynb. Format it as a valid JSON-based ipynb file containing both clean, educational Markdown text cells (ELI5 descriptions for all math concepts) and Python Code cells.
4. Set up a first cell containing the try-except auto-installer for: `numpy`, `pandas`, `scipy`, `matplotlib`, `seaborn`, `ipywidgets`, `statsmodels`.
5. Implement all required variables and functions:
   - Global variables: df_binary, df_continuous, ols_binary, ols_continuous, p2bb_binary_mc, p2bb_binary_scipy, expected_loss_binary, p2bb_normal, expected_loss_normal, p2bb_lognormal, expected_loss_lognormal, p2bb_bootstrap, expected_loss_bootstrap.
   - Functions: fit_ols_model, beta_posteriors, calculate_credible_interval, prior_sensitivity_analysis, jar_of_marbles_probability, calculate_p2bb_mc, calculate_p2bb_scipy, calculate_expected_loss, calculate_rope_lift, run_sequential_timeline, generate_wolt_data, normal_normal_update, lognormal_update, bootstrap_p2bb, run_continuous_analysis, create_dashboard, update_dashboard_display.
6. Support `UNDER_TEST = True` global variable in the execution namespace (injected by conftest.py) to dynamically scale down Monte Carlo draws and bootstrap resamples to prevent test timeouts.
7. Run the test suite using `pytest -v tests/test_notebook.py` to verify that all 60 tests pass.
8. Maintain a progress.md in your working directory C:\Users\erhan\Documents\GitHub\AB_testing_practices\.agents\worker_m1\ and write your handoff.md detailing build/test command results.
9. Send a handoff message to the parent (conversation ID 2229bf84-0c2e-4eb2-8326-3d5bacb08746) when done.

MANDATORY INTEGRITY WARNING:
DO NOT CHEAT. All implementations must be genuine. DO NOT hardcode test results, create dummy/facade implementations, or circumvent the intended task. A Forensic Auditor will independently verify your work. Integrity violations WILL be detected and your work WILL be rejected.
