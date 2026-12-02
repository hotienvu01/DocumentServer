#!/bin/sh
# Preserve the application's upstream, hosts and plugins; change only /office/*.
set -eu
set +x
command -v yq >/dev/null
work=$(mktemp -d)
chmod 700 "$work"
forward=''
trap 'test -z "$forward" || kill "$forward" 2>/dev/null || true; rm -rf "$work"' EXIT HUP INT TERM
kubectl -n apisix get configmap apisix -o jsonpath='{.data.config\.yaml}' > "$work/apisix.yaml"
key=$(yq -r '.deployment.admin.admin_key[] | select(.role == "admin") | .key' "$work/apisix.yaml")
test -n "$key"
printf 'header = "X-API-KEY: %s"\n' "$key" > "$work/curl.conf"
unset key
kubectl -n apisix port-forward service/apisix-admin 19180:9180 > "$work/forward.log" 2>&1 &
forward=$!
curl --retry 10 --retry-connrefused --retry-delay 1 -fsS --config "$work/curl.conf" http://127.0.0.1:19180/apisix/admin/routes/aia-exorez-com > "$work/route.json"
jq '.value | del(.id,.create_time,.update_time) | .uri="/office/*" | .priority=(.priority+10) | .name="AI Assistant Office persistent transport" | .enable_websocket=true | .timeout={"connect":6,"send":3600,"read":3600}' "$work/route.json" > "$work/office.json"
curl -fsS --config "$work/curl.conf" -X PUT -H 'Content-Type: application/json' --data-binary @"$work/office.json" http://127.0.0.1:19180/apisix/admin/routes/aia-office > /dev/null
echo 'Office gateway route configured (3600s, WebSocket enabled)'
