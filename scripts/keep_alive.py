"""
Keep-alive script for the Render-hosted Monsoon Intelligence FastAPI backend.

Usage:
    python scripts/keep_alive.py
    python scripts/keep_alive.py --interval 600 --url https://monsoon-forcasting.onrender.com/
"""

import argparse
import signal
import sys
import time
from datetime import datetime
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_URL = "https://monsoon-forcasting.onrender.com/"
DEFAULT_INTERVAL_SECONDS = 600  # 10 minutes (Render spins down after 15 min)
REQUEST_TIMEOUT_SECONDS = 30


def ping_backend(url: str, timeout: int = REQUEST_TIMEOUT_SECONDS) -> tuple[bool, str]:
    """Send a GET request to the backend health endpoint and return (ok, detail)."""
    req = Request(url, method="GET", headers={"User-Agent": "MonsoonAI-KeepAlive/1.0"})
    try:
        with urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", errors="replace").strip()
            return 200 <= resp.status < 300, f"HTTP {resp.status} - {body}"
    except HTTPError as exc:
        return False, f"HTTP {exc.code} - {exc.reason}"
    except URLError as exc:
        return False, f"Network error - {exc.reason}"
    except Exception as exc:
        return False, f"Unexpected error - {exc}"


def main() -> int:
    parser = argparse.ArgumentParser(description="Keep Render backend awake with periodic pings.")
    parser.add_argument("--url", default=DEFAULT_URL, help="Target health endpoint URL")
    parser.add_argument(
        "--interval",
        type=int,
        default=DEFAULT_INTERVAL_SECONDS,
        help="Seconds between pings (default: 600)",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Send a single ping and exit",
    )
    args = parser.parse_args()

    running = True

    def handle_signal(signum, frame):
        nonlocal running
        running = False
        print("\nStopping keep-alive script.")

    signal.signal(signal.SIGINT, handle_signal)
    signal.signal(signal.SIGTERM, handle_signal)

    print(f"Starting keep-alive monitor for {args.url} every {args.interval}s")
    while running:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ok, detail = ping_backend(args.url)
        status_label = "OK" if ok else "WARN"
        print(f"[{timestamp}] [{status_label}] {detail}", flush=True)

        if args.once:
            return 0 if ok else 1

        # Sleep in 1-second increments so Ctrl+C exits promptly
        for _ in range(max(1, args.interval)):
            if not running:
                break
            time.sleep(1)

    return 0


if __name__ == "__main__":
    sys.exit(main())
