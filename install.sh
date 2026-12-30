#!/bin/sh
# Installs or updates every-skill for Claude Code on macOS and Linux.
# usage: sh install.sh [skills folder]
set -eu
src="$(cd "$(dirname "$0")" && pwd)/skills/every-skill"
target="${1:-$HOME/.claude/skills}"
dst="$target/every-skill"
if [ -L "$dst" ]; then echo "$dst is a link. Nothing was changed." >&2; exit 1; fi
if [ -e "$dst" ]; then
  if ! grep -q '^name: every-skill$' "$dst/SKILL.md" 2>/dev/null; then
    echo "$dst exists but is something else. Nothing was changed." >&2; exit 1
  fi
  rm -rf "$dst"
fi
mkdir -p "$target"
cp -R "$src" "$dst"
echo "Installed every-skill in $dst"
echo "Start a new Claude Code session and type /every-skill, or just ask for something."
