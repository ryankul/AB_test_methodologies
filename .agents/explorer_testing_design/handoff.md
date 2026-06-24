# Handoff Report: E2E Test Suite Design
**Role**: Explorer for E2E testing design
**Working Directory**: `C:\Users\erhan\Documents\GitHub\AB_testing_practices\.agents\explorer_testing_design\`

---

## 1. Observation

During the read-only investigation, the following exact paths, commands, and outputs were observed:

1. **Python Environment & Imports**:
   - Running command `python -c "import pytest, nbconvert, nbformat, ipywidgets, statsmodels, scipy, numpy; print('Success')"` failed with exit code 1. Verbatim output:
     `ModuleNotFoundError: No module named 'pytest'`
   - Running command `Get-Command python; python -m pip list` yielded the following package list:
     - `nbconvert` (7.17.1)
     - `nbformat` (5.10.4)
     - `ipywidgets` (8.1.8)
     - `statsmodels` (0.14.4)
     - `scipy` (1.15.2)
     - `numpy` (1.26.4)
     - `pytest` is **missing** from the output.
   - Individual import checks confirmed successful imports for all other packages:
     - `python -c "import nbconvert; print('nbconvert: OK')"` -> `nbconvert: OK`
     - `python -c "import nbformat; print('nbformat: OK')"` -> `nbformat: OK`
     - `python -c "import ipywidgets; print('ipywidgets: OK')"` -> `ipywidgets: OK`
     - `python -c "import statsmodels; print('statsmodels: OK')"` -> `statsmodels: OK`
     - `python -c "import scipy; print('scipy: OK')"` -> `scipy: OK`
     - `python -c "import numpy; print('numpy: OK')"` -> `numpy: OK`

2. **Project Workspace Structure**:
   - `list_dir` on the project root `C:\Users\erhan\Documents\GitHub\AB_testing_practices` shows:
     - `.agents` (directory)
     - `ORIGINAL_REQUEST.md` (file)
     - `ab test analysis using regression.ipynb` (file)
     - `cuped_methodology.ipynb` (file)
   - The target notebook `bayesian_ab_testing_guide.ipynb` **does not exist yet**.

3. **Requirement Specifications**:
   - The orchestrator plan at `.agents/orchestrator/plan.md` defines the architectural components and interface contracts (R1 to R5) and expected output variables (`df_binary`, `df_continuous`, `ols_binary`, `ols_continuous`, etc.).

---

## 2. Logic Chain

1. **Test Runner Mechanics**:
   - To test the notebook's internal logic, calculations, and functions, we need a pytest harness. Using `nbconvert`'s `ExecutePreprocessor` is insufficient because it runs the notebook in a separate kernel process, making variables inaccessible to the pytest process.
   - By reading the notebook using `nbformat`, extracting code from code cells, and executing it using Python's `exec()` function in a shared dictionary, we can run all code in the test process and expose its namespace directly as Python objects.
   - To make this robust, line and cell magics (e.g. `%matplotlib inline`, `%%time`) and shell commands (e.g. `!pip install`) must be commented out or stripped before execution to prevent `SyntaxError` during `exec()`.
   - The namespace must be pre-populated with Jupyter-specific globals like `display()` and `get_ipython()` to prevent `NameError`.
   - Setting the matplotlib backend to a non-interactive one (like `'Agg'`) prevents the notebook from opening blocking GUI windows during test runs, which would crash or hang CI/CD environments.

2. **Graceful Degradation**:
   - Since `bayesian_ab_testing_guide.ipynb` does not exist yet, the fixture must gracefully call `pytest.skip()` rather than raising an unhandled exception. This ensures that the test runner passes (with skipped tests) rather than failing before the implementation starts.

3. **Test Case Structuring**:
   - We structured the test cases into 4 Tiers, mapping specifically to the requirements R1-R5 (OLS, Bayesian Foundations, Monte Carlo, Continuous Revenue, Dashboard) and their edge cases, cross-features, and scenarios. This ensures 100% contract compliance and high-quality verification.

---

## 3. Caveats

- **Matplotlib GUI Side Effects**: If matplotlib is imported within the notebook and sets its backend after our conftest executes, it could override the `'Agg'` backend. The conftest sets it before notebook execution, which is generally sufficient.
- **State Mutation**: Since all cells run in a single global namespace (`exec()`), variables mutated in later cells will overwrite earlier values. This is by design, matching Jupyter's notebook execution behavior, but means test cases for early variables (like `df_binary`) will inspect their state at the end of the entire notebook's run.
- **Skipped Test Assumption**: The E2E tests assume the notebook's functions (e.g. `beta_posteriors`, `calculate_p2bb_mc`, etc.) follow the exact name and signature defined in the tests. If the implementer uses different signatures, the tests will fail, which is correct for contract enforcement.

---

## 4. Conclusion

The testing infrastructure design is complete and documented.
1. The package check shows that `pytest` is the only missing package. All other packages (`nbconvert`, `nbformat`, `ipywidgets`, `statsmodels`, `scipy`, `numpy`) are installed.
2. The robust E2E test runner has been designed and saved to our working directory:
   - Proposed conftest: `C:\Users\erhan\Documents\GitHub\AB_testing_practices\.agents\explorer_testing_design\proposed_conftest.py`
   - Proposed test suite: `C:\Users\erhan\Documents\GitHub\AB_testing_practices\.agents\explorer_testing_design\proposed_test_notebook.py`
   - Proposed test infra docs: `C:\Users\erhan\Documents\GitHub\AB_testing_practices\.agents\explorer_testing_design\proposed_TEST_INFRA.md`
3. A 60-test case matrix has been designed and implemented in the proposed test suite, spanning:
   - Tier 1: Feature Coverage (25 tests)
   - Tier 2: Boundary & Corner Cases (25 tests)
   - Tier 3: Cross-Feature Combinations (5 tests)
   - Tier 4: Real-World Application Scenarios (5 tests)

### Recommended Implementation Steps:
1. **Environment Setup**: Install `pytest` in the current environment using:
   ```powershell
   python -m pip install pytest
   ```
2. **Deploy Test Runner**: Create `tests/conftest.py` and `tests/test_notebook.py` in the workspace using the contents of `proposed_conftest.py` and `proposed_test_notebook.py`.
3. **Deploy Infrastructure Docs**: Copy `proposed_TEST_INFRA.md` to `TEST_INFRA.md` in the project root.
4. **Notebook Development**: Develop the notebook `bayesian_ab_testing_guide.ipynb` ensuring it exposes the variables and functions defined in the interface contract.
5. **Continuous Verification**: Periodically run `pytest` to watch the tests transition from skipped (if notebook is missing) to failing (as variables/functions are introduced but incomplete) to fully passing.

---

## 5. Verification Method

To verify the test suite design:
1. Install `pytest` via pip.
2. Create the directory `tests/` in the project root.
3. Write the proposed `conftest.py` and `test_notebook.py` contents to that directory.
4. Run `pytest` from the root directory.
5. **Expected result**: Pytest should run successfully, find 60 tests, and mark them all as **SKIPPED** because `bayesian_ab_testing_guide.ipynb` does not exist yet.
6. Create an empty `bayesian_ab_testing_guide.ipynb` in the root.
7. Run `pytest`.
8. **Expected result**: Pytest should skip the suite because the notebook contains no code cells.
9. Create a code cell in the notebook containing a syntax error.
10. Run `pytest`.
11. **Expected result**: Pytest should **FAIL** the test run at the conftest execution stage, pointing to the syntax error in the notebook.
