#!/bin/bash

. "$HOME/.config/uconsole/theme.env" 2>/dev/null || true

STATE=$(timeout 1s wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null) || exit 0
PERCENT=$(printf '%s\n' "$STATE" | awk '{printf "%d", $2*100}')
MUTED=$(printf '%s\n' "$STATE" | grep -c "MUTED")

if [ "$MUTED" -gt 0 ]; then
  PERCENT=0
  TITLE="Mute"
else
  TITLE="Vol"
fi

BG="#${UCONSOLE_BG:-1f2328}ee"
FG="#${UCONSOLE_FG:-f8fafc}"
HL="#${UCONSOLE_ACCENT1:-93cee9}"

command -v dunstify >/dev/null 2>&1 || exit 0

timeout 1s dunstify \
  -h string:x-dunst-stack-tag:osd \
  -h string:bgcolor:"$BG" \
  -h string:fgcolor:"$FG" \
  -h string:hlcolor:"$HL" \
  -h int:value:"$PERCENT" \
  -t 1200 \
  "$TITLE" "$PERCENT%" >/dev/null 2>&1 || true
