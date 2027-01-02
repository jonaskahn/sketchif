#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-only
# Copyright (C) 2026 jonaskahn
# Read the whole installer before switching shells: sh can buffer piped input
# that would otherwise be lost when Bash inherits the stream.
exec bash -s -- "$0" "$@" <<'SKETCHIF_INSTALLER'
installer_path=$1
shift
# Install Sketchif without Node, Python, or Git. Requires Bash and tar,
# plus curl or wget when downloading instead of using a local checkout.
set -euo pipefail

repo=jonaskahn/sketchif
# For tests only: another address in place of GitHub, such as a server on this machine.
base=${SKETCHIF_BASE_URL:-https://github.com/$repo}
ref=''
kind=tags
source_set=0
scope=global
scope_set=0
edition=full
edition_set=0
target=$PWD
yes=0
uninstall=0
agents=()
destinations=()
stages=()
backups=()
written=()
keeps=()
download=''
committed=0
xdg=${XDG_CONFIG_HOME:-$HOME/.config}

# Keep ids and paths in sync with install.ps1 (vercel-labs/skills conventions).
ids=(claude-code codex cursor opencode gemini-cli github-copilot windsurf universal)
projects=(.claude/skills .agents/skills .agents/skills .agents/skills .agents/skills .agents/skills .windsurf/skills .agents/skills)
globals=("${CLAUDE_CONFIG_DIR:-$HOME/.claude}/skills" "$HOME/.agents/skills" "$HOME/.cursor/skills" "$xdg/opencode/skills" "$HOME/.gemini/skills" "$HOME/.copilot/skills" "$HOME/.codeium/windsurf/skills" "$xdg/agents/skills")
markers=("${CLAUDE_CONFIG_DIR:-$HOME/.claude}" "${CODEX_HOME:-$HOME/.codex}" "$HOME/.cursor" "$xdg/opencode" "$HOME/.gemini" "$HOME/.copilot" "$HOME/.codeium/windsurf" '')

# Terminal presentation follows Specwright's framed installer. Redirected output
# stays plain; narrow terminals omit the frame so prompts never wrap its edges.
framed=0
width=76
accent='' tint='' reset=''
if [[ -t 1 && ${TERM:-dumb} != dumb && -z ${NO_COLOR:-} ]]; then
    accent=$'\033[38;2;38;150;119m'
    tint=$'\033[38;2;151;213;205m'
    reset=$'\033[0m'
fi
border() {
    local line
    printf -v line '%*s' "$width" ''
    printf '%s%s%s%s%s\n' "$accent" "$1" "${line// /─}" "$2" "$reset"
}
row() {
    local text=${1:-} tone=${2:-} visible
    # Selection styling must not count toward the frame's visible width.
    visible=$(printf '%s' "$text" | sed $'s/\033\\[[0-9;]*m//g')
    if [[ $framed == 1 ]]; then
        if [[ ${#visible} -gt $width ]]; then text="${visible:0:$((width - 1))}…"; visible=$text; fi
        printf '%s│%s%s%s%s%*s%s│%s\n' "$accent" "$reset" "$tone" "$text" "$reset" "$((width - ${#visible}))" '' "$accent" "$reset"
    else
        printf '%s%s%s\n' "$tone" "$text" "$reset"
    fi
}
center() {
    local text=$1 canvas=${2:-${#1}} padding
    padding=$(((width - canvas) / 2))
    if [[ $padding -lt 0 ]]; then padding=0; fi
    printf -v text '%*s%s' "$padding" '' "$text"
    row "$text" "$accent"
}
section() {
    if [[ $framed == 1 ]]; then border '├' '┤'; fi
    row ''; row "  $1"; row ''
}
notice() {
    if [[ $framed == 1 ]]; then border '├' '┤'; fi
    row ''; row "  $1" "$accent"; row ''
}
close_screen() {
    if [[ $framed == 1 ]]; then border '└' '┘'; framed=0; fi
}
open_screen() {
    local columns=${COLUMNS:-80}
    if [[ -t 1 && ${TERM:-dumb} != dumb && $columns -ge 78 ]]; then framed=1; border '┌' '┐'; fi
    row ''
    # The S-shaped connector, square and circle from docs/logo.svg.
    center '   ▄██████████  ████' 20
    center '  ███           ████' 20
    center '  ███               ' 20
    center '   ▀██████████▄     ' 20
    center '             ▓▓▓    ' 20
    center '  ▄██▄       ▓▓▓    ' 20
    center '  ▀██▀▓▓▓▓▓▓▓▓▀     ' 20
    row ''
    center 'S K E T C H I F'
    center 'I N S T A L L E R'
    row ''; center "skills · $label"; row ''
}
fail() {
    if [[ $framed == 1 ]]; then notice "! $*"; fi
    close_screen
    printf '%s! %s%s\n' "$tint" "$*" "$reset" >&2
    exit 1
}
prompt() {
    if [[ $framed == 1 ]]; then row "  ▶ $1"; fi
    printf '%s  ▶ %s %s' "$accent" "$1" "$reset"
    read -r answer </dev/tty || fail 'Input closed'
}
# Arrow keys or number keys move the selection; Enter confirms, q cancels.
choose() {
    local title=$1 pick=0 key tail i line
    shift
    local options=("$@")
    row "  ▶ $title"
    while :; do
        line='  '
        for i in "${!options[@]}"; do
            if [[ $i == "$pick" ]]; then
                if [[ -n $accent ]]; then line+="${accent}"$'\033[7m'"[ ${options[$i]} ]${reset}  "
                else line+="[ > ${options[$i]} < ]  "; fi
            else line+="[${options[$i]}]  "; fi
        done
        row "$line"
        IFS= read -rsn1 key </dev/tty || fail 'Input closed'
        case $key in
            '') choice=$pick; return ;;
            q|Q) row '  Setup canceled. Nothing was changed.'; close_screen; exit 0 ;;
            $'\033')
                tail=''
                IFS= read -rsn2 -t 1 tail </dev/tty || true
                case $tail in '[C'|'[B') pick=$(((pick + 1) % ${#options[@]})) ;; '[D'|'[A') pick=$(((pick + ${#options[@]} - 1) % ${#options[@]})) ;; esac ;;
            [1-9]) if [[ $key -le ${#options[@]} ]]; then pick=$((key - 1)); fi ;;
        esac
        printf '\033[1A\r\033[2K'
    done
}
help() {
    cat <<'EOF'
Sketchif installer

Usage: sh install.sh [options]
  --agent <ids>     Comma-separated agent ids; may be repeated
  --global          Install for all projects (default)
  --project         Install for this project
  --target <path>   Install into this project directory
  --edition <name>  full: core and extras (default); core: the core skill only
  --version <v>     Download a release (2.6.0 becomes v2.6.0)
  --tag <name>      Download an exact tag
  --branch <name>   Download a branch
  --latest          Download main; it may be unfinished
  --uninstall       Remove the files this installer wrote, and nothing else
  --yes, -y         Use defaults without prompting
  --list-agents     Show supported ids and paths
  --help, -h        Show this help

Without --version, --tag, --branch or --latest, the newest finished release is
downloaded; a local checkout installs itself.
Without --agent, select detected agents, or universal if none are detected.
Re-running updates only the sketchif skill in the selected locations. It keeps
the installed edition, and saves files you changed in sketchif-backup-<date>.
--uninstall looks in every place above, or in those of --agent; it saves changed files too.
EOF
}
add_agents() {
    local value id known i
    value=${1//,/ }
    for id in $value; do
        known=0
        for i in "${!ids[@]}"; do
            if [[ $id == "${ids[$i]}" ]]; then known=1; fi
        done
        [[ $known == 1 ]] || fail "there is no agent $id. Try --list-agents"
        agents+=("$id")
    done
}
set_source() {
    [[ $source_set == 0 ]] || fail 'Choose one of --branch, --tag, --version or --latest'
    source_set=1
    kind=$1
    ref=$2
    [[ $ref =~ ^[A-Za-z0-9][A-Za-z0-9._/-]*$ && $ref != *..* ]] || fail "Invalid source ref: $ref"
}
while [[ $# -gt 0 ]]; do
    case $1 in
        --agent|--target|--edition|--branch|--tag|--version)
            [[ $# -ge 2 && -n $2 ]] || fail "Missing value for $1"
            case $1 in
                --agent) add_agents "$2" ;;
                --target) target=$2; scope=project; scope_set=1 ;;
                --edition)
                    [[ $2 == core || $2 == full ]] || fail "there is no edition $2. Choose core or full"
                    edition=$2; edition_set=1 ;;
                --branch) set_source heads "$2" ;;
                --tag) set_source tags "$2" ;;
                --version) set_source tags "v${2#v}" ;;
            esac
            shift 2 ;;
        --global|--project)
            next=${1#--}
            [[ $scope_set == 0 || $scope == "$next" ]] || fail 'Choose either --global or --project'
            scope=$next; scope_set=1; shift ;;
        --latest) set_source heads main; shift ;;
        --uninstall) uninstall=1; shift ;;
        --yes|-y) yes=1; shift ;;
        --list-agents)
            for i in "${!ids[@]}"; do printf '%s\t%s\t%s\n' "${ids[$i]}" "${projects[$i]}" "${globals[$i]}"; done
            exit 0 ;;
        --help|-h) help; exit 0 ;;
        *) fail "Unknown option: $1" ;;
    esac
