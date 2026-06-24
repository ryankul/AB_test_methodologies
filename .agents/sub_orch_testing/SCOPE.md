# Scope: E2E Test Suite Setup

## Architecture
- The test suite is designed as an opaque-box test runner for `bayesian_ab_testing_guide.ipynb`.
- We will use a pytest-based harness that executes the notebook programmatically (e.g., using `nbconvert`'s `ExecutePreprocessor` or cell code extraction) and runs assertions on the environment state or expected outputs.
- Minimum 60 test cases structured across 4 tiers as specified in the project requirements.

## Milestones
| # | Name | Scope | Dependencies | Status |
|---|------|-------|-------------|--------|
| 1 | Design | Design E2E test cases, harness and write TEST_INFRA.md | None | DONE |
| 2 | Implementation | Implement tests in tests/test_notebook.py and tests/conftest.py | 1 | DONE |
| 3 | Liveness Verification | Run tests and check that they fail or skip correctly, publish TEST_READY.md | 2 | DONE |
| 4 | Completion | Final updates and handoff | 3 | DONE |

## Interface Contracts
- The test suite should verify the presence and properties of the variables and functions defined in `PROJECT.md`.
- Inputs: `bayesian_ab_testing_guide.ipynb`
- Outputs: `TEST_INFRA.md`, `TEST_READY.md`, `tests/test_notebook.py`
