#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
#
# Puts the sketchif skill where your AI tools look for skills.
#
#   curl -fsSL https://raw.githubusercontent.com/jonaskahn/sketchif/main/install.sh | sh
#   sh install.sh --agent cursor --agent claude-code
#   sh install.sh --project
#   sh install.sh --edition core
#
# It changes only folders named "sketchif". Run it again to update.
set -eu

SKILL=sketchif
SITE="https://github.com/jonaskahn/$SKILL"
PLACE=home
PROJECT=$PWD
REF=
EDITION=full
EXTRAS=
AGENTS=
WORK=
OLD=
NEW=
DEST=

usage() {
	cat <<EOF
Usage: install.sh [options]

  --agent <id>      install for this agent (more: --agent cursor,codex)
  --project         install into this project, not for all projects
  --target <path>   the same, for the project in this folder
  --edition <name>  full: core and extras (this is the default), or core: only core
  --branch <name>   take this branch from GitHub
  --tag <name>      take this release from GitHub, like v0.1.0
  --list-agents     show the agents and their folders
  --help            this text

Without --agent it installs for every agent that it finds on this computer.
EOF
}

# id | folder that shows the agent is here | skills for all projects | skills in a project
agents() {
	config=${XDG_CONFIG_HOME:-$HOME/.config}
	claude=${CLAUDE_CONFIG_DIR:-$HOME/.claude}
	cat <<EOF
claude-code|$claude|$claude/skills|.claude/skills
codex|${CODEX_HOME:-$HOME/.codex}|$HOME/.agents/skills|.agents/skills
cursor|$HOME/.cursor|$HOME/.cursor/skills|.agents/skills
gemini-cli|$HOME/.gemini|$HOME/.gemini/skills|.agents/skills
github-copilot|$HOME/.copilot|$HOME/.copilot/skills|.agents/skills
opencode|$config/opencode|$config/opencode/skills|.agents/skills
windsurf|$HOME/.codeium/windsurf|$HOME/.codeium/windsurf/skills|.windsurf/skills
universal||$config/agents/skills|.agents/skills
EOF
}

fail() {
	printf 'Not installed: %s\n' "$*" >&2
	exit 1
}

# An install that stops half way puts the old skill back.
clean_up() {
	if [ -n "$OLD" ] && [ -d "$OLD/$SKILL" ]; then
		rm -rf "$DEST"
		mv "$OLD/$SKILL" "$DEST"
	fi
	for folder in "$OLD" "$NEW" "$WORK"; do
		[ -z "$folder" ] || rm -rf "$folder"
	done
}
trap clean_up EXIT
trap 'exit 130' INT TERM

pick_ref() {
	case "$2" in
	'' | -* | *..* | *[!A-Za-z0-9._/-]*) fail "\"$2\" can't be the name of a branch or tag" ;;
	esac
	[ -z "$REF" ] || fail "choose --branch or --tag, not both"
	REF="refs/$1/$2"
}

while [ $# -gt 0 ]; do
	case "$1" in
	--agent | --target | --edition | --branch | --tag) [ -n "${2:-}" ] || fail "$1 needs a value" ;;
	esac
	case "$1" in
	--agent) AGENTS="$AGENTS $(printf '%s' "$2" | tr ',' ' ')" ;;
	--target) PROJECT=$2 PLACE=project ;;
	--edition)
		case "$2" in core | full) EDITION=$2 ;; *) fail "there is no edition $2. Choose core or full" ;; esac
		;;
	--branch) pick_ref heads "$2" ;;
	--tag) pick_ref tags "$2" ;;
	--project) PLACE=project ;;
	--list-agents) agents | cut -d'|' -f1,3,4 | tr '|' '\t' && exit ;;
	-h | --help) usage && exit ;;
	*) fail "there is no option $1. Try --help" ;;
	esac
	case "$1" in
	--agent | --target | --edition | --branch | --tag) shift ;;
	esac
	shift
done

# This checkout when the script lies in one, and GitHub in every other case.
find_source() {
	here=$(dirname "$0")
	if [ -z "$REF" ] && [ -f "$0" ] && [ -f "$here/skills/$SKILL/SKILL.md" ]; then
		SOURCE="$here/skills/$SKILL" EXTRAS="$here/extras"
		return
	fi
	url=${SKETCHIF_URL:-$SITE/archive/${REF:-refs/heads/main}.tar.gz}
	if command -v curl >/dev/null; then
		curl -fsSL -o "$WORK/repo.tar.gz" "$url" || fail "can't download $url"
	else
		wget -qO "$WORK/repo.tar.gz" "$url" || fail "can't download $url"
	fi
	mkdir "$WORK/repo"
	tar -xzf "$WORK/repo.tar.gz" -C "$WORK/repo" --strip-components 1 || fail "can't unpack $url"
	SOURCE="$WORK/repo/skills/$SKILL" EXTRAS="$WORK/repo/extras"
	[ -f "$SOURCE/SKILL.md" ] || fail "there is no skill in $url"
}

choose_agents() {
	[ -z "$AGENTS" ] || return 0
	AGENTS=$(agents | while IFS='|' read -r id sign _; do
		[ -z "$sign" ] || [ ! -d "$sign" ] || printf '%s ' "$id"
	done)
	AGENTS=${AGENTS:-universal}
}

# One line for each place. Agents that share a folder get one copy.
places() {
	for id in $AGENTS; do
		row=$(agents | grep "^$id|") || fail "there is no agent $id. Try --list-agents"
		if [ "$PLACE" = project ]; then
			printf '%s/%s\n' "$PROJECT" "$(printf '%s' "$row" | cut -d'|' -f4)"
		else
			printf '%s\n' "$row" | cut -d'|' -f3
		fi
	done
}

put() {
	DEST="$1/$SKILL"
	if [ -e "$DEST" ] || [ -L "$DEST" ]; then
		grep -qx "name: $SKILL" "$DEST/SKILL.md" 2>/dev/null ||
			fail "$DEST isn't this skill, so it stays as it is"
	fi
	mkdir -p "$1"
	NEW=$(mktemp -d "$1/.$SKILL-new.XXXXXX")
	OLD=$(mktemp -d "$1/.$SKILL-old.XXXXXX")
	cp -R "$SOURCE" "$NEW/$SKILL"
	[ "$EDITION" = core ] || cp -R "$EXTRAS" "$NEW/$SKILL/extras"
	find "$NEW" -name __pycache__ -prune -exec rm -rf {} +
	[ ! -e "$DEST" ] || mv "$DEST" "$OLD/$SKILL"
	mv "$NEW/$SKILL" "$DEST"
	done_with=$OLD OLD=
	rm -rf "$done_with" "$NEW"
	NEW=
	printf 'Installed %s (%s)\n' "$DEST" "$EDITION"
}

[ -d "$PROJECT" ] || fail "there is no folder $PROJECT"
WORK=$(mktemp -d)
choose_agents
places >"$WORK/places"
find_source
if [ "$EDITION" = full ] && [ ! -f "$EXTRAS/index.md" ]; then
	EDITION=core
	echo 'This version has no extras yet, so you get core.'
fi
sort -u "$WORK/places" >"$WORK/each"
while IFS= read -r place; do
	put "$place"
done <"$WORK/each"

python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null ||
	echo 'The skill needs Python 3.10 or newer, and this computer has none in its path.'
echo 'Ready. Ask your agent: draw how our system works.'
