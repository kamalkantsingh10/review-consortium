import subprocess
import sys


def test_import_contracts():
    """AD-1 layers and the AD-8 ban on core.display for the request path."""
    out = subprocess.run([sys.executable, "-m", "importlinter.cli", "lint"], capture_output=True, text=True)
    if out.returncode != 0 and "No module named" in out.stderr:
        out = subprocess.run(["lint-imports"], capture_output=True, text=True)
    assert out.returncode == 0, out.stdout + out.stderr
