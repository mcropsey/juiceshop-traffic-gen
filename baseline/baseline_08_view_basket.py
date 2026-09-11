#!/usr/bin/env python3
"""
baseline_08_view_basket.py — NORMAL baseline: view own shopping basket.

GET /rest/user/whoami -> basket id, then GET /rest/basket/{own_id} with a valid
token. Teaches the baseline the expected authenticated read of the user's OWN
basket (only their own id, never another user's).
Run: python3 baseline_08_view_basket.py [--config path/to/juice_config.yaml]
"""
import argparse
import os
import sys

import requests

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import juice_common as jc


def find_config():
    if os.path.exists("juice_config.yaml"):
        return "juice_config.yaml"
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "juice_config.yaml")


def main():
    ap = argparse.ArgumentParser(description="NORMAL baseline: view own basket")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)
    u = jc.known_users(cfg)[0]

    token = jc.login(base, u["email"], u["password"], jc.consumer_headers(0), tout)
    if not token:
        print("baseline_08 view_basket: login failed, skipping")
        return

    bid = jc.get_user_id(base, token, tout)
    if not bid:
        print("baseline_08 view_basket: could not resolve basket id")
        return

    r = requests.get(f"{base}/rest/basket/{bid}", headers=jc.auth_headers(token), timeout=tout)
    print(f"baseline_08 view_basket: HTTP {r.status_code} for own basket {bid}")


if __name__ == "__main__":
    main()
