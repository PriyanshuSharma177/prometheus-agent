"""
PROMETHEUS — UI Polish Verification

Checks the new design system is wired up correctly.

Usage:
    python scripts/verify_ui_polish.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))


PASS = "[PASS]"
FAIL = "[FAIL]"


def check(label, condition, fix=""):
    print(f"  {PASS if condition else FAIL}  {label}")
    if not condition and fix:
        print(f"          fix: {fix}")
    return condition


def main():
    print("\n" + "=" * 60)
    print("  PROMETHEUS — UI Polish Verification")
    print("=" * 60 + "\n")

    all_pass = True

    print("Files:")
    for f in ["ui/_helpers.py", "ui/app.py"]:
        all_pass &= check(f"  {f}", Path(f).is_file())

    print("\nDesign system in inject_css:")
    try:
        helpers_text = Path("ui/_helpers.py").read_text()
        markers = [
            ("CSS variables (:root)", ":root {"),
            ("Hero styling", ".prometheus-hero"),
            ("Agent flow visualization", ".agent-flow"),
            ("Demo card styling", ".demo-card"),
            ("Pillar cards", ".pillar-card"),
            ("Hides Streamlit toolbar", "stToolbar"),
            ("Primary button gradient", "linear-gradient"),
            ("Result card with hover", ".result-card:hover"),
            ("Metric card styling", "stMetric"),
        ]
        for label, marker in markers:
            all_pass &= check(f"  {label}", marker in helpers_text)
    except Exception as e:
        all_pass = False
        check(f"  helpers error: {e}", False)

    print("\nNew home page (ui/app.py):")
    try:
        app_text = Path("ui/app.py").read_text()
        markers = [
            ("Hero block with gradient", "prometheus-hero"),
            ("6-agent flow rendered", "agent-flow"),
            ("Pillar cards used", "pillar-card"),
            ("Demo card grid", "demo-card"),
            ("Best-run summary section", "Measured performance"),
            ("Replay section", "replay_demo"),
        ]
        for label, marker in markers:
            all_pass &= check(f"  {label}", marker in app_text)
    except Exception as e:
        all_pass = False
        check(f"  app.py error: {e}", False)

    print("\nBackwards compatibility:")
    try:
        helpers_text = Path("ui/_helpers.py").read_text()
        # Existing pages depend on these classes
        for cls in [".result-card", ".result-meta", ".similarity-pill"]:
            all_pass &= check(f"  {cls} still defined", cls in helpers_text)
    except Exception as e:
        all_pass = False
        check(f"  compat error: {e}", False)

    print("\n" + "=" * 60)
    if all_pass:
        print("  UI POLISH READY.")
        print("\n  Test it visually:")
        print("    streamlit run ui/app.py")
        print("\n  Other pages inherit the new styles automatically.")
        print("  Result cards everywhere now have hover states + amber accent.")
    else:
        print("  Some items failed. Re-extract the zip and try again.")
    print("=" * 60 + "\n")


if __name__ == "__main__":
    main()
