#!/usr/bin/env python3
"""
baseline_05_view_challenges.py — NORMAL baseline: read the challenge score board.

GET /api/Challenges (public list). Teaches the baseline the expected read of
the challenge list / solved status.
Run: python3 baseline_05_view_challenges.py [--config path/to/juice_config.yaml]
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
    ap = argparse.ArgumentParser(description="NORMAL baseline: view challenges")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)

    r = requests.get(f"{base}/api/Challenges", headers=jc.consumer_headers(0), timeout=tout)
    items = jc.unwrap(r.json())
    solved = sum(1 for c in items if isinstance(c, dict) and c.get("solved"))
    print(f"baseline_05 view_challenges: HTTP {r.status_code} -> {len(items)} challenges ({solved} solved)")


if __name__ == "__main__":
    main()
