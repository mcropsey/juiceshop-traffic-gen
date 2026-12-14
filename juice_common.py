#!/usr/bin/env python3
"""
juice_common.py
===============
Shared helpers for the OWASP Juice Shop traffic generators (juice_traffic.py,
the *_cycle.py scripts, and the baseline/ + vuln/ challenge scripts).

Keeps config loading, known-user derivation, the login call, per-consumer
identity headers, JWT crafting, and run stats in one place so every script
behaves consistently.

Targets a deliberately vulnerable Juice Shop training instance. Point
base_url at your own lab only — never at systems you don't own.

Dependencies:  pip install requests pyyaml
"""

import base64
import json
import os
import random
import string
import sys
import time
from typing import Any, Dict, List, Optional

import requests
import yaml


DEFAULT_CONFIG = "juice_config.yaml"


# ── config loading ───────────────────────────────────────────────────────────
def load_config(path: str = DEFAULT_CONFIG) -> dict:
    if not os.path.exists(path):
        sys.exit(f"Config file not found: {path}\n"
                 f"Create one next to the scripts (see juice_config.yaml).")
    with open(path) as f:
        return yaml.safe_load(f) or {}


def base_url(cfg: dict) -> str:
    return str((cfg.get("target") or {}).get("base_url", "http://localhost:3000")).rstrip("/")


def timeout(cfg: dict) -> float:
    return float((cfg.get("http") or {}).get("timeout", 10.0))


# ── response parsing ─────────────────────────────────────────────────────────
def unwrap(data: Any) -> Any:
    """Unwrap Juice Shop's {"status":"success","data":...} envelope into the
    inner payload. Returns the input unchanged when there is no envelope."""
    if isinstance(data, dict):
        for k in ("data", "Data", "results", "Results", "items", "Items"):
            if k in data:
                return data[k]
    return data


def count_items(data: Any) -> int:
    p = unwrap(data)
    return len(p) if isinstance(p, list) else 0


def known_users(cfg: dict) -> List[Dict[str, str]]:
    """Return [{email, password}] for the configured known lab users.

    Juice Shop's default accounts are <username>@<domain> with password
    <username><suffix> (e.g. carlos / carlos123). This mirrors that so logins
    work against a default instance and can be overridden in the config.
    """
    ku = cfg.get("known_users") or {}
    domain = ku.get("domain", "juice-sh.op")
    suffix = ku.get("password_suffix", "123")
    usernames = ku.get("usernames") or [
        "carlos", "jessica", "michelle", "sam", "joshua",
        "laura", "klaus", "maria", "jason", "bobby",
    ]
    return [{"email": f"{u}@{domain}", "password": f"{u}{suffix}"} for u in usernames]


def known_emails(cfg: dict) -> List[str]:
    return [u["email"] for u in known_users(cfg)]


def brute_target(cfg: dict) -> str:
    return str((cfg.get("findings") or {}).get("brute_target", "locked-target@juice-sh.op"))


# ── consumer identity surface ────────────────────────────────────────────────
UAS = [
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Gecko/20100101 Firefox/124.0",
    "JuiceShop-Mobile/2.3.1 (Android 14; Pixel 8)",
    "JuiceShop-Mobile/2.3.1 (iOS 17.4; iPhone15,3)",
    "PostmanRuntime/7.37.0",
    "python-requests/2.31.0",
    "okhttp/4.12.0",
]


def public_ip() -> str:
    """Random globally-routable IPv4 (no private/reserved ranges). Sensors don't
    count private 10.x addresses as distinct external consumers, so unauthenticated
    endpoints stayed at a flat consumer count."""
    import ipaddress
    while True:
        ip = ipaddress.IPv4Address(random.randint(0x01000000, 0xDFFFFFFF))
        if ip.is_global:
            return str(ip)


def consumer_headers(idx: int) -> Dict[str, str]:
    """Each consumer gets a distinct identity surface. Which of these the sensor
    actually counts as a 'consumer' depends on its config (source IP / token sub
    / api key) — vary all of them so at least one dimension lands."""
    return {
        "User-Agent": random.choice(UAS),
        "X-Forwarded-For": public_ip(),
        "X-Api-Client": f"client-{idx:05d}",
    }


def rand_email(tag: str = "user") -> str:
    n = "".join(random.choices(string.ascii_lowercase + string.digits, k=8))
    return f"{tag}_{n}@juice-sh.op"


def rand_password() -> str:
    return "GoodPass" + str(random.randint(1000, 9999)) + "!"


def auth_headers(token: str, extra: Optional[dict] = None) -> Dict[str, str]:
    h = dict(extra or {})
    if token:
        h["Authorization"] = f"Bearer {token}"
    return h


