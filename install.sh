#!/bin/bash
# Installs the excalidraw-chat-preview skill for Claude Code (~/.claude/skills) and Codex (~/.agents/skills),
# and the exprev command in ~/.local/bin.
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; SKILL="$HERE/skills/excalidraw-chat-preview"
for d in "$HOME/.claude/skills" "$HOME/.agents/skills"; do
  mkdir -p "$d"; rm -rf "$d/excalidraw-chat-preview"; ln -s "$SKILL" "$d/excalidraw-chat-preview"; echo "skill -> $d"
done
mkdir -p "$HOME/.local/bin"; ln -sf "$SKILL/scripts/exprev.py" "$HOME/.local/bin/exprev"; echo "command -> ~/.local/bin/exprev"
command -v uv >/dev/null || echo "Install uv first: https://docs.astral.sh/uv/"
[[ "$(uname)" == Darwin ]] && echo "Claude desktop app on macOS: run macos/install-link-handler.sh --claim-ircs and set EXPREV_SCHEME=ircs"
