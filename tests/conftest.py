import os
import sys
import pytest
import nbformat

# Pre-emptively configure matplotlib to use a non-interactive backend (Agg).
# This prevents GUI windows from opening during E2E test runs, which is
# critical for headless/CI systems and prevents blockages.
try:
    import matplotlib
    matplotlib.use("Agg")
except ImportError:
    pass

@pytest.fixture(scope="session")
def notebook_path():
    """
    Returns the absolute path to the target Jupyter Notebook.
    """
    # Assuming tests/conftest.py, the notebook resides in the project root (parent directory).
    project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(project_root, "bayesian_ab_testing_guide.ipynb")

@pytest.fixture(scope="session")
def notebook_ns(notebook_path):
    """
    Executes the notebook bayesian_ab_testing_guide.ipynb cell by cell in a
    shared namespace and returns the namespace dictionary containing all
    variables, functions, and imports defined in the notebook.
    
    If the notebook file does not exist, the test run is skipped gracefully.
    If execution fails, pytest.fail is invoked to mark the suite as failed.
    """
    # 1. Graceful check for notebook existence
    if not os.path.exists(notebook_path):
        pytest.skip(f"Notebook file not found at {notebook_path}. Skipping E2E test suite.")
        
    # 2. Read the notebook content
    try:
        with open(notebook_path, "r", encoding="utf-8") as f:
            nb = nbformat.read(f, as_version=4)
    except Exception as e:
        pytest.fail(f"Failed to read notebook file: {e}")
        
    # 3. Check if the notebook is empty
    code_cells = [cell for cell in nb.cells if cell.cell_type == "code"]
    if not code_cells:
        pytest.skip("Notebook is empty or contains no code cells. Skipping E2E test suite.")
        
    # 4. Initialize namespace with mock globals typically present in Jupyter but missing in raw exec()
    try:
        from IPython.display import display
    except ImportError:
        def display(*args, **kwargs):
            pass

    class MockIPython:
        def run_line_magic(self, *args, **kwargs):
            pass
        def run_cell_magic(self, *args, **kwargs):
            pass
        def system(self, *args, **kwargs):
            pass

    def dummy_get_ipython():
        return MockIPython()

    ns = {
        "UNDER_TEST": True,       # Allows notebook to detect test mode and reduce data sizes/samples
        "display": display,       # Inject display helper
        "get_ipython": dummy_get_ipython # Inject IPy helper
    }
    
    # 5. Execute code cells sequentially
    for idx, cell in enumerate(nb.cells):
        if cell.cell_type == "code":
            code = cell.source
            if not code.strip():
                continue
                
            # Preprocess code to comment out Jupyter magics and shell escapes
            cleaned_lines = []
            for line in code.splitlines():
                stripped = line.strip()
                if stripped.startswith("%") or stripped.startswith("!"):
                    cleaned_lines.append(f"# {line}")
                else:
                    cleaned_lines.append(line)
            cleaned_code = "\n".join(cleaned_lines)
            
            try:
                # Execute in the session context namespace
                exec(cleaned_code, ns, ns)
            except Exception as e:
                pytest.fail(
                    f"Notebook execution failed at cell #{idx + 1}.\n"
                    f"--- Source Code ---\n{code}\n"
                    f"-------------------\nError: {e}"
                )
                
    return ns
