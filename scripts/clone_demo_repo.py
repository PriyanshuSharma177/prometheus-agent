"""
PROMETHEUS — Clone Demo Codebase

Clones Flask repo as our test codebase. We use Flask because:
- Real-world, well-known Python codebase
- Small enough to index quickly (~200 .py files)
- Has rich git history for our deployment agent
- Has many resolved issues to test against

Usage:
    python scripts/clone_demo_repo.py
"""
import sys
import os
import stat
import shutil
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import DEMO_REPO_DIR, DEMO_REPO_URL, DEMO_REPO_NAME


def remove_readonly(func, path, _):
    """Error handler for shutil.rmtree on Windows read-only git files."""
    os.chmod(path, stat.S_IWRITE)
    func(path)


def clone():
    target = DEMO_REPO_DIR / DEMO_REPO_NAME

    if target.exists():
        print(f"Demo repo already exists at: {target}")
        choice = input("Delete and re-clone? (y/N): ").strip().lower()
        if choice == "y":
            print("Deleting existing repo...")
            shutil.rmtree(target, onerror=remove_readonly)
        else:
            print("Keeping existing repo.")
            return

    print(f"Cloning {DEMO_REPO_URL}")
    print(f"   -> {target}")
    print("   (limiting to last 100 commits for speed)")

    result = subprocess.run(
        ["git", "clone", "--depth", "100", DEMO_REPO_URL, str(target)],
        capture_output=True,
        text=True,
    )

    if result.returncode != 0:
        print(f"\nClone failed!\n{result.stderr}")
        sys.exit(1)

    # Count Python files
    py_files = list(target.rglob("*.py"))
    print(f"\nDone. {len(py_files)} Python files cloned.")
    print(f"Demo repo ready at: {target}")


if __name__ == "__main__":
    clone()
