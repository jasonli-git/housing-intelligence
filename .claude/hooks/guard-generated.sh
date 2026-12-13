#!/bin/sh
# A Claude Code PreToolUse hook (.claude/settings.json): refuses an Edit or Write to a
# generated file, and says what to edit instead (ARCHITECTURE #574). Exit 2 blocks the
# tool call and hands the message on stderr back to Claude.
path=$(jq -r '.tool_input.file_path // empty')
case "$path" in
  docs/STORIES.md | */docs/STORIES.md)
    echo "docs/STORIES.md is generated: edit web/lib/storyRegister.ts, then run 'cd web && npm run stories:register' (CLAUDE.md, Stories register)." >&2
    exit 2
    ;;
esac
exit 0
