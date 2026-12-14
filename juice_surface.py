"""Full-surface normal-user journey for Juice Shop learning warmup.

Called once per new consumer by juice_traffic.one_consumer_journey after
register + login. It walks the API the way the Angular front end does, so
every user-facing endpoint keeps getting new consumers:

  page load   app config, languages, country mapping, continue codes,
              security questions, quantities, products, reviews, feedback,
              photo wall, captchas, FTP legal docs
  account     security answer, whoami, saveLoginIp, own user, 2FA status,
              wallet, change/reset password (some), 2FA setup/verify/disable (some)
  shopping    basket items add/update/remove, invalid coupon, address CRUD,
              card add/get/delete, wallet top-up, checkout, order history,
              deliveries, deluxe membership (some), B2B order (some)
  feedback    product review, captcha + feedback + delete it, complaint,
              recycle request, privacy request

Left out on purpose:
  POST /api/Products, PUT /api/Products/{id}   change the real shop catalogue
  Sensitive reads (user list, auth details, support logs, encryption keys)
  only run with JUICE_INCLUDE_SENSITIVE=1, because teaching the sensor that
  they are normal would hide those vulnerabilities in a demo.
"""
import base64
import hashlib
import hmac
import os
import random
import struct
import time

import requests

import juice_common as jc

SENSITIVE = os.environ.get("JUICE_INCLUDE_SENSITIVE", "0") == "1"
COUNTRIES = [("US", "Boston", "MA", "02110"), ("DE", "Berlin", "BE", "10115"),
             ("GB", "London", "LDN", "SW1A"), ("CA", "Toronto", "ON", "M5H")]
WORDS = "great tasty fresh fast slow nice ok love good fine".split()


