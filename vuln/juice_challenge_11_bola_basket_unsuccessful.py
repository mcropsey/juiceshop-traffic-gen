#!/usr/bin/env python3
"""
juice_challenge_11_bola_basket_unsuccessful.py — BOLA on baskets (attempted, unsuccessful).

Same flow as challenge 02: a legitimate user views their OWN basket (baseline),
then requests other basket ids with the same valid session. The difference: the
ids here are random guesses far outside the real id space, so the API rejects
every one (404, or 200 with null data) and no foreign basket contents are ever
returned. This is the "attacker knows the technique but cannot find a valid
foreign id" pattern — the attempt traffic is identical, the access fails.
Run: python3 juice_challenge_11_bola_basket_unsuccessful.py [--config path/to/juice_config.yaml]
"""
import argparse
import os
import random
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import juice_common as jc


def find_config():
    if os.path.exists("juice_config.yaml"):
        return "juice_config.yaml"
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "juice_config.yaml")


def main():
    ap = argparse.ArgumentParser(description="BOLA on other users' baskets (unsuccessful attempt)")
    ap.add_argument("--config", default=find_config())
    ap.add_argument("--count", type=int, default=5, help="number of guessed basket ids")
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)
    u = jc.known_users(cfg)[0]

    token = jc.login(base, u["email"], u["password"], jc.consumer_headers(811), tout)
    if not token:
        print("login failed, skipping")
        return
    hdrs = jc.auth_headers(token)

    own = jc.get_user_id(base, token, tout)
    print(f"authenticated as {u['email']} (own basket id = {own})")

    if own:
        r = requests.get(f"{base}/rest/basket/{own}", headers=hdrs, timeout=tout)
        print(f"baseline  GET /rest/basket/{own} (own)      -> HTTP {r.status_code}")

    exposed = 0
    guesses = [random.randint(100000, 999999) for _ in range(args.count)]
    for i, gid in enumerate(guesses, 1):
        r = requests.get(f"{base}/rest/basket/{gid}", headers=hdrs, timeout=tout)
        data = None
        try:
            data = jc.unwrap(r.json())
        except ValueError:
            pass
        foreign = r.status_code == 200 and data is not None and gid != own
        if foreign:
            exposed += 1
        note = "" if data is not None else " (data=null, no contents)"
        print(f"bola      GET /rest/basket/{gid} (guessed {i}/{args.count}) -> HTTP {r.status_code}{note} {'[EXPOSED]' if foreign else ''}")

    if exposed:
        print(f"\nDone — {exposed} foreign basket(s) exposed to a non-owner token. (BOLA succeeded — unexpected for this script.)")
    else:
        print(f"\nDone — {args.count} guessed basket(s) probed, 0 accessible to a non-owner token. BOLA attempt unsuccessful.")


if __name__ == "__main__":
    main()
