#!/usr/bin/env bash
# dunst_copy_fuzzel.sh - Select a Dunst notification using Fuzzel & copy to clipboard via wl-copy
# Requirements: dunst (dunstctl), jq, fuzzel, wl-clipboard (wl-copy)

set -euo pipefail

# Check for required tools
for cmd in dunstctl jq fuzzel wl-copy; do
    if ! command -v "$cmd" &>/dev/null; then
        echo "Error: Required command '$cmd' is missing." >&2
        exit 1
    fi
done

# Flush/close active on-screen notifications so Dunst moves them into history log
dunstctl close-all 2>/dev/null || true

# Fetch Dunst notification history JSON
history_json=$(dunstctl history)

# Extract and format appname + summary + body cleanly
# Filters out script-generated feedback notifications ("Clipboard", "Dunst Copy")
notifications=$(echo "$history_json" | jq -r '
    .data[0][]? | 
    select(.summary.data != "Clipboard" and .summary.data != "Dunst Copy") |
    [
        (if .appname.data != "" then "[\(.appname.data)]" else "" end),
        (.summary.data // ""),
        (.body.data // .message.data // "")
    ] | 
    map(select(. != "")) | 
    join(" ") | 
    gsub("\n"; " ") | 
    gsub("<[^>]*>"; "")
')

if [[ -z "$notifications" ]]; then
    echo "No notification history available." >&2
    exit 0
fi

# Present options using fuzzel in dmenu mode
selected=$(echo "$notifications" | fuzzel --dmenu --prompt="Copy Notification > " --width=100)

# Copy selected notification text to Wayland clipboard silently
if [[ -n "$selected" ]]; then
    echo -n "$selected" | wl-copy
fi
