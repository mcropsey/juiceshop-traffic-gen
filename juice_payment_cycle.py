#!/usr/bin/env python3
"""
Generate NORMAL traffic for Juice Shop payment & delivery data.

Flow per user (repeated for N cycles):
  1. Login
  2. List delivery methods
  3. View own addresses
  4. View own payment cards
  5. View wallet balance
  6. Discard token

This teaches an API security solution the expected behaviour when users
manage their addresses, cards, and payment / delivery options.
"""

import argparse
import sys
import time

import requests

import juice_common as jc


def delivery_methods(base, hdrs, tout):
    """GET /api/Deliverys — list delivery options."""
    try:
        r = requests.get(f"{base}/api/Deliverys", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] delivery_methods failed: {e}")
        return []


def own_addresses(base, token, hdrs, tout):
    """GET /api/Addresss — list the user's own addresses."""
    try:
        r = requests.get(f"{base}/api/Addresss", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] own_addresses failed: {e}")
        return []


def own_cards(base, token, hdrs, tout):
    """GET /api/Cards — list the user's own payment cards."""
    try:
        r = requests.get(f"{base}/api/Cards", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] own_cards failed: {e}")
        return []


def wallet_balance(base, token, hdrs, tout):
    """GET /rest/wallet/balance — wallet balance for current user."""
    try:
        r = requests.get(f"{base}/rest/wallet/balance", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"  [!] wallet_balance failed: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Generate normal (legitimate) payment & delivery traffic for Juice Shop")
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
    print(f"Purpose : NORMAL traffic only (own addresses, cards, wallet)")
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

            # 2. Delivery methods
            methods = delivery_methods(base, hdrs, tout)
            print(f"  {len(methods)} delivery method(s)")
            time.sleep(args.delay * 0.3)

            # 3. Own addresses
            addresses = own_addresses(base, token, hdrs, tout)
            print(f"  {len(addresses)} own address(es)")
            time.sleep(args.delay * 0.3)

            # 4. Own cards
            cards = own_cards(base, token, hdrs, tout)
            print(f"  {len(cards)} own card(s)")
            time.sleep(args.delay * 0.3)

            # 5. Wallet balance
            balance = wallet_balance(base, token, hdrs, tout)
            if isinstance(balance, dict) and "balance" in balance:
                print(f"  wallet balance: {balance['balance']}")
            else:
                print("  wallet balance: n/a")

            # 6. Discard token (JWT — just drop it)
            time.sleep(args.delay)

    print("\nDone – normal payment & delivery traffic generated.")


if __name__ == "__main__":
    main()
