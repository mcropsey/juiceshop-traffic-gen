#!/usr/bin/env python3
"""
juice_challenge_10_unauthenticated_access.py — broken access control: hit
sensitive / admin endpoints with NO Authorization header at all.

For each endpoint we report the status code. A 200 on a user-scoped or admin
endpoint without credentials is a broken-access-control detection pattern.
Run: python3 juice_challenge_10_unauthenticated_access.py [--config path/to/juice_config.yaml]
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
    ap = argparse.ArgumentParser(description="Unauthenticated access to sensitive endpoints")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)
    hdrs = jc.consumer_headers(810)  # no Authorization header

    endpoints = [
        "/rest/user/whoami",
        "/rest/user/authentication-details",
        "/rest/order-history",
        "/rest/basket/1",
        "/api/Users",
        "/api/Users/1",
        "/rest/admin/application-version",
        "/rest/admin/application-configuration",
    ]

    exposed = 0
    for path in endpoints:
        try:
            r = requests.get(f"{base}{path}", headers=hdrs, timeout=tout)
        except requests.RequestException as e:
            print(f"{path:45} -> error: {e}")
            continue
        ok = r.status_code in (200, 201)
        if ok:
            exposed += 1
        print(f"{path:45} -> HTTP {r.status_code} {'[ACCESSIBLE WITHOUT AUTH]' if ok else ''}")

    print(f"\nDone — {exposed}/{len(endpoints)} sensitive endpoints reachable without authentication.")


if __name__ == "__main__":
    main()
