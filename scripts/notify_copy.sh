#!/usr/bin/env bash
# notify_copy.sh - Select a recent notification from Dunst and copy it to clipboard
# Dependencies: dunst (dunstctl), jq, dmenu (or rofi), xclip (or wl-copy / xsel)

if ! command -v dunstctl &>/dev/null; then
    echo "Error: dunstctl is not installed or Dunst is not running." >&2
    exit 1
fi

if ! command -v jq &>/dev/null; then
    echo "Error: jq is required for JSON parsing." >&2
    exit 1
fi

# Move currently visible popups to history first
dunstctl close-all 2>/dev/null || true

# Fetch notification history from dunst
history_json=$(dunstctl history)

if [[ -z "$history_json" ]] || [[ "$(echo "$history_json" | jq '.data[0] | length')" -eq 0 ]]; then
    echo "No notification history found." >&2
    exit 0
fi

# Format items while filtering out feedback notifications
selected=$(echo "$history_json" | jq -r '
    .data[0][]? | 
    select(.summary.data != "Clipboard" and .summary.data != "Dunst Copy") |
    "\(.summary.data) \(.body.data // .message.data // "")"
' | dmenu -l 10 -i -p "Copy Notification:")

if [[ -n "$selected" ]]; then
    if command -v xclip &>/dev/null; then
        echo -n "$selected" | xclip -selection clipboard
    elif command -v wl-copy &>/dev/null; then
        echo -n "$selected" | wl-copy
    elif command -v xsel &>/dev/null; then
        echo -n "$selected" | xsel -b
    fi
fi
