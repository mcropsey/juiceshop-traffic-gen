#!/usr/bin/env python3
"""
baseline_03_browse_products.py — NORMAL baseline: browse the product catalogue.

GET /api/Products (public list). Teaches the baseline the expected read of the
shop catalogue.
Run: python3 baseline_03_browse_products.py [--config path/to/juice_config.yaml]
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
    ap = argparse.ArgumentParser(description="NORMAL baseline: browse products")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)

    r = requests.get(f"{base}/api/Products", headers=jc.consumer_headers(0), timeout=tout)
    items = jc.unwrap(r.json())
    names = [p.get("name") for p in items[:3]]
    print(f"baseline_03 browse_products: HTTP {r.status_code} -> {len(items)} products (e.g. {', '.join(names)})")


if __name__ == "__main__":
    main()
