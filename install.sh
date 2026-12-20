#!/bin/sh
# Install Humanise for the current user on macOS, Linux, or Windows (Git Bash / WSL).
#
# One line:
#   curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
#
# Options (when run as a file or with `sh -s --`):
#   --all            install into every known user-wide agent folder
#   --project        install into .agents/skills and .claude/skills in the current folder
#   --source DIR     install from a local skill folder or repository checkout
#   --ref REF        branch or tag to download (default: main)
#   --sha256 HASH    verify the downloaded archive against this SHA-256 digest
#   --backup         save an existing installed copy under HUMANISE_BACKUP_DIR before replacing it
#   --uninstall      remove installed copies from the selected target folders
#   --dry-run        print the target folders without copying or removing anything
#   --help           show this help
#
# Environment overrides:
#   HUMANISE_REF         branch or tag to download (default: main)
#   HUMANISE_HOME        home folder to install under (default: $HOME)
#   HUMANISE_SHA256      SHA-256 digest to verify the downloaded archive
#   HUMANISE_BACKUP_DIR  folder for --backup copies (default: $HOME/.humanise/backups)

set -eu

REPO="withkeshav/humanise"
NAME="humanise"
REF="${HUMANISE_REF:-main}"
HASH="${HUMANISE_SHA256:-}"
HOME_DIR="${HUMANISE_HOME:-$HOME}"
ALL=0
PROJECT=0
DRY_RUN=0
BACKUP=0
UNINSTALL=0
SOURCE_ARG=""

usage() {
  cat <<'EOF'
Install Humanise for the current user on macOS, Linux, or Windows (Git Bash / WSL).

Usage:
  curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
  sh install.sh [--all] [--project] [--source DIR] [--dry-run]

Options:
  --all            Install into every known user-wide agent folder.
  --project        Install into .agents/skills and .claude/skills in the current folder.
  --source DIR     Use a local skill folder or repository checkout instead of downloading.
  --ref REF        Branch or tag to download (default: main).
  --sha256 HASH    Verify the downloaded archive against this SHA-256 digest.
  --backup         Save an existing installed copy under HUMANISE_BACKUP_DIR before replacing it.
  --uninstall      Remove installed copies from the selected target folders.
  --dry-run        Print the target folders without copying or removing anything.
  --help           Show this help.

Environment:
  HUMANISE_REF         Branch or tag to download (default: main).
  HUMANISE_HOME        Home folder to install under (default: $HOME).
  HUMANISE_SHA256      SHA-256 digest to verify the downloaded archive.
  HUMANISE_BACKUP_DIR  Folder for --backup copies (default: $HOME/.humanise/backups).
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --all) ALL=1 ;;
    --project) PROJECT=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --backup) BACKUP=1 ;;
    --uninstall) UNINSTALL=1 ;;
    --ref)
      shift
      if [ "$#" -eq 0 ]; then
        echo "install.sh: --ref needs a branch or tag" >&2
        exit 2
      fi
      REF="$1"
      ;;
    --sha256)
      shift
      if [ "$#" -eq 0 ]; then
        echo "install.sh: --sha256 needs a hex digest" >&2
        exit 2
      fi
      HASH="$1"
      ;;
    --source)
      shift
      if [ "$#" -eq 0 ]; then
        echo "install.sh: --source needs a directory" >&2
        exit 2
      fi
      SOURCE_ARG="$1"
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "install.sh: unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
  shift
done

TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/humanise.XXXXXX")
cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT INT TERM

has_cmd() {
  command -v "$1" >/dev/null 2>&1
}

if [ "$UNINSTALL" -eq 0 ]; then
SRC=""
if [ -n "$SOURCE_ARG" ]; then
  if [ -f "$SOURCE_ARG/SKILL.md" ]; then
    SRC="$SOURCE_ARG"
  elif [ -f "$SOURCE_ARG/skills/$NAME/SKILL.md" ]; then
    SRC="$SOURCE_ARG/skills/$NAME"
  else
    echo "install.sh: no SKILL.md in $SOURCE_ARG" >&2
    exit 2
  fi
elif [ -n "${0:-}" ] && [ -f "$0" ]; then
  SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
  if [ -f "$SCRIPT_DIR/skills/$NAME/SKILL.md" ]; then
    SRC="$SCRIPT_DIR/skills/$NAME"
  fi
fi

if [ -z "$SRC" ]; then
  if ! has_cmd curl; then
    echo "install.sh: curl is required for the one-line installer" >&2
    exit 1
  fi
  if ! has_cmd tar; then
    echo "install.sh: tar is required for the one-line installer" >&2
    exit 1
  fi
  ARCHIVE="https://github.com/$REPO/archive/$REF.tar.gz"
  echo "Downloading Humanise ($REF)..."
  curl -fsSL "$ARCHIVE" -o "$TMP_DIR/humanise.tar.gz"
  if [ -n "$HASH" ]; then
    EXPECTED=$(printf '%s' "$HASH" | tr 'A-F' 'a-f' | tr -d '[:space:]')
    case "$EXPECTED" in
      ""|*[!0-9a-f]*) echo "install.sh: --sha256 needs a 64-character hex digest" >&2; exit 2 ;;
    esac
    if [ "${#EXPECTED}" -ne 64 ]; then
      echo "install.sh: --sha256 needs a 64-character hex digest" >&2
      exit 2
    fi
    if has_cmd sha256sum; then
      ACTUAL=$(sha256sum "$TMP_DIR/humanise.tar.gz" | awk '{print $1}')
    elif has_cmd shasum; then
      ACTUAL=$(shasum -a 256 "$TMP_DIR/humanise.tar.gz" | awk '{print $1}')
    elif has_cmd openssl; then
      ACTUAL=$(openssl dgst -sha256 "$TMP_DIR/humanise.tar.gz" | awk '{print $NF}')
    else
      echo "install.sh: no SHA-256 tool found (sha256sum, shasum, or openssl)" >&2
      exit 1
    fi
    ACTUAL=$(printf '%s' "$ACTUAL" | tr 'A-F' 'a-f')
    if [ "$ACTUAL" != "$EXPECTED" ]; then
      echo "install.sh: SHA-256 mismatch for downloaded archive" >&2
      exit 1
    fi
    echo "Verified SHA-256."
  fi
  tar -xzf "$TMP_DIR/humanise.tar.gz" -C "$TMP_DIR"
  SKILL_FILE=$(find "$TMP_DIR" -maxdepth 5 -type f -path "*/skills/$NAME/SKILL.md" | head -n 1)
  if [ -z "$SKILL_FILE" ]; then
    echo "install.sh: SKILL.md was not found in the downloaded archive" >&2
    exit 1
  fi
  SRC=$(dirname -- "$SKILL_FILE")
