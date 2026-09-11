#!/usr/bin/env python3
"""
Generate NORMAL traffic for Juice Shop user profile / account access.

Flow per user (repeated for N cycles):
  1. Login
  2. View current user (whoami)
  3. View authentication details
  4. Check 2FA status
  5. View own security question
  6. Discard token

This teaches an API security solution the expected behaviour when users
access their own account information.
"""

import argparse
import sys
import time

import requests

import juice_common as jc


def whoami(base, token, hdrs, tout):
    """GET /rest/user/whoami — current user info."""
    try:
        r = requests.get(f"{base}/rest/user/whoami", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"  [!] whoami failed: {e}")
        return None


def auth_details(base, token, hdrs, tout):
    """GET /rest/user/authentication-details — auth details of current user."""
    try:
        r = requests.get(f"{base}/rest/user/authentication-details", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"  [!] auth_details failed: {e}")
        return None


def two_fa_status(base, token, hdrs, tout):
    """GET /rest/2fa/status — 2FA status for current user."""
    try:
        r = requests.get(f"{base}/rest/2fa/status", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"  [!] 2fa_status failed: {e}")
        return None


def security_question(base, email, hdrs, tout):
    """GET /rest/user/security-question?email= — the user's own question."""
    try:
        r = requests.get(f"{base}/rest/user/security-question",
                         params={"email": email}, headers=hdrs, timeout=tout)
        r.raise_for_status()
        return r.json()
    except requests.RequestException as e:
        print(f"  [!] security_question failed: {e}")
        return None


def main():
    parser = argparse.ArgumentParser(
        description="Generate normal (legitimate) user/account traffic for Juice Shop")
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
    print(f"Purpose : NORMAL traffic only (own account & profile)")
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

            # 2. whoami
            me = whoami(base, token, hdrs, tout)
            if me:
                umail = (me.get("authentication") or {}).get("umail", u["email"])
                print(f"  whoami OK -> {umail}")
            else:
                print("  whoami failed")
            time.sleep(args.delay * 0.3)

            # 3. auth details
            details = auth_details(base, token, hdrs, tout)
            print(f"  auth-details: {'ok' if details else 'n/a'}")
            time.sleep(args.delay * 0.3)

            # 4. 2FA status
            status = two_fa_status(base, token, hdrs, tout)
            print(f"  2FA status: {status.get('2fa', 'n/a') if isinstance(status, dict) else 'n/a'}")
            time.sleep(args.delay * 0.3)

            # 5. own security question
            q = security_question(base, u["email"], hdrs, tout)
            if isinstance(q, dict) and q.get("id") is not None:
                print(f"  security question id={q.get('id')}")
            else:
                print("  security question not available")

            # 6. Discard token (JWT — just drop it)
            time.sleep(args.delay)

    print("\nDone – normal user/account traffic generated.")


if __name__ == "__main__":
    main()