def totp(secret_b32: str, t: float = None) -> str:
    key = base64.b32decode(secret_b32.upper() + "=" * (-len(secret_b32) % 8))
    msg = struct.pack(">Q", int((t or time.time()) // 30))
    h = hmac.new(key, msg, hashlib.sha1).digest()
    o = h[-1] & 15
    return f"{(struct.unpack('>I', h[o:o + 4])[0] & 0x7fffffff) % 1000000:06d}"


class S:
    """Small request helper that records warmup.<key> status counts."""

    def __init__(self, base, hdrs, tout):
        self.base, self.tout = base, tout
        self.s = requests.Session()
        self.s.headers.update(hdrs)

    def auth(self, tok):
        self.s.headers["Authorization"] = f"Bearer {tok}"

    def r(self, key, method, path, **kw):
        try:
            resp = self.s.request(method, f"{self.base}{path}", timeout=self.tout, **kw)
            jc.bump(f"warmup.{key}", resp.status_code)
            return resp
        except requests.RequestException as e:
            jc.bump(f"warmup.{key}", type(e).__name__)
            return None


def jdata(resp, *keys):
    try:
        d = resp.json()
        for k in keys:
            d = d[k]
        return d
    except Exception:
        return None


_PIDS = []


def product_ids(c: S):
    if not _PIDS:
        try:
            r = c.s.get(f"{c.base}/api/Products", timeout=c.tout)
            _PIDS.extend(p["id"] for p in r.json()["data"] if p.get("name") != "x")
        except Exception:
            pass
    return _PIDS or list(range(1, 25))


def page_load(c: S):
    c.r("app_config", "GET", "/rest/admin/application-configuration")
    c.r("app_version", "GET", "/rest/admin/application-version")
    c.r("languages", "GET", "/rest/languages")
    c.r("country_mapping", "GET", "/rest/country-mapping")
    c.r("continue_code", "GET", "/rest/continue-code")
    if random.random() < 0.3:
        c.r("continue_code_findit", "GET", "/rest/continue-code-findIt")
        c.r("continue_code_fixit", "GET", "/rest/continue-code-fixIt")
    c.r("quantitys", "GET", "/api/Quantitys")
    pid = random.choice(product_ids(c))
    c.r("product_get", "GET", f"/api/Products/{pid}")
    c.r("reviews_get", "GET", f"/rest/products/{pid}/reviews")
    c.r("feedbacks", "GET", "/api/Feedbacks")
    if random.random() < 0.5:
        c.r("memories", "GET", "/rest/memories")
    if random.random() < 0.2:
        c.r("ftp_list", "GET", "/ftp")
        c.r("ftp_file", "GET", "/ftp/legal.md")
    return pid


def journey(base, hdrs, tout, email, pw, tok, idx):
    c = S(base, hdrs, tout)
    pid = page_load(c)
    c.r("security_questions", "GET", "/api/SecurityQuestions")
    if not tok:
        return
    c.auth(tok)
    claims = jc.token_claims(tok)
    uid = (claims.get("data") or {}).get("id")
    bid = claims.get("bid")
    r = c.r("whoami", "GET", "/rest/user/whoami")
    c.r("save_login_ip", "GET", "/rest/saveLoginIp")
    if uid:
        c.r("security_answer", "POST", "/api/SecurityAnswers",
            json={"UserId": uid, "answer": "lab-answer", "SecurityQuestionId": 1})
        c.r("user_get", "GET", f"/api/Users/{uid}")
    c.r("twofa_status", "GET", "/rest/2fa/status")
    c.r("wallet", "GET", "/rest/wallet/balance")
    c.r("deliverys", "GET", "/api/Deliverys")
    c.r("delivery_get", "GET", f"/api/Deliverys/{random.randint(1, 3)}")
    c.r("complaints", "GET", "/api/Complaints")
    c.r("recycles", "GET", "/api/Recycles")
    c.r("basketitems", "GET", "/api/BasketItems")
    c.r("image_captcha", "GET", "/rest/image-captcha")
    c.r("repeat_notification", "GET", "/rest/repeat-notification")

    # shopping
    if bid:
        c.r("basket", "GET", f"/rest/basket/{bid}")
        r = c.r("basketitem_add", "POST", "/api/BasketItems",
                json={"ProductId": pid, "BasketId": str(bid), "quantity": 1})
        item = jdata(r, "data", "id")
        if item:
            c.r("basketitem_update", "PUT", f"/api/BasketItems/{item}", json={"quantity": 2})
            if random.random() < 0.3:
                c.r("basketitem_delete", "DELETE", f"/api/BasketItems/{item}")
                c.r("basketitem_add", "POST", "/api/BasketItems",
                    json={"ProductId": random.choice([x for x in product_ids(c) if x != pid] or [pid]),
                          "BasketId": str(bid), "quantity": 1})
        c.r("coupon", "PUT", f"/rest/basket/{bid}/coupon/{random.choice(['SAVE10', 'WINTER', 'FREESHIP'])}")
    country, city, state, zipc = random.choice(COUNTRIES)
    addr = {"country": country, "fullName": "Lab Shopper", "mobileNum": random.randint(5550000000, 5559999999),
            "zipCode": zipc, "streetAddress": f"{random.randint(1, 999)} Main St", "city": city, "state": state}
    a1 = jdata(c.r("address_add", "POST", "/api/Addresss", json=addr), "data", "id")
    c.r("addresses", "GET", "/api/Addresss")
    if a1:
        c.r("address_get", "GET", f"/api/Addresss/{a1}")
        c.r("address_update", "PUT", f"/api/Addresss/{a1}", json={"streetAddress": f"{random.randint(1, 999)} Elm St"})
    if random.random() < 0.4:   # spare address, then removed again
        a2 = jdata(c.r("address_add", "POST", "/api/Addresss", json=addr), "data", "id")
        if a2:
            c.r("address_delete", "DELETE", f"/api/Addresss/{a2}")
    card = jdata(c.r("card_add", "POST", "/api/Cards",
                     json={"fullName": "Lab Shopper", "cardNum": int("4" + "".join(random.choices("0123456789", k=15))),
                           "expMonth": random.randint(1, 12), "expYear": random.randint(2090, 2099)}), "data", "id")
    c.r("cards", "GET", "/api/Cards")
    if card:
        c.r("card_get", "GET", f"/api/Cards/{card}")
        c.r("wallet_topup", "PUT", "/rest/wallet/balance", json={"balance": random.choice([20, 50, 100]), "paymentId": card})
    if bid and card and a1:
        c.r("checkout", "POST", f"/rest/basket/{bid}/checkout",
            json={"couponData": "bnVsbA==", "orderDetails": {"paymentId": card, "addressId": a1,
                                                             "deliveryMethodId": random.randint(1, 3)}})
        c.r("order_history", "GET", "/rest/order-history")
    if random.random() < 0.15:
        c.r("deluxe", "POST", "/rest/deluxe-membership", json={"paymentMode": "wallet"})
    if random.random() < 0.15:
        c.r("b2b_order", "POST", "/b2b/v2/orders",
            json={"cid": f"JS{random.randint(1000, 9999)}DE",
                  "orderLinesData": f'[{{"productId": {pid},"quantity": {random.randint(1, 5)}}}]'})

    # feedback & requests
    c.r("review_add", "PUT", f"/rest/products/{pid}/reviews",
        json={"message": f"{random.choice(WORDS).capitalize()} product.", "author": email})
    cap = c.r("captcha", "GET", "/rest/captcha")
    if cap is not None and cap.ok and uid:
        fb = c.r("feedback_add", "POST", "/api/Feedbacks",
                 json={"UserId": uid, "captchaId": jdata(cap, "captchaId"), "captcha": str(jdata(cap, "answer")),
                       "comment": f"{random.choice(WORDS)} service ({email})", "rating": random.randint(3, 5)})
        fid = jdata(fb, "data", "id")
        if fid:
            c.r("feedback_get", "GET", f"/api/Feedbacks/{fid}")
            if random.random() < 0.3:
                c.r("feedback_delete", "DELETE", f"/api/Feedbacks/{fid}")
    if uid and random.random() < 0.3:
        c.r("complaint_add", "POST", "/api/Complaints", json={"UserId": uid, "message": "Order arrived late."})
    if uid and a1 and random.random() < 0.3:
        c.r("recycle_add", "POST", "/api/Recycles",
            json={"AddressId": a1, "quantity": random.randint(1, 10), "isPickup": False,
                  "date": time.strftime("%Y-%m-%d"), "UserId": uid})
    if uid and random.random() < 0.1:
        c.r("privacy_request", "POST", "/api/PrivacyRequests", json={"UserId": uid, "deletionRequested": False})
    if card and random.random() < 0.5:
        c.r("card_delete", "DELETE", f"/api/Cards/{card}")

    # account security (some consumers)
    if random.random() < 0.1:
        c.r("security_question", "GET", "/rest/user/security-question", params={"email": email})
        npw = pw + "x"
        c.r("change_password", "GET", "/rest/user/change-password",
            params={"current": pw, "new": npw, "repeat": npw})
        c.r("reset_password", "POST", "/rest/user/reset-password",
            json={"email": email, "answer": "lab-answer", "new": pw, "repeat": pw})
    if random.random() < float(os.environ.get("JUICE_2FA_RATE", "0.1")):
        st = c.r("twofa_status", "GET", "/rest/2fa/status")
        secret, setup_tok = jdata(st, "secret"), jdata(st, "setupToken")
        if secret and setup_tok:
            ok = c.r("twofa_setup", "POST", "/rest/2fa/setup",
                     json={"password": pw, "setupToken": setup_tok, "initialToken": totp(secret)})
            if ok is not None and ok.ok:
                lr = requests.post(f"{base}/rest/user/login", json={"email": email, "password": pw},
                                   headers=hdrs, timeout=tout)
                tmp = jdata(lr, "data", "tmpToken")
                if tmp:
                    c.r("twofa_verify", "POST", "/rest/2fa/verify", json={"tmpToken": tmp, "totpToken": totp(secret)})
                c.r("twofa_disable", "POST", "/rest/2fa/disable", json={"password": pw})

    # endpoints every client is refused on (401 for everyone) - rare
    if random.random() < 0.05 and uid:
        c.r("challenge_get", "GET", f"/api/Challenges/{random.randint(1, 100)}")
        c.r("user_update", "PUT", f"/api/Users/{uid}", json={"username": ""})
        c.r("user_delete", "DELETE", f"/api/Users/{uid}")
        c.r("product_delete", "DELETE", f"/api/Products/{pid}")

    if SENSITIVE and random.random() < 0.1:
        c.r("users_list", "GET", "/api/Users")
        c.r("auth_details", "GET", "/rest/user/authentication-details")
        c.r("support_logs", "GET", "/support/logs")
        c.r("support_log_file", "GET", f"/support/logs/access.log.{time.strftime('%Y-%m-%d')}")
        c.r("encryption_key", "GET", "/encryptionkeys/jwt.pub")