fi
fi

ROOTS_FILE="$TMP_DIR/roots"
: > "$ROOTS_FILE"

add_root() {
  root="$1"
  if [ -z "$root" ]; then
    return 0
  fi
  if grep -Fqx -- "$root" "$ROOTS_FILE"; then
    return 0
  fi
  printf '%s\n' "$root" >> "$ROOTS_FILE"
}

XDG_CONFIG="${XDG_CONFIG_HOME:-$HOME_DIR/.config}"
HERMES_SKILLS="${HERMES_HOME:-$HOME_DIR/.hermes}/skills"

if [ "$PROJECT" -eq 1 ]; then
  add_root "$PWD/.agents/skills"
  add_root "$PWD/.claude/skills"
elif [ "$ALL" -eq 1 ]; then
  add_root "$HOME_DIR/.agents/skills"
  add_root "$HOME_DIR/.claude/skills"
  add_root "$HERMES_SKILLS"
  add_root "$XDG_CONFIG/opencode/skills"
  add_root "$HOME_DIR/.gemini/config/skills"
  add_root "$HOME_DIR/.gemini/skills"
  add_root "$HOME_DIR/.cursor/skills"
  add_root "$HOME_DIR/.copilot/skills"
  add_root "$HOME_DIR/.grok/skills"
else
  add_root "$HOME_DIR/.agents/skills"
  add_root "$HOME_DIR/.claude/skills"
  add_root "$HERMES_SKILLS"

  if [ -d "$XDG_CONFIG/opencode" ] || has_cmd opencode; then
    add_root "$XDG_CONFIG/opencode/skills"
  fi
  if [ -d "$HOME_DIR/.gemini/config" ] || has_cmd antigravity || has_cmd agy; then
    add_root "$HOME_DIR/.gemini/config/skills"
  fi
  if [ -d "$HOME_DIR/.gemini" ] || has_cmd gemini || has_cmd antigravity || has_cmd agy; then
    add_root "$HOME_DIR/.gemini/skills"
  fi
  if [ -d "$HOME_DIR/.cursor" ] || has_cmd cursor || has_cmd agent; then
    add_root "$HOME_DIR/.cursor/skills"
  fi
  if [ -d "$HOME_DIR/.copilot" ] || has_cmd copilot; then
    add_root "$HOME_DIR/.copilot/skills"
  fi
  if [ -d "$HOME_DIR/.grok" ] || has_cmd grok; then
    add_root "$HOME_DIR/.grok/skills"
  fi
fi

if [ "$UNINSTALL" -eq 1 ]; then
  echo "Uninstalling Humanise..."
  while IFS= read -r root; do
    if [ -z "$root" ]; then
      continue
    fi
    dest="$root/$NAME"
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "  would remove $dest"
      continue
    fi
    if [ -e "$dest" ]; then
      rm -rf -- "$dest"
      echo "  - removed $dest"
    else
      echo "  = not installed: $dest"
    fi
  done < "$ROOTS_FILE"
  exit 0
fi

echo "Installing Humanise..."
BACKUP_COUNT=0
while IFS= read -r root; do
  if [ -z "$root" ]; then
    continue
  fi
  dest="$root/$NAME"
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "  would install to $dest"
    continue
  fi
  if [ "$BACKUP" -eq 1 ] && [ -e "$dest" ]; then
    BACKUP_ROOT="${HUMANISE_BACKUP_DIR:-$HOME_DIR/.humanise/backups}"
    mkdir -p -- "$BACKUP_ROOT"
    STAMP=$(date -u +%Y%m%dT%H%M%SZ)
    BACKUP_PATH="$BACKUP_ROOT/$NAME-$STAMP-$BACKUP_COUNT"
    BACKUP_COUNT=$((BACKUP_COUNT + 1))
    cp -R -- "$dest" "$BACKUP_PATH"
    echo "  backed up previous copy to $BACKUP_PATH"
  fi
  rm -rf -- "$dest"
  mkdir -p -- "$root"
  cp -R -- "$SRC" "$dest"
  echo "  + $dest"
done < "$ROOTS_FILE"

if [ "$DRY_RUN" -eq 1 ]; then
  exit 0
fi

echo
echo "Done. Restart your AI tool if Humanise does not appear."
echo "Claude Code, Antigravity, Hermes, Grok Build: /humanise"
echo 'Codex: $humanise or /skills'
echo "ChatGPT desktop: @humanise"
echo "OpenCode, Cursor, Gemini CLI, Copilot: ask for the Humanise skill."
echo "Gemini Apps, Grok web, Claude web, ChatGPT web: upload dist/gemini/humanise/SKILL.md or paste dist/humanise-prompt.md."