# ── auth ─────────────────────────────────────────────────────────────────────
def login(base: str, email: str, password: str, hdrs: Optional[dict] = None,
          timeout: float = 10.0) -> Optional[str]:
    """POST /rest/user/login -> JWT token (or None on any failure)."""
    url = f"{base}/rest/user/login"
    payload = {"email": email, "password": password}
    h = dict(hdrs or {})
    h["Content-Type"] = "application/json"
    try:
        r = requests.post(url, json=payload, headers=h, timeout=timeout)
        data = r.json()
    except Exception:
        return None
    return (data.get("authentication") or {}).get("token") or data.get("token")


def token_claims(token: str) -> dict:
    """Base64url-decode a JWT's payload segment into a dict (no verification).
    Juice Shop tokens carry {"data":{id, role, ...}, "bid": <id>, ...} — this is
    a reliable source for the user id / role even when /rest/user/whoami returns
    an empty body on a given build."""
    try:
        seg = token.split(".")[1]
        seg += "=" * (-len(seg) % 4)
        obj = json.loads(base64.urlsafe_b64decode(seg))
        return obj if isinstance(obj, dict) else {}
    except Exception:
        return {}


def token_role(token: str) -> Optional[str]:
    claims = token_claims(token)
    data = claims.get("data")
    if isinstance(data, dict) and data.get("role"):
        return data["role"]
    return claims.get("role")


def get_user_id(base: str, token: str, timeout: float = 10.0) -> Optional[int]:
    """The user's id (== basket id in Juice Shop). Prefer the token's own claims
    (bid / data.id) since whoami's shape varies across builds; fall back to
    GET /rest/user/whoami."""
    claims = token_claims(token)
    if claims.get("bid"):
        return claims["bid"]
    data = claims.get("data")
    if isinstance(data, dict) and data.get("id"):
        return data["id"]
    try:
        r = requests.get(f"{base}/rest/user/whoami",
                         headers=auth_headers(token), timeout=timeout)
        d = r.json()
    except Exception:
        return None
    bid = (d.get("authentication") or {}).get("bid")
    return bid or d.get("id")


def get_tokens(cfg: dict) -> Dict[str, str]:
    """Log in each known lab user once; return {email: token}."""
    base = base_url(cfg)
    tout = timeout(cfg)
    users = known_users(cfg)
    tokens = {}
    for i, u in enumerate(users):
        tok, last_code = "", None
        for _ in range(4):                     # retry transient non-200s
            tok = login(base, u["email"], u["password"], consumer_headers(1000 + i), tout)
            last_code = "ok" if tok else "fail"
            if tok:
                break
            time.sleep(1.5)
        tokens[u["email"]] = tok
        bump("auth.login", last_code)
        if not tok:
            print(f"[auth]   ! no token for {u['email']} (last status {last_code})")
    ok = sum(1 for t in tokens.values() if t)
    print(f"[auth] obtained tokens for {ok}/{len(users)} known users")
    return tokens


# ── JWT crafting (no signing key needed; sensor inspects header+claims) ──────
def b64url(obj: Any) -> str:
    raw = json.dumps(obj, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def make_jwt(sub: str, alg: str = "none", exp_delta: int = 3600, sig: str = "fakesig") -> str:
    """Build a raw JWT. `alg=none` yields an unsigned token (empty signature
    segment); other algs get a bogus signature. Used for bad-token findings."""
    header = {"alg": alg, "typ": "JWT"}
    now = int(time.time())
    payload = {"sub": sub, "iat": now, "exp": now + exp_delta, "role": "user"}
    token = f"{b64url(header)}.{b64url(payload)}"
    if alg == "none":
        return token + "."
    return f"{token}.{base64.urlsafe_b64encode(sig.encode()).rstrip(b'=').decode()}"


# ── run stats / formatting ───────────────────────────────────────────────────
stats: Dict[str, Dict[str, int]] = {}


def bump(key: str, code: Any) -> None:
    stats.setdefault(key, {})
    stats[key][code] = stats[key].get(code, 0) + 1


def fmt_dur(seconds: float) -> str:
    """Human-readable duration, e.g. '1h 03m 07s' / '4m 12s' / '9s'."""
    m, s = divmod(int(round(seconds)), 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h}h {m:02d}m {s:02d}s"
    if m:
        return f"{m}m {s:02d}s"
    return f"{s}s"


def print_summary(timings: Dict[str, float], total: float) -> None:
    print("\n--- summary ---")
    for k in sorted(stats):
        print(f"{k}: {stats[k]}")
    print("\n--- timing ---")
    for phase, dur in timings.items():
        print(f"{phase}: {fmt_dur(dur)} ({dur:.1f}s)")
    print(f"total run time: {fmt_dur(total)} ({total:.1f}s)")
