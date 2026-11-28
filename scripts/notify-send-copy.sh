#!/usr/bin/env bash
# notify-send-copy.sh - Wrapper for notify-send that also copies text to clipboard
# Usage: notify-send-copy [notify-send options] "Summary" ["Body"]

# Send notification first
notify-send "$@"

# Parse positional arguments (Summary & Body)
args=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        -u|--urgency|-t|--expire-time|-a|--app-name|-i|--icon|-c|--category|-h|--hint)
            shift 2
            ;;
        -*)
            shift
            ;;
        *)
            args+=("$1")
            shift
            ;;
    esac
done

text="${args[*]}"

if [[ -n "$text" ]]; then
    if command -v xclip &>/dev/null; then
        echo -n "$text" | xclip -selection clipboard
    elif command -v wl-copy &>/dev/null; then
        echo -n "$text" | wl-copy
    elif command -v xsel &>/dev/null; then
        echo -n "$text" | xsel -b
    fi
fi
