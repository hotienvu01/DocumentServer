#!/bin/sh
set -eu
origin=${1%/}
for attempt in 1 2 3; do
 url="$origin/office/doc/transport-$(date +%s)-$$-$attempt/c/"
 handshake=$(curl -fsS --max-time 15 "$url?EIO=4&transport=polling")
 sid=$(printf '%s' "$handshake" | cut -c2- | jq -er .sid)
 started=$(date +%s)
 packet=$(curl -fsS --max-time 75 --get --data-urlencode EIO=4 --data-urlencode transport=polling --data-urlencode "sid=$sid" "$url")
 test "$packet" = 2
 elapsed=$(($(date +%s)-started))
 test "$elapsed" -gt 6
 reply=$(curl -fsS --max-time 15 -H 'Content-Type: text/plain;charset=UTF-8' --data-raw 3 "$url?EIO=4&transport=polling&sid=$sid")
 test "$reply" = ok
 curl -fsS --max-time 15 --data-raw 1 "$url?EIO=4&transport=polling&sid=$sid" >/dev/null
 echo "Office session $attempt: heartbeat after ${elapsed}s, pong accepted"
done
