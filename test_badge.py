# test_badge.py
from __future__ import annotations

import traceback

try:
    import requests
except ImportError:
    requests = None

from science_client import ScienceClient
from session_extract import open_discord_web_for_token


def main() -> None:
    print("=" * 50)
    print("SB3 Badge Spoof Test")
    print("=" * 50)

    if not requests:
        print("ERROR: requests is not installed")
        print("Run: py -m pip install requests")
        return

    print("[1] Opening Discord WebView...")
    print("    -> Login in the window if needed")
    print("    -> Wait until extraction finishes")

    session = open_discord_web_for_token(timeout_seconds=180)
    auth = (session.get("authorization") or "").strip()
    cookie = (session.get("cookie") or "").strip()

    print("[1] WebView finished")
    print("    session keys:", list(session.keys()))

    if not auth:
        print("FAILED: could not extract token")
        print("    raw session =", session)
        return

    print("[2] Token extracted")
    print("    starts with:", auth[:30] + ("..." if len(auth) > 30 else ""))
    print("    length:", len(auth))

    if auth.startswith("{") or "locale" in auth:
        print("FAILED: extracted value is NOT a Discord token")
        return

    print("[3] Fetching analytics_token...")
    client = ScienceClient(auth, cookie=cookie)
    try:
        client.fetch_analytics_token()
    except Exception as e:
        print("FAILED analytics_token:", e)
        print("Check Discord Privacy setting:")
        print("Settings -> Privacy & Safety")
        print("-> Use data to personalize my Discord experience = ON")
        return

    print("    analytics_token OK")

    print("[4] Loading 5 detectable games...")
    try:
        games_raw = requests.get(
            "https://discord.com/api/v10/applications/detectable",
            headers={"User-Agent": "SB3Test/1.0"},
            timeout=20,
        ).json()
    except Exception as e:
        print("FAILED loading games:", e)
        return

    sample = [{"id": g["id"], "name": g.get("name")} for g in games_raw[:5] if g.get("id")]
    print("    games:", [g.get("name") for g in sample])

    if not sample:
        print("FAILED: no games found")
        return

    print("[5] Sending science events (1 hour test)...")
    try:
        batches = client.claim_playtime(sample, hours_per_game=1.0)
        print("SUCCESS")
        print("    batches sent:", batches)
        print("    games:", len(sample))
        print("Note: badges may take 24-72 hours.")
    except Exception as e:
        print("FAILED science post:", e)
        traceback.print_exc()


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print("CRASH:", e)
        traceback.print_exc()

    print()
    print("=" * 50)
    input("Press Enter to exit...")
