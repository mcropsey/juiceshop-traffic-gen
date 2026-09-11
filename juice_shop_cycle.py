#!/usr/bin/env python3
"""
Generate NORMAL traffic for Juice Shop product browsing and basket access.

Flow per user (repeated for N cycles):
  1. Login
  2. List products
  3. Search products
  4. View reviews on a product
  5. View own basket
  6. View own order history
  7. Discard token

This teaches an API security solution the expected behaviour when users
browse the shop and view their basket / purchase history.
"""

import argparse
import random
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

import requests

import juice_common as jc


def list_products(base, token, hdrs, tout):
    """GET /api/Products — list available products."""
    try:
        r = requests.get(f"{base}/api/Products", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] list_products failed: {e}")
        return []


def search_products(base, hdrs, tout, q="juice"):
    """GET /rest/products/search?q= — search the catalogue."""
    try:
        r = requests.get(f"{base}/rest/products/search", params={"q": q}, headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] search_products failed: {e}")
        return []


def get_reviews(base, token, product_id, hdrs, tout):
    """GET /rest/products/{id}/reviews — reviews for a product."""
    try:
        r = requests.get(f"{base}/rest/products/{product_id}/reviews", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] get_reviews({product_id}) failed: {e}")
        return []


def get_basket(base, token, basket_id, hdrs, tout):
    """GET /rest/basket/{id} — view own basket."""
    try:
        r = requests.get(f"{base}/rest/basket/{basket_id}", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"  [!] get_basket({basket_id}) failed: {e}")
        return None


def get_order_history(base, token, hdrs, tout):
    """GET /rest/order-history — own past orders."""
    try:
        r = requests.get(f"{base}/rest/order-history", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] get_order_history failed: {e}")
        return []


def main():
    parser = argparse.ArgumentParser(
        description="Generate normal (legitimate) shop browsing traffic for Juice Shop")
    parser.add_argument("--config", default="juice_config.yaml",
                        help="Path to config file (default: juice_config.yaml)")
    parser.add_argument("--cycles", type=int, default=1,
                        help="Number of full cycles through all known users (default: 1)")
    parser.add_argument("--delay", type=float, default=0.7,
                        help="Delay (seconds) between major steps (default: 0.7)")
    parser.add_argument("--timeout", type=float, default=12.0,
                        help="HTTP timeout in seconds (default: 12)")
    args = parser.parse_args()

    cfg = jc.load_config(str(args.config))
    base = jc.base_url(cfg)
    tout = args.timeout
    users = jc.known_users(cfg)

    print(f"Target  : {base}")
    print(f"Users   : {len(users)}")
    print(f"Cycles  : {args.cycles}")
    print(f"Purpose : NORMAL traffic only (products, basket, own orders)")
    print("-" * 60)

    for cycle in range(1, args.cycles + 1):
        print(f"\n=== Cycle {cycle}/{args.cycles} ===")
        for idx, u in enumerate(users):
            print(f"\nUser: {u['email']}")

            # 1. Login
            token = jc.login(base, u["email"], u["password"], jc.consumer_headers(idx), tout)
            if not token:
                print("  Skipping (login failed)")
                continue
            hdrs = jc.auth_headers(token, jc.consumer_headers(idx))
            time.sleep(args.delay * 0.4)

            # 2. List products
            products = list_products(base, token, hdrs, tout)
            print(f"  Listed {len(products)} products")
            time.sleep(args.delay * 0.3)

            # 3. Search products
            results = search_products(base, hdrs, tout, q="juice")
            print(f"  Search 'juice' -> {len(results)} result(s)")
            time.sleep(args.delay * 0.3)

            # 4. View reviews on first product
            if products:
                pid = products[0].get("id") or 1
                reviews = get_reviews(base, token, pid, hdrs, tout)
                print(f"  Viewed {len(reviews)} review(s) for product {pid}")
            time.sleep(args.delay * 0.3)

            # 5. View own basket
            bid = jc.get_user_id(base, token, tout)
            if bid:
                basket = get_basket(base, token, bid, hdrs, tout)
                if basket is not None:
                    print(f"  Viewed own basket {bid}")
                else:
                    print("  Failed to view own basket")
            else:
                print("  Could not resolve own basket id")
            time.sleep(args.delay * 0.3)

            # 6. View own order history
            orders = get_order_history(base, token, hdrs, tout)
            print(f"  Order history: {len(orders)} order(s)")

            # 7. Discard token (JWT — just drop it)
            time.sleep(args.delay)

    print("\nDone – normal shop browsing traffic generated.")


if __name__ == "__main__":
    main()
