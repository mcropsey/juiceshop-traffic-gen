#!/usr/bin/env python3
"""
Generate NORMAL traffic for Juice Shop feedback, reviews, and challenge browsing.

Flow per user (repeated for N cycles):
  1. Login
  2. List challenges (score board)
  3. List feedback
  4. Submit a normal feedback entry
  5. Browse the "memories" photo wall
  6. Discard token

This teaches an API security solution the expected behaviour when users
interact with feedback, reviews, and the challenge score board.
"""

import argparse
import random
import sys
import time

import requests

import juice_common as jc


def list_challenges(base, hdrs, tout):
    """GET /api/Challenges — the challenge score board."""
    try:
        r = requests.get(f"{base}/api/Challenges", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] list_challenges failed: {e}")
        return []


def list_feedback(base, hdrs, tout):
    """GET /api/Feedbacks — list feedback entries."""
    try:
        r = requests.get(f"{base}/api/Feedbacks", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] list_feedback failed: {e}")
        return []


def submit_feedback(base, hdrs, tout):
    """POST /api/Feedbacks — submit a normal feedback entry."""
    comments = [
        "Great selection of juices!",
        "Delivery was fast today.",
        "Loved the new packaging.",
        "Solid shop, keep it up.",
        "Would recommend to friends.",
    ]
    payload = {"comment": random.choice(comments), "rating": random.randint(3, 5)}
    try:
        r = requests.post(f"{base}/api/Feedbacks", json=payload, headers=hdrs, timeout=tout)
        r.raise_for_status()
        return r.status_code
    except requests.RequestException as e:
        print(f"  [!] submit_feedback failed: {e}")
        return None


def memories(base, hdrs, tout):
    """GET /rest/memories — the photo wall (public)."""
    try:
        r = requests.get(f"{base}/rest/memories", headers=hdrs, timeout=tout)
        r.raise_for_status()
        return jc.unwrap(r.json())
    except requests.RequestException as e:
        print(f"  [!] memories failed: {e}")
        return []


def main():
    parser = argparse.ArgumentParser(
        description="Generate normal (legitimate) feedback & challenges traffic for Juice Shop")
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
    print(f"Purpose : NORMAL traffic only (feedback, reviews, challenges)")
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

            # 2. List challenges
            challenges = list_challenges(base, hdrs, tout)
            print(f"  Score board: {len(challenges)} challenge(s)")
            time.sleep(args.delay * 0.3)

            # 3. List feedback
            feedback = list_feedback(base, hdrs, tout)
            print(f"  Feedback entries: {len(feedback)}")
            time.sleep(args.delay * 0.3)

            # 4. Submit a normal feedback entry
            code = submit_feedback(base, hdrs, tout)
            print(f"  Submitted feedback (HTTP {code})" if code else "  Feedback submit failed")
            time.sleep(args.delay * 0.3)

            # 5. Browse memories
            mem = memories(base, hdrs, tout)
            print(f"  Memories wall: {len(mem)} item(s)")

            # 6. Discard token (JWT — just drop it)
            time.sleep(args.delay)

    print("\nDone – normal feedback & challenges traffic generated.")


if __name__ == "__main__":
    main()
