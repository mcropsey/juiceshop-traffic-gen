#!/usr/bin/env python3
"""
baseline_02_view_whoami.py — NORMAL baseline: authenticated user reads own profile.

GET /rest/user/whoami with a valid token. Teaches the baseline the expected
authenticated read of the current user's own record.
Run: python3 baseline_02_view_whoami.py [--config path/to/juice_config.yaml]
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
    ap = argparse.ArgumentParser(description="NORMAL baseline: view own whoami")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)
    u = jc.known_users(cfg)[0]

    token = jc.login(base, u["email"], u["password"], jc.consumer_headers(0), tout)
    if not token:
        print("baseline_02 view_whoami: login failed, skipping")
        return

    r = requests.get(f"{base}/rest/user/whoami", headers=jc.auth_headers(token), timeout=tout)
    uid = jc.get_user_id(base, token, tout)
    role = jc.token_role(token)
    print(f"baseline_02 view_whoami: HTTP {r.status_code} -> {u['email']} (id={uid}, role={role})")


if __name__ == "__main__":
    main()
