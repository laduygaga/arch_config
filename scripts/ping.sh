#!/usr/bin/env sh

HOST="1.1.1.1"
CACHE="/tmp/mangobar_ping"
LOCK="/tmp/mangobar_ping.lock"

# Print existing cache right away so the bar never blocks
if [ -f "$CACHE" ]; then
    cat "$CACHE"
else
    echo "..."
fi

# Update in background if no update is currently running
if mkdir "$LOCK" 2>/dev/null; then
    (
        trap 'rm -rf "$LOCK"' EXIT
        if ! ip route show default 2>/dev/null | grep -q .; then
            printf 'no internet\n' > "$CACHE"
        elif ping=$(ping -4 -n -c 1 -W 0.5 "$HOST" 2>/dev/null); then
            rtt=$(printf '%s\n' "$ping" | sed -rn 's/.*time=([0-9]+)\.?[0-9]* ms.*/\1/p')
            if [ -n "$rtt" ]; then
                printf '%sms\n' "$rtt" > "$CACHE"
            else
                printf '\n' > "$CACHE"
            fi
        else
            printf 'no internet\n' > "$CACHE"
        fi
    ) >/dev/null 2>&1 &
fi
