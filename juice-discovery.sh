#!/usr/bin/env bash
set -euo pipefail

#JUICE_BASE="https://juice-nomon.cropseyit.com"
JUICE_BASE="https://juice.cropseyit.com"
EMAIL="admin@juice-sh.op"
PASS="admin123"

echo ">>> Juice Shop Login"
LOGIN=$(curl -s -X POST "$JUICE_BASE/rest/user/login" \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"$EMAIL\",\"password\":\"$PASS\"}")

TOKEN=$(echo "$LOGIN" | grep -oP '"token"\s*:\s*"\K[^"]+' || true)

if [[ -z "$TOKEN" ]]; then
  echo "Login failed. Response:"
  echo "$LOGIN"
  exit 1
fi

echo "[+] Got token"
AUTH=(-H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json")

echo
echo ">>> Hitting common Juice Shop APIs"

curl -s -o /dev/null -w "GET  /rest/user/whoami                    %{http_code}\n" \
  "$JUICE_BASE/rest/user/whoami" "${AUTH[@]}"

curl -s -o /dev/null -w "GET  /api/Users                           %{http_code}\n" \
  "$JUICE_BASE/api/Users" "${AUTH[@]}"

curl -s -o /dev/null -w "GET  /rest/products/search                %{http_code}\n" \
  "$JUICE_BASE/rest/products/search?q="

curl -s -o /dev/null -w "GET  /api/Challenges                      %{http_code}\n" \
  "$JUICE_BASE/api/Challenges"

curl -s -o /dev/null -w "GET  /api/Quantitys                       %{http_code}\n" \
  "$JUICE_BASE/api/Quantitys"

curl -s -o /dev/null -w "GET  /rest/basket/1                       %{http_code}\n" \
  "$JUICE_BASE/rest/basket/1" "${AUTH[@]}"

curl -s -o /dev/null -w "GET  /api/Feedbacks                       %{http_code}\n" \
  "$JUICE_BASE/api/Feedbacks"

curl -s -o /dev/null -w "GET  /rest/admin/application-version      %{http_code}\n" \
  "$JUICE_BASE/rest/admin/application-version"

curl -s -o /dev/null -w "GET  /api/Deliverys                       %{http_code}\n" \
  "$JUICE_BASE/api/Deliverys"

curl -s -o /dev/null -w "GET  /rest/user/security-question         %{http_code}\n" \
  "$JUICE_BASE/rest/user/security-question?email=${EMAIL}"

echo
echo "Done. Check your discovery tool inventory."
