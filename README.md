# Juice Shop Lab Traffic Generator

Generates API traffic against a **OWASP Juice Shop** training instance to
(1) advance the API through your security sensor's *learning period* and
(2) exercise the specific detection patterns that show up as findings.

> Juice Shop is a deliberately vulnerable application built for security
> training. Point this tool at **your own lab only** — never at systems you
> don't own.

## Files

| File | Purpose |
|------|---------|
| `juice_traffic.py` | The main traffic generator (warmup + findings). |
| `juice_common.py` | Shared helpers (config, login, consumers, JWT forging, stats). |
| `juice_config.yaml` | All options live here — edit this, not the scripts. |
| `juice_shop_cycle.py` | Normal shop-cycle traffic (browse, search, basket, orders). |
| `juice_user_cycle.py` | Normal account-cycle traffic (whoami, 2FA, security question). |
| `juice_payment_cycle.py` | Normal payment-cycle traffic (deliverys, addresses, cards). |
| `juice_feedback_cycle.py` | Normal feedback-cycle traffic (challenges, feedbacks). |
| `juice-discovery.sh` | Quick curl check: logs in as the default admin and prints the HTTP status of key endpoints. |
| `baseline/` | 10 "normal" training scripts (one behavior each). |
| `vuln/` | 12 detection-pattern scripts (SQLi, BOLA, mass assignment, JWT…). |
| `run_cycle_scripts_hourly.sh` | Hourly runner for the cycle scripts. |
| `run_baseline_hourly.sh` | Hourly runner for the baseline scripts. |
| `requirements.txt` | Python dependencies. |
| `juice-shop-openapi.yaml` | The Juice Shop API spec (reference for endpoints). |
| `juice-shop-openapi.json` | The same spec as JSON (76 operations), for tools that want an OpenAPI JSON upload. |
| `README.md` | This file. |

## Prerequisites

- Python 3.8 or newer (`python3 --version` to check).
- Network access from your machine to the Juice Shop instance.

## Setup (virtual environment)

Working in a virtual environment keeps these dependencies isolated from your
system Python. From the project folder:

```bash
# 1. create the venv
python3 -m venv .venv

# 2. activate it
source .venv/bin/activate

# 3. install dependencies into the venv
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

Once activated, your prompt shows `(.venv)`. To leave it later, run
`deactivate`.

## Configure

Open `juice_config.yaml` and set the things specific to your lab:

```yaml
target:
  base_url: "https://juice-nomon.cropseyit.com"   # <- your Juice Shop instance

known_users:
  usernames: [carlos, jessica, michelle, sam, joshua, laura, klaus, maria, jason, bobby]
  domain: "juice-sh.op"                       # <- <username>@juice-sh.op
  password_suffix: "123"                      # <- <username>123
```

Every script reads these same values, so set them once. Every option in the
file has an inline comment explaining exactly what changes when you edit it
(which phases run, consumer volume, credential-attempt volume, timeouts, etc.).
Review them before your first run.

## Run

### Main generator (warmup + findings)

```bash
python3 juice_traffic.py
```

That reads `juice_config.yaml` from the current folder. To use a different
config file:

```bash
python3 juice_traffic.py --config staging.yaml
```

Driven by the `run:` switches in the config:

- **warmup** — many distinct-consumer journeys (register → login → browse) to
  build the observed-consumer count and move the API out of learning.
- **findings** — labeled populations: *authenticated* (valid sessions),
  *unauthenticated* (no token), and *bad-token* (unsigned / expired /
  long-life / bypass tokens).

A typical first-day pattern is warmup-only (`run.findings: false`) to start
the learning clock, then flip to `run.findings: true` once the API reports out
of learning so the detection patterns actually surface.

### Cycle scripts (normal traffic, per area)

```bash
python3 juice_shop_cycle.py
python3 juice_user_cycle.py
python3 juice_payment_cycle.py
python3 juice_feedback_cycle.py
```

### Baseline scripts (normal behavior, one each)

```bash
# from the juice/ directory
python3 baseline/baseline_01_normal_login.py
# ...
python3 baseline/baseline_10_view_cards.py
```

### Vuln / challenge scripts (detection patterns)

```bash
# from the juice/ directory
python3 vuln/juice_challenge_01_sql_injection_search.py
# ...
python3 vuln/juice_challenge_10_unauthenticated_access.py
```

See `vuln/INDEX.md` for the full list and what each one exercises.

## Hourly runners

```bash
# install both (adjust the minute if you don't want the bottom-of-the-hour)
( crontab -l 2>/dev/null; echo "0 * * * * /home/mcropsey/juice/run_cycle_scripts_hourly.sh" ) | crontab -
( crontab -l 2>/dev/null; echo "0 * * * * /home/mcropsey/juice/run_baseline_hourly.sh" ) | crontab -
```

- `run_cycle_scripts_hourly.sh` → logs to `/var/log/juice_cycle.log`
- `run_baseline_hourly.sh` → logs to `/var/log/juice_baseline.log`

Both prefer the repo `.venv` if it exists, else fall back to system `python3`.

## Troubleshooting

- **`Missing dependency. Run: pip install pyyaml`** — the venv isn't active or
  deps aren't installed. Re-activate and run the `pip install -r requirements.txt`
  step. Confirm with `python3 -m pip list | grep -i pyyaml`.
- **`obtained tokens for 0/10 known users`** — the `known_users` list /
  `domain` / `password_suffix` don't match the lab accounts. Fix them and re-run.
- **`NotOpenSSLWarning ... LibreSSL`** (yellow line on macOS) — harmless.
  Silence it by uncommenting `urllib3<2` in `requirements.txt` and reinstalling.
- **Connection errors / timeouts** — confirm `target.base_url` is reachable
  (`curl -X POST <base_url>/rest/user/login -d '{"username":"carlos","password":"carlos123"}'`)
  and raise `http.timeout` if the lab is slow.

## Notes

- Status codes printed in the run summary are Juice Shop's responses, **not**
  the sensor's verdict. Findings are raised by the monitoring platform after
  the learning period completes.
- Re-running is safe; warmup and the vuln scripts only create fresh throwaway
  accounts / feedback / reviews and don't disturb the known lab users.
- `vuln/juice_challenge_08` deliberately does not print secret values — it only
  flags which sensitive keys are present in the response.

## Ongoing learning

Every `run_baseline_hourly.sh` run ends by calling `run_learning_slice.sh`, which
sends a small batch of new consumers (default 25, set `LEARN_CONSUMERS` to change)
so the API keeps learning. Each consumer is a fresh signup + login with its own
public client IP and token. Log: `logs/learning_slice.log`.

To run one batch by hand:

```
./run_learning_slice.sh 25
```
