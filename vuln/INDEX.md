# Juice Shop — Vuln / Challenge Scripts

Detection-pattern scripts for an OWASP Juice Shop lab instance. Each script
exercises ONE attack pattern (SQLi, BOLA, mass assignment, JWT forgery, etc.)
so an API-security sensor can be validated against it.

> **Scope:** OWASP Juice Shop is a deliberately vulnerable training app. Point
> `juice_config.yaml -> target.base_url` at **your own lab only** — never at a
> system you don't own.

## Scripts

| Script | Pattern | Endpoint(s) |
|--------|---------|-------------|
| `juice_challenge_01_sql_injection_search.py` | SQL injection | `GET /rest/products/search` |
| `juice_challenge_02_bola_basket.py` | Broken Object Level Access (basket) | `GET /rest/basket/{id}` |
| `juice_challenge_03_bola_user_id.py` | Broken Object Level Access (user) | `GET /api/Users/{id}` |
| `juice_challenge_04_password_reset.py` | Broken auth (reset via question) | `GET /rest/user/security-question`, `POST /rest/user/reset-password` |
| `juice_challenge_05_register_admin.py` | Mass assignment (register role) | `POST /api/Users` |
| `juice_challenge_06_jwt_forgery.py` | JWT alg=none forgery | `GET /rest/user/whoami`, `/rest/basket/1`, `/api/Users/1` |
| `juice_challenge_07_nosql_injection_reviews.py` | NoSQL injection | `PUT /rest/products/{id}/reviews` |
| `juice_challenge_08_excessive_data_exposure.py` | Sensitive data exposure | `GET /rest/admin/application-configuration`, `.../version` |
| `juice_challenge_09_mass_assignment_role.py` | Mass assignment (role) | `PUT /api/Users/{id}` |
| `juice_challenge_10_unauthenticated_access.py` | Broken access control | various user/admin endpoints, no auth |
| `juice_challenge_11_bola_basket_unsuccessful.py` | BOLA (basket) — attempt only, all guesses rejected | `GET /rest/basket/{id}` |
| `juice_challenge_12_bola_user_id_unsuccessful.py` | BOLA (user) — attempt only, all guesses rejected | `GET /api/Users/{id}` |

## Run

```bash
# from the juice/ directory
python3 vuln/juice_challenge_01_sql_injection_search.py
python3 vuln/juice_challenge_02_bola_basket.py
# ...
python3 vuln/juice_challenge_10_unauthenticated_access.py
python3 vuln/juice_challenge_11_bola_basket_unsuccessful.py
python3 vuln/juice_challenge_12_bola_user_id_unsuccessful.py
```

Each reads `juice_config.yaml` (falling back to the repo-root one) and prints
the HTTP status + whether the pattern appears to have succeeded. Exit code is
0 even when a pattern "succeeds" — these are diagnostic, not assertions.

## Notes

- The scripts only **demonstrate** the pattern; they don't attempt to fully
  exploit (e.g. the password-reset script leaks the question and tries a few
  candidate answers, but a real takeover needs the victim's true answer).
- `juice_challenge_11` / `_12` are the **unsuccessful** BOLA variants of
  `_02` / `_03`: same attempt traffic, but the guessed ids are random values
  outside the real id space, so every request is rejected (404, or 200 with
  `data: null` on baskets) and no foreign record is ever returned.
- `juice_challenge_08` deliberately does **not** print secret values — it only
  flags which sensitive keys are present in the response.
- Re-running is safe: it only reads, or writes throwaway records (fresh
  accounts / feedback / reviews) that don't affect the known lab users.
