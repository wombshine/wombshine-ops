#!/usr/bin/env bash
# Helper for the local development bench (see compose.yaml). Never points at a live site.
#   dev/bench.sh up           start the containers
#   dev/bench.sh init         create site "dev": ERPNext set up as Wombshine, this app, opening stock
#   dev/bench.sh test [args]  run the app's Python tests (args go to bench run-tests, e.g. --module ...)
#   dev/bench.sh bench ...    any bench command against site dev
#   dev/bench.sh down         stop (keeps data); "reset" drops everything
set -euo pipefail
cd "$(dirname "$0")"
DC="docker compose -f compose.yaml"
X="$DC exec -T backend bash -lc"
B="cd /home/frappe/frappe-bench &&"

case "${1:-}" in
  up) $DC up -d db redis-cache redis-queue
      $DC run --rm --no-deps backend bash -lc "$B
        bench set-config -g db_host db; bench set-config -g db_port 3306
        bench set-config -g redis_cache redis://redis-cache:6379; bench set-config -g redis_queue redis://redis-queue:6379
        bench set-config -g redis_socketio redis://redis-queue:6379; bench set-config -gp socketio_port 9000
        bench set-config -g developer_mode 1
        printf "frappe\nerpnext\nwombshine_ops\n" > sites/apps.txt
" >/dev/null
      $DC up -d ;;
  init)
      $X "$B for i in \$(seq 30); do mariadb-admin -h db -uroot -padmin ping >/dev/null 2>&1 && break; sleep 2; done
          bench new-site dev --db-root-password admin --admin-password admin --mariadb-user-host-login-scope=% --install-app erpnext --set-default
          bench --site dev set-config allow_tests 1; bench --site dev set-config mute_emails 1
          env/bin/python apps/wombshine_ops/dev/setup_site.py"
      $DC restart backend worker >/dev/null; sleep 5
      SCRIPTS=../../work/erpnext-operations-setup/scripts
      ERP_URL=http://localhost:8000 ERP_PASSWORD=admin python3 "$SCRIPTS/setup_wombshine.py" --no-email --no-agent
      $X "$B bench --site dev install-app wombshine_ops"
      ERP_URL=http://localhost:8000 ERP_PASSWORD=admin python3 "$SCRIPTS/handbook/seed.py"
      ERP_URL=http://localhost:8000 ERP_PASSWORD=admin python3 "$SCRIPTS/handbook/seed.py" truffles
      $X "$B env/bin/python apps/wombshine_ops/dev/setup_site.py users" ;;
  test) shift; $X "$B bench --site dev run-tests --app wombshine_ops $*" ;;
  bench) shift; $X "$B bench --site dev $*" ;;
  down) $DC stop ;;
  reset) $DC down -v ;;
  *) echo "usage: $0 up|init|test|bench|down|reset" >&2; exit 2 ;;
esac
