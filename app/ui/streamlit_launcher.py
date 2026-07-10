"""CLI launcher for the Streamlit web UI."""
import subprocess
import sys
from pathlib import Path


def main() -> None:
    app_path = Path(__file__).parent / "streamlit_app.py"
    sys.exit(
        subprocess.call(
            [sys.executable, "-m", "streamlit", "run", str(app_path)] + sys.argv[1:]
        )
    )


if __name__ == "__main__":
    main()
