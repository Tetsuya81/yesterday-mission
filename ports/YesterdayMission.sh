#!/bin/bash
# Yesterday Mission v1.0.0 - Ports launcher (Pygame)
DIR="$(cd "$(dirname "$0")" && pwd)"
GAMEDIR="$DIR/yesterday_mission"
LOG="$GAMEDIR/yesterday_mission.log"
mkdir -p "$GAMEDIR"
{
  echo "=== YesterdayMission launch $(date) ==="
  uname -a
  python3 --version
  python3 -c "import pygame; print('pygame', pygame.version.ver)"
  grep -m1 "^VERSION" "$GAMEDIR/main.py" || true
} >> "$LOG" 2>&1
export PYTHONUNBUFFERED=1
cd "$GAMEDIR" || exit 1
python3 "$GAMEDIR/main.py" >> "$LOG" 2>&1
