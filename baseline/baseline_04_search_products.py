#!/usr/bin/env python3
"""
baseline_04_search_products.py — NORMAL baseline: search products by keyword.

GET /rest/products/search?q=juice (public). Teaches the baseline a legitimate
catalogue search (with a normal, non-malicious query).
Run: python3 baseline_04_search_products.py [--config path/to/juice_config.yaml]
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
    ap = argparse.ArgumentParser(description="NORMAL baseline: search products")
    ap.add_argument("--config", default=find_config())
    args = ap.parse_args()

    cfg = jc.load_config(args.config)
    base = jc.base_url(cfg)
    tout = jc.timeout(cfg)

    r = requests.get(f"{base}/rest/products/search", params={"q": "juice"},
                     headers=jc.consumer_headers(0), timeout=tout)
    items = jc.unwrap(r.json())
    print(f"baseline_04 search_products: HTTP {r.status_code} -> {len(items)} result(s) for 'juice'")


if __name__ == "__main__":
    main()
