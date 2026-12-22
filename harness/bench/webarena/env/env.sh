#!/usr/bin/env bash
# WebArena's sites on this machine: env.sh up | reset | wait | down
#   up      start them (the first time downloads about 57 GB)
#   reset   throw the four sites' containers away and start new ones: every change made to them is gone
#   wait    until all four answer
#   down    stop and remove them (the images stay)
set -euo pipefail
cd "$(dirname "$0")"

SITES=(shopping shopping_admin gitlab reddit)
PAGES=(http://wa-shop.test/ http://wa-admin.test/admin http://wa-gitlab.test/users/sign_in http://wa-forum.test/)

hosts() {
  for name in wa-shop.test wa-admin.test wa-gitlab.test wa-forum.test; do
    if ! grep -Eq "^127\.0\.0\.1[[:space:]].*\b${name}\b" /etc/hosts; then
      echo "Add this line to /etc/hosts first:" >&2
      echo "127.0.0.1 wa-shop.test wa-admin.test wa-gitlab.test wa-forum.test" >&2
      exit 1
    fi
  done
}

ready() {
  local page deadline=$((SECONDS + ${WA_WAIT_S:-1200}))
  for page in "${PAGES[@]}"; do
    until [ "$(curl -s -o /dev/null -m 20 -L -w '%{http_code}' "$page")" = 200 ]; do
      if [ "$SECONDS" -ge "$deadline" ]; then
        echo "$page still isn't answering; see: docker compose logs" >&2
        exit 1
      fi
      sleep 5
    done
    echo "ready: $page"
  done
}

case "${1:-}" in
  up) hosts; docker compose up -d; ready ;;
  reset) hosts; docker compose up -d --force-recreate --renew-anon-volumes "${SITES[@]}"; docker compose up -d; ready ;;
  wait) ready ;;
  down) docker compose down -v ;;
  *) sed -n '2,6p' "$0"; exit 1 ;;
esac
