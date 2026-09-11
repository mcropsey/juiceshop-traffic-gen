#!/usr/bin/env python3
"""
baseline_06_submit_feedback.py — NORMAL baseline: submit a benign feedback entry.

POST /api/Feedbacks with a normal comment + rating. Teaches the baseline the
expected write of a legitimate feedback record.
Run: python3 baseline_06_submit_feedback.py [--config path/to/juice_config.yaml]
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
    ap = argparse.ArgumentParser(description="NORMAL baseline: submit feedback")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)

    payload = {"comment": "Baseline normal feedback entry.", "rating": 4}
    r = requests.post(f"{base}/api/Feedbacks", json=payload,
                      headers=jc.consumer_headers(0), timeout=tout)
    print(f"baseline_06 submit_feedback: HTTP {r.status_code}")


if __name__ == "__main__":
    main()
