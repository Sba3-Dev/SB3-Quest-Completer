# test_badge.py
from __future__ import annotations

import requests
from science_client import ScienceClient
from session_extract import open_discord_web_for_token


def main() -> None:
    print("[1] Opening Discord WebView... login if needed")
    session = open_discord_web_for_token(timeout_seconds=180)
    auth = (session.get("authorization") or "").strip()
    cookie = (session.get("cookie") or "").strip()

    if not auth:
        print("FAILED: could not extract token")
        print("session =", session)
        return

    print("[2] Token extracted")
    print("    starts with:", auth[:25] + "...")

    print("[3] Fetching analytics_token...")
    client = ScienceClient(auth, cookie=cookie)
    try:
        client.fetch_analytics_token()
    except Exception as e:
        print("FAILED analytics_token:", e)
        print("Make sure Privacy setting is ON:")
        print("Discord -> Settings -> Privacy & Safety")
        print("-> Use data to personalize my Discord experience")
        return
    print("    analytics_token OK")

    print("[4] Loading 5 detectable games for test...")
    games_raw = requests.get(
        "https://discord.com/api/v10/applications/detectable",
        headers={"User-Agent": "SB3Test/1.0"},
        timeout=20,
    ).json()
    sample = [{"id": g["id"], "name": g.get("name")} for g in games_raw[:5] if g.get("id")]
    print("    games:", [g.get("name") for g in sample])

    print("[5] Sending science events (1 hour test)...")
    try:
        batches = client.claim_playtime(sample, hours_per_game=1.0)
        print("SUCCESS")
        print("    batches sent:", batches)
        print("    games:", len(sample))
        print("Note: badges may take 24-72 hours to appear.")
    except Exception as e:
        print("FAILED science post:", e)


if __name__ == "__main__":
    main()
