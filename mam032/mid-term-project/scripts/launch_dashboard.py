"""Start EcoWatt or reuse its healthy local server without a port conflict."""

from __future__ import annotations

import argparse
import sys
import webbrowser
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]


def server_is_ready(port: int) -> bool:
    """Check the Streamlit health endpoint on the dedicated local port."""
    try:
        with urlopen(f"http://127.0.0.1:{port}/_stcore/health", timeout=1) as response:
            return response.status == 200 and response.read(32).strip() == b"ok"
    except (OSError, URLError):
        return False


def main(argv: list[str] | None = None) -> int:
    """Reuse the current dashboard or start Streamlit with the correct entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8512)
    parser.add_argument("--open-browser", action="store_true")
    args = parser.parse_args(argv)
    if not 1024 <= args.port <= 65535:
        parser.error("Choose a local port from 1024 to 65535.")
    if server_is_ready(args.port):
        print("EcoWatt is already running. Opening the existing dashboard.", flush=True)
        print(f"URL: http://127.0.0.1:{args.port}/", flush=True)
        if args.open_browser:
            webbrowser.open(f"http://127.0.0.1:{args.port}/", new=2)
        return 0

    from streamlit.web import cli

    print("Starting EcoWatt. The dashboard will open when the server is ready.", flush=True)
    sys.argv = [
        "streamlit",
        "run",
        str(ROOT / "app.py"),
        "--server.address",
        "127.0.0.1",
        "--server.port",
        str(args.port),
        "--server.headless",
        "false" if args.open_browser else "true",
        "--server.fileWatcherType",
        "none",
    ]
    cli.main()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