done

# What this installer put into a skill folder: version, edition and a checksum for each file.
list=.install-list
sum=()
if command -v sha256sum >/dev/null 2>&1; then sum=(sha256sum)
elif command -v shasum >/dev/null 2>&1; then sum=(shasum -a 256)
fi
# One line a file: checksum, two spaces, path. Without a checksum tool, "-" stands in its place.
fingerprints() (
    export LC_ALL=C
    cd "$1" || exit 1
    if [[ ${#sum[@]} == 0 ]]; then find . -type f ! -path "./$list" ! -name .DS_Store | sed 's#^\./#-  #'
    else find . -type f ! -path "./$list" ! -name .DS_Store -exec "${sum[@]}" {} + | sed 's#^\([0-9a-f]*\) [ *]\./#\1  #'
    fi | sort -k 2
)
# The list lies in a folder that anyone can edit. One line that this installer would not write, such as
# a path that leads out of the folder, and none of it is used. Windows drops a dot or a space at the end
# of a name, so ".. " would lead out too.
sound_list() {
    [[ -f $1/$list && -r $1/$list && ! -L $1/$list ]] || return 1
    if LC_ALL=C grep -Evq '^#|^([0-9a-f]{64}|-)  [^/\:]+(/[^/\:]+)*$' "$1/$list"; then return 1; fi
    if LC_ALL=C grep -Eq '^[^#].*[. ](/|$)' "$1/$list"; then return 1; fi
}
# Can the user's files be told from ours? Names with a line break or a backslash would be misread.
comparable() {
    sound_list "$1" && [[ ${#sum[@]} -gt 0 ]] || return 1
    if grep -q '^-' "$1/$list"; then return 1; fi
    [[ -z $(find "$1" -name '*\\*' -o -name $'*\n*') ]]
}
version_of() { sed -n 's/^  version: "\([0-9.]*\)".*/\1/p' "$1/SKILL.md" 2>/dev/null || true; }
# Prints nothing where the skill is not installed. Older installers left no list.
installed_edition() {
    local found=''
    [[ -f $1/SKILL.md ]] || return 0
    if sound_list "$1"; then found=$(sed -n 's/^# edition: //p' "$1/$list"); fi
    if [[ $found != core && $found != full ]]; then
        found=core
        if [[ -d $1/extras ]]; then found=full; fi
    fi
    printf '%s' "$found"
}
parent_of() {
    if [[ $scope == global ]]; then printf '%s' "${globals[$1]}"; else printf '%s' "$target/${projects[$1]}"; fi
}
any_installed() {
    local id i
    for id in "${agents[@]}"; do
        for i in "${!ids[@]}"; do
            if [[ $id == "${ids[$i]}" && -n $(installed_edition "$(parent_of "$i")/sketchif") ]]; then return 0; fi
        done
    done
    return 1
}
# An empty backup folder beside the skill. A second one on the same day gets a number.
new_backup() {
    local name n=1
    name=$1/sketchif-backup-$(date +%Y-%m-%d)
    keep=$name
    while [[ -e $keep || -L $keep ]]; do n=$((n + 1)); keep=$name-$n; done
    mkdir -- "$keep"
    keeps+=("$keep")
}
copy_to_backup() {
    local path
    while IFS= read -r path; do
        mkdir -p -- "$(dirname "$keep/$path")"
        cp -RPp -- "$1/$path" "$keep/$path"
    done
}
# Agents load every folder that has a SKILL.md, so a backup must not have one.
defuse_backup() {
    local file
    find "$keep" ! -type d -name '[Ss][Kk][Ii][Ll][Ll].[Mm][Dd]' | while IFS= read -r file; do mv -- "$file" "$file.bak"; done
}
# Save what the user changed or added before the folder is replaced. When nobody can tell, save all of it.
# Behind a link nothing is lost: only the link goes.
save_edits() {
    local dest=$1 paths links count
    [[ -d $dest && ! -L $dest && -n $(ls -A "$dest") ]] || return 0
    if ! comparable "$dest"; then
        new_backup "$2"
        cp -RPp -- "$dest/." "$keep/"
        defuse_backup
        row '  · No way to tell your changes from our files there.'
        row "  · The old folder is saved whole, in ${keep##*/}"
        return
    fi
    paths=$(fingerprints "$dest" | { grep -Fxv -f "$dest/$list" || [[ $? == 1 ]]; } | sed 's/^[0-9a-f]*  //')
    links=$(cd "$dest" && find . -type l | sed 's#^\./##')
    if [[ -n $paths && -n $links ]]; then paths+=$'\n'; fi
    paths+=$links
    [[ -n $paths ]] || return 0
    new_backup "$2"
    copy_to_backup "$dest" <<<"$paths"
    defuse_backup
    report_backup "$paths"
}
report_backup() {
    local count
    count=$(($(wc -l <<<"$1")))
    row "  · Saved beside the skill, in ${keep##*/}: $count file(s)"
    sed -n '1,8s/^/      /p' <<<"$1" | while IFS= read -r path; do row "$path"; done
    if [[ $count -gt 8 ]]; then row "      and $((count - 8)) more"; fi
}
# The paths of $1 that are also in $2. Each path is there once, so a double is in both.
common() { printf '%s\n' "$1" "$2" | LC_ALL=C sort | uniq -d; }
# A file goes only when it is in the list and really lies in the folder: fingerprints() follows no link.
# The list goes last, so a run that was cut off can be repeated.
remove_folder() {
    local dest=$1 ours changed now path
    now=$(fingerprints "$dest")
    ours=$(common "$(sed -n 's/^[0-9a-f-]*  //p' "$dest/$list")" "$(sed 's/^[0-9a-f-]*  //' <<<"$now")")
    changed=$ours
    if comparable "$dest"; then
        changed=$(grep -Fxv -f "$dest/$list" <<<"$now" || [[ $? == 1 ]])
        changed=$(common "$ours" "$(sed 's/^[0-9a-f]*  //' <<<"$changed")")
    fi
    if [[ -n $changed ]]; then
        new_backup "$(dirname "$dest")"
        copy_to_backup "$dest" <<<"$changed"
        defuse_backup
        report_backup "$changed"
    fi
    while IFS= read -r path; do
        if [[ -n $path ]]; then rm -f -- "$dest/$path"; fi
    done <<<"$ours"
    rm -f -- "$dest/$list"
    find "$dest" -depth -type d -exec rmdir {} \; 2>/dev/null || true
    if [[ -d $dest ]]; then row "  ✓ Removed our files; yours stay in: $dest"
    else row "  ✓ Removed: $dest"; fi
}
uninstall_skill() {
    local id i dest seen=$'\n' kept=0 folders=()
    if [[ ${#agents[@]} == 0 ]]; then agents=("${ids[@]}"); fi
    section 'Uninstall Sketchif'
    for id in "${agents[@]}"; do
        for i in "${!ids[@]}"; do
            [[ $id == "${ids[$i]}" ]] || continue
            dest=$(parent_of "$i")/sketchif
            [[ -e $dest/SKILL.md || -e $dest/$list || -L $dest ]] || continue
            dest=$(cd "$(dirname "$dest")" && pwd -P)/sketchif
            [[ $seen != *$'\n'"$dest"$'\n'* ]] || continue
            seen+=$dest$'\n'
            if [[ -L $dest ]]; then kept=1; row "  · Kept, it is a link: $dest"
            elif ! sound_list "$dest"; then kept=1; row "  · Kept, no usable install list: $dest"
            else folders+=("$dest"); fi
        done
    done
    if [[ ${#folders[@]} == 0 ]]; then
        if [[ $kept == 1 ]]; then fail 'Nothing was removed. Without its list, nobody can tell our files from yours: install once more, then uninstall, or delete the folder yourself.'; fi
        row "  Nothing to remove ($scope). Try --project or --global for the other places."
        return
    fi
    row '  Will be removed:'
    for dest in "${folders[@]}"; do row "    $dest"; done
    if [[ $yes == 0 ]]; then
        [[ -t 1 && -r /dev/tty ]] || fail 'Nothing was removed. Add --yes to remove without a question.'
        choose 'Remove Sketchif from these folders?' 'Keep it' 'Remove'
        if [[ $choice == 0 ]]; then row '  Nothing was changed.'; return; fi
    fi
    for dest in "${folders[@]}"; do remove_folder "$dest"; done
    if [[ $kept == 1 ]]; then fail 'Some places were kept, see above.'; fi
}
if [[ $uninstall == 1 && ( $edition_set == 1 || $source_set == 1 ) ]]; then fail 'Use --uninstall without an edition or a version'; fi
[[ -d $target ]] || fail "Project directory does not exist: $target"
target=$(cd "$target" && pwd -P)
if [[ $uninstall == 1 ]]; then
    label=uninstall
    trap close_screen EXIT
    open_screen
    uninstall_skill
    exit 0
fi

root=''
if [[ $source_set == 0 && -f $installer_path ]]; then
    root=$(cd "$(dirname "$installer_path")" && pwd -P)
    if [[ ! -f $root/skills/sketchif/SKILL.md ]]; then root=''; fi
fi
if [[ -n $root ]]; then label='local checkout'; else label=${ref:-newest release}; fi
open_screen
if [[ ${#agents[@]} == 0 ]]; then
    for i in "${!ids[@]}"; do
        if [[ -n ${markers[$i]} && ( -d ${markers[$i]} || -d $target/${projects[$i]%/skills} && ${projects[$i]} != .agents/skills ) ]]; then
            agents+=("${ids[$i]}")
        fi
    done
    if [[ ${#agents[@]} == 0 ]]; then agents=(universal); fi
fi
# Read from the terminal so curl | bash can still offer interactive setup.
if [[ $yes == 0 && -t 1 && -r /dev/tty ]]; then
    section 'Make it yours'
    row "  Project: $target"
    row '  Arrow keys or numbers to move · Enter to pick · q to cancel'
    if [[ $scope_set == 0 ]]; then
        choose 'Where should the skill go?' 'All projects' 'This project'
        if [[ $choice == 1 ]]; then scope=project; fi
    fi
    row "  Selected agents: ${agents[*]}"
    choose 'Which agents?' 'Use selected' 'Enter ids'
    if [[ $choice == 1 ]]; then
        row "  Available: ${ids[*]}"
        prompt 'Agent ids (comma-separated):'
        if [[ -n $answer ]]; then agents=(); add_agents "$answer"; fi
    fi
    if [[ $edition_set == 0 ]]; then
        if any_installed; then choose 'Which edition?' 'Keep the installed one' 'Full: core and extras' 'Core only'
        else choose 'Which edition?' 'Full: core and extras' 'Core only'; choice=$((choice + 1)); fi
        if [[ $choice != 0 ]]; then edition_set=1; fi
        if [[ $choice == 2 ]]; then edition=core; fi
    fi
    choose 'Ready to install?' 'Install' 'Cancel'
    if [[ $choice == 1 ]]; then row '  Setup canceled. Nothing was changed.'; exit 0; fi
else
    section 'Use your selected settings'
    row '  · Running without prompts. Use --help for setup options.'
fi
row "  · Agents: ${agents[*]}"
row "  · Scope: $scope"
if [[ $edition_set == 0 ]] && any_installed; then row '  · Edition: the installed one; full in a new place'
else row "  · Edition: $edition"; fi

cleanup() {
    local status=$? i
    trap - EXIT
    if [[ $committed == 0 ]]; then
        for i in "${!destinations[@]}"; do
            if [[ ${written[$i]:-0} == 1 ]]; then rm -rf -- "${destinations[$i]}"; fi
            if [[ -n ${backups[$i]:-} && ( -e ${backups[$i]} || -L ${backups[$i]} ) ]]; then
                if ! mv -- "${backups[$i]}" "${destinations[$i]}"; then
                    printf 'Restore backup manually: %s\n' "${backups[$i]}" >&2
                    stages[$i]=''
                fi
            fi
        done
        for i in "${!keeps[@]}"; do rm -rf -- "${keeps[$i]}"; done
    else
        for i in "${!backups[@]}"; do
            if [[ -n ${backups[$i]} ]]; then rm -rf -- "${backups[$i]}"; fi
        done
    fi
    for i in "${!stages[@]}"; do
        if [[ -n ${stages[$i]} ]]; then rm -rf -- "${stages[$i]}"; fi
    done
    if [[ -n $download ]]; then rm -rf -- "$download"; fi
    if [[ $status != 0 ]]; then notice '! Installation failed; previous copies restored where possible.'; fi
    close_screen
    exit "$status"
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
# Returns 4 when the address does not exist, so that only then another one is tried.
fetch() {
    if command -v curl >/dev/null 2>&1; then
        curl --fail --location --silent --show-error --connect-timeout 15 --max-time 120 "$1" -o "$2" 2>"$2.error" && return
    elif command -v wget >/dev/null 2>&1; then
        wget --no-verbose --timeout=120 "$1" -O "$2" 2>"$2.error" && return
    else
        fail 'Install curl or wget to download the skill'
    fi
    if grep -Eiq 'error:?( HTTP/[0-9.]+)? 404' "$2.error"; then return 4; fi
    cat "$2.error" >&2
    return 1
}
# GitHub sends releases/latest on to the newest release that is neither a draft nor a pre-release.
# The address it ends at names the tag, so no API call and no JSON are needed.
newest_release() {
    local found=''
    if command -v curl >/dev/null 2>&1; then
        found=$(curl --fail --location --silent --show-error --head --connect-timeout 15 --max-time 60 -o /dev/null -w '%{url_effective}' "$base/releases/latest") || found=''
    elif command -v wget >/dev/null 2>&1; then
        found=$(wget --spider --server-response --timeout=60 "$base/releases/latest" 2>&1 | sed -n 's/^ *[Ll]ocation: *\([^ ]*\).*/\1/p' | tail -n 1) || found=''
    else
        fail 'Install curl or wget to download the skill'
    fi
    ref=${found##*/releases/tag/}
    [[ $ref =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || fail 'Could not find the newest release. Nothing was changed. Try again later, or name a release with --version.'
}
if [[ -z $root ]]; then
    if [[ $source_set == 0 && -z ${SKETCHIF_URL:-} ]]; then
        newest_release
        row "  · Newest release: $ref"
    fi
    download=$(mktemp -d "${TMPDIR:-/tmp}/sketchif-download.XXXXXXXX")
    row "  ▶ Downloading $repo@$ref"
    archive=$download/source.tar.gz
    root=$download/source
    mkdir "$root"
    # Sketchif publishes ZIP uploads, so install from the GitHub source archive.
    fetch "${SKETCHIF_URL:-$base/archive/refs/$kind/$ref.tar.gz}" "$archive" || fail "Could not download $ref. Nothing was changed."
    tar -xzf "$archive" -C "$root" --strip-components=1
    row '  ✓ Downloaded and unpacked the source'
fi
source_path=$root/skills/sketchif
[[ -f $source_path/SKILL.md ]] || fail 'Source has no skills/sketchif/SKILL.md'
source_path=$(cd "$source_path" && pwd -P)
new_version=$(version_of "$source_path")
# extras/ sits beside skills/ in the source and inside the skill folder once installed.
extras_source=''
if [[ $edition == full || $edition_set == 0 ]]; then
    if [[ -d $root/extras ]]; then extras_source=$(cd "$root/extras" && pwd -P)
    else row '  · This version has no extras yet, so you get core.'; fi
fi

# Stage every copy on its destination volume before changing any existing skill.
for id in "${agents[@]}"; do
    for i in "${!ids[@]}"; do
        [[ $id == "${ids[$i]}" ]] || continue
        parent=$(parent_of "$i")
        mkdir -p -- "$parent"
        parent=$(cd "$parent" && pwd -P)
        dest=$parent/sketchif
        duplicate=0
        for existing in "${destinations[@]+${destinations[@]}}"; do
            if [[ $existing == "$dest" ]]; then duplicate=1; fi
        done
        [[ $duplicate == 0 ]] || continue
        [[ $source_path != "$dest" && $source_path != "$dest/"* ]] || fail "Destination contains the source: $dest"
        if [[ -e $dest || -L $dest ]]; then
            grep -qx 'name: sketchif' "$dest/SKILL.md" 2>/dev/null || fail "$dest isn't this skill, so it stays as it is"
        fi
        stage=$(mktemp -d "$parent/.sketchif-stage.XXXXXXXX")
        stages+=("$stage")
        wanted=$edition
        if [[ $edition_set == 0 ]]; then wanted=$(installed_edition "$dest"); wanted=${wanted:-full}; fi
        if [[ -z $extras_source ]]; then wanted=core; fi
        cp -R "$source_path" "$stage/skill"
        find "$stage/skill" -name __pycache__ -prune -exec rm -rf {} +
        if [[ $wanted == full && -n $extras_source ]]; then cp -R "$extras_source" "$stage/skill/extras"; fi
        if [[ -f $root/LICENSE ]]; then cp "$root/LICENSE" "$stage/skill/LICENSE"; fi
        {
            printf '# Written by the Sketchif installer, so that an update can keep your changes.\n'
            printf '# version: %s\n# edition: %s\n' "$new_version" "$wanted"
            fingerprints "$stage/skill"
        } >"$stage/skill/$list"
        save_edits "$dest" "$parent"
        destinations+=("$dest")
    done
done
for i in "${!destinations[@]}"; do
    dest=${destinations[$i]}
    backups[$i]=''
    if [[ -e $dest || -L $dest ]]; then
        backups[$i]=${stages[$i]}/previous
        mv -- "$dest" "${backups[$i]}"
    fi
    mv -- "${stages[$i]}/skill" "$dest"
    written[$i]=1
done
committed=1
notice "✓ Successfully installed${new_version:+ v$new_version}"
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null ||
    row '  The skill needs Python 3.10 or newer, and this computer has none in its path.'
row '  Ready. Ask your agent: draw how our system works.'
close_screen
SKETCHIF_INSTALLER
