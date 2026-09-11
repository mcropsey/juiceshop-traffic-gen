#!/usr/bin/env python3
"""
baseline_01_normal_login.py — NORMAL baseline: known lab users log in.

Teaches the API-security baseline what a legitimate login looks like.
Run: python3 baseline_01_normal_login.py [--config path/to/juice_config.yaml]
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import juice_common as jc


def find_config():
    if os.path.exists("juice_config.yaml"):
        return "juice_config.yaml"
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "juice_config.yaml")


def main():
    ap = argparse.ArgumentParser(description="NORMAL baseline: known users log in")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)
    users = jc.known_users(cfg)

    ok = 0
    for u in users:
        tok = jc.login(base, u["email"], u["password"], jc.consumer_headers(0), tout)
        if tok:
            ok += 1
    print(f"baseline_01 normal_login: {ok}/{len(users)} known users logged in OK")


if __name__ == "__main__":
    main()
