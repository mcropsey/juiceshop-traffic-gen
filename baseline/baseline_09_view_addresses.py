#!/usr/bin/env python3
"""
baseline_09_view_addresses.py — NORMAL baseline: view own delivery addresses.

GET /api/Addresss with a valid token. Teaches the baseline the expected
authenticated read of the current user's own address book.
Run: python3 baseline_09_view_addresses.py [--config path/to/juice_config.yaml]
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
    ap = argparse.ArgumentParser(description="NORMAL baseline: view own addresses")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)
    u = jc.known_users(cfg)[0]

    token = jc.login(base, u["email"], u["password"], jc.consumer_headers(0), tout)
    if not token:
        print("baseline_09 view_addresses: login failed, skipping")
        return

    r = requests.get(f"{base}/api/Addresss", headers=jc.auth_headers(token), timeout=tout)
    items = jc.unwrap(r.json())
    print(f"baseline_09 view_addresses: HTTP {r.status_code} -> {len(items)} own address(es)")


if __name__ == "__main__":
    main()
