#!/bin/sh
# Install Humanise for the current user on macOS, Linux, or Windows (Git Bash / WSL).
#
# One line:
#   curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
#
# Options (when run as a file or with `sh -s --`):
#   --all            install into every known user-wide agent folder
#   --update         refresh every currently detected installed copy and Codex custom agents
#   --project        install into .agents/skills, .claude/skills, .grok/skills, and .codex/agents in the current folder
#   --symlink, --link  link tool-specific folders to the shared .agents copy (default; falls back to copy)
#   --copy           copy the skill into every target instead of linking
#   --source DIR     install from a local skill folder or repository checkout
#   --ref REF        release tag to download, or main/branch/commit for a source archive (default: latest)
#   --sha256 HASH    verify the download against this SHA-256 digest (release assets verify SHA256SUMS.txt by default)
#   --backup         save an existing installed copy under HUMANISE_BACKUP_DIR before replacing it
#   --uninstall      remove installed copies from the selected target folders
#   --dry-run        print the target folders without copying, removing, or downloading
#   --allow-source-fallback  permit an unverified source archive if a release asset download fails or a branch ref is used without --sha256
#   --help           show this help
#
# Environment overrides:
#   HUMANISE_REF         release tag, branch, commit, or latest to download (default: latest)
#   HUMANISE_HOME        home folder to install under (default: $HOME)
#   HUMANISE_SHA256      SHA-256 digest to verify the download
#   HUMANISE_ALLOW_SOURCE_FALLBACK  1 to allow the explicit legacy source-archive fallback
#   HUMANISE_BACKUP_DIR  folder for --backup copies (default: $HOME/.humanise/backups)
#   HERMES_HOME          Hermes home folder (default: $HOME/.hermes on POSIX or $HOME/AppData/Local/hermes on Windows)
#   CODEX_HOME           Codex config folder (default: $HOME/.codex)

set -eu

REPO="withkeshav/humanise"
NAME="humanise"
REF="${HUMANISE_REF:-latest}"
HASH="${HUMANISE_SHA256:-}"
HOME_DIR="${HUMANISE_HOME:-$HOME}"
ALL=0
PROJECT=0
UPDATE=0
COPY_MODE=0
DRY_RUN=0
BACKUP=0
UNINSTALL=0
ALLOW_SOURCE_FALLBACK=0
if [ "${HUMANISE_ALLOW_SOURCE_FALLBACK:-0}" = "1" ]; then
  ALLOW_SOURCE_FALLBACK=1
fi
SOURCE_ARG=""

usage() {
  cat <<'EOF'
Install Humanise for the current user on macOS, Linux, or Windows (Git Bash / WSL).

Usage:
  curl -fsSL https://raw.githubusercontent.com/withkeshav/humanise/main/install.sh | sh
  sh install.sh [--all] [--update] [--project] [--copy] [--source DIR] [--dry-run]

Options:
  --all            Install into every known user-wide agent folder.
  --update         Refresh every currently detected installed copy and Codex custom agents.
  --project        Install into .agents/skills, .claude/skills, .grok/skills, and .codex/agents in the current folder.
  --symlink, --link  Link tool-specific folders to the shared .agents copy (default; falls back to copy).
  --copy           Copy the skill into every target instead of linking.
  --source DIR     Use a local skill folder or repository checkout instead of downloading.
  --ref REF        Release tag to download, or main/branch/commit for a source archive (default: latest). Source archives require --sha256 or --allow-source-fallback.
  --sha256 HASH    Verify the download against this SHA-256 digest (release assets verify SHA256SUMS.txt by default).
  --backup         Save an existing installed copy under HUMANISE_BACKUP_DIR before replacing it.
  --uninstall      Remove installed copies from the selected target folders.
  --dry-run        Print the target folders without copying, removing, or downloading.
  --allow-source-fallback  Permit an unverified source archive if a release asset download fails or a branch ref is used without --sha256.
  --help           Show this help.

Environment:
  HUMANISE_REF         Release tag, branch, commit, or latest to download (default: latest).
  HUMANISE_HOME        Home folder to install under (default: $HOME).
  HUMANISE_SHA256      SHA-256 digest to verify the download.
  HUMANISE_ALLOW_SOURCE_FALLBACK  1 to allow the explicit legacy source-archive fallback.
  HUMANISE_BACKUP_DIR  Folder for --backup copies (default: $HOME/.humanise/backups).
  HERMES_HOME          Hermes home folder (default: $HOME/.hermes on POSIX or $HOME/AppData/Local/hermes on Windows).
  CODEX_HOME           Codex config folder (default: $HOME/.codex).
EOF
}

while [ "$#" -gt 0 ]; do
  case "$1" in
    --all) ALL=1 ;;
    --update) UPDATE=1 ;;
    --project) PROJECT=1 ;;
    --symlink|--link) COPY_MODE=0 ;;
    --copy) COPY_MODE=1 ;;
    --dry-run) DRY_RUN=1 ;;
    --allow-source-fallback) ALLOW_SOURCE_FALLBACK=1 ;;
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

TMP_DIR=""
cleanup() {
  if [ -n "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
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

if [ -z "$SRC" ] && [ "$DRY_RUN" -eq 0 ]; then
  if ! has_cmd curl; then
    echo "install.sh: curl is required for the one-line installer" >&2
    exit 1
  fi
  if ! has_cmd tar; then
    echo "install.sh: tar is required for the one-line installer" >&2
    exit 1
  fi
  TMP_DIR=$(mktemp -d "${TMPDIR:-/tmp}/humanise.XXXXXX")

  DOWNLOAD_NAME="$NAME.tar.gz"
  DOWNLOAD_FILE="$TMP_DIR/$DOWNLOAD_NAME"
  RELEASE_BASE=""
  USE_ARCHIVE=1
  ARCHIVE=""

  if [ "$REF" = "latest" ]; then
    RELEASE_BASE="https://github.com/$REPO/releases/latest/download"
    USE_ARCHIVE=0
  elif [ "$REF" = "main" ] || [ "$REF" = "master" ]; then
    ARCHIVE="https://github.com/$REPO/archive/$REF.tar.gz"
  else
    case "$REF" in
      v[0-9]*) RELEASE_BASE="https://github.com/$REPO/releases/download/$REF"; USE_ARCHIVE=0 ;;
      *) ARCHIVE="https://github.com/$REPO/archive/$REF.tar.gz" ;;
    esac
  fi

  if [ "$USE_ARCHIVE" -eq 1 ] && [ -z "$HASH" ] && [ "$ALLOW_SOURCE_FALLBACK" -ne 1 ]; then
    echo "install.sh: $REF is a source archive without a pinned SHA-256; pass --sha256 HASH or --allow-source-fallback to opt in." >&2
    exit 1
  fi
  if [ "$USE_ARCHIVE" -eq 1 ] && [ -z "$HASH" ] && [ "$ALLOW_SOURCE_FALLBACK" -eq 1 ]; then
    echo "install.sh: warning: downloading unverified source archive $ARCHIVE because --allow-source-fallback was set" >&2
  fi

  if [ "$USE_ARCHIVE" -eq 0 ]; then
    ARCHIVE="$RELEASE_BASE/$DOWNLOAD_NAME"
    echo "Downloading Humanise ($REF release asset)..."
    if ! curl -fsSL "$ARCHIVE" -o "$DOWNLOAD_FILE"; then
      if [ "$ALLOW_SOURCE_FALLBACK" -ne 1 ]; then
        echo "install.sh: could not download release asset $DOWNLOAD_NAME for $REF; refusing an unverified source-archive fallback. Pass --allow-source-fallback to opt in." >&2
        exit 1
      fi
      USE_ARCHIVE=1
      DOWNLOAD_FILE="$TMP_DIR/humanise.tar.gz"
      if [ "$REF" = "latest" ]; then
        echo "install.sh: warning: latest release asset unavailable; using the unverified main branch archive because --allow-source-fallback was set" >&2
        ARCHIVE="https://github.com/$REPO/archive/main.tar.gz"
      else
        echo "install.sh: warning: release asset unavailable; using the unverified $REF source archive because --allow-source-fallback was set" >&2
        ARCHIVE="https://github.com/$REPO/archive/$REF.tar.gz"
      fi
      curl -fsSL "$ARCHIVE" -o "$DOWNLOAD_FILE"
    fi
    if [ "$USE_ARCHIVE" -eq 0 ] && [ -z "$HASH" ]; then
      if ! curl -fsSL "$RELEASE_BASE/SHA256SUMS.txt" -o "$TMP_DIR/SHA256SUMS.txt"; then
        echo "install.sh: could not download SHA256SUMS.txt for $REF" >&2
        exit 1
      fi
      HASH=$(awk -v file="$DOWNLOAD_NAME" '$2 == file {print $1}' "$TMP_DIR/SHA256SUMS.txt" | head -n 1)
      if [ -z "$HASH" ]; then
        echo "install.sh: no SHA-256 entry for $DOWNLOAD_NAME in release SHA256SUMS.txt" >&2
        exit 1
      fi
    fi
  else
    echo "Downloading Humanise ($REF branch archive)..."
    curl -fsSL "$ARCHIVE" -o "$DOWNLOAD_FILE"
  fi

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
      ACTUAL=$(sha256sum "$DOWNLOAD_FILE" | awk '{print $1}')
    elif has_cmd shasum; then
      ACTUAL=$(shasum -a 256 "$DOWNLOAD_FILE" | awk '{print $1}')
    elif has_cmd openssl; then
      ACTUAL=$(openssl dgst -sha256 "$DOWNLOAD_FILE" | awk '{print $NF}')
    else
      echo "install.sh: no SHA-256 tool found (sha256sum, shasum, or openssl)" >&2
      exit 1
    fi
    ACTUAL=$(printf '%s' "$ACTUAL" | tr 'A-F' 'a-f')
    if [ "$ACTUAL" != "$EXPECTED" ]; then
      echo "install.sh: SHA-256 mismatch for download" >&2
      exit 1
    fi
    echo "Verified SHA-256."
  fi

  TAR_LIST=$(tar -tzf "$DOWNLOAD_FILE") || {
    echo "install.sh: downloaded archive is not a readable tar.gz" >&2
    exit 1
  }
  if printf '%s\n' "$TAR_LIST" | grep -Eq '(^/|(^|/)\.\.(/|$)|\\|(^|/)\.(/|$))'; then
    echo "install.sh: refusing archive with unsafe member paths" >&2
    exit 1
  fi
  if tar -tvzf "$DOWNLOAD_FILE" | awk 'BEGIN { bad=0 } { if (substr($1,1,1) != "-" && substr($1,1,1) != "d") bad=1 } END { exit bad ? 1 : 0 }'; then
    :
  else
    echo "install.sh: refusing archive with links or special entries" >&2
    exit 1
  fi
  tar -xzf "$DOWNLOAD_FILE" -C "$TMP_DIR"
  SKILL_FILE=$(find "$TMP_DIR" -maxdepth 5 -type f \( -path "*/skills/$NAME/SKILL.md" -o -path "*/$NAME/SKILL.md" \) | head -n 1)
  if [ -z "$SKILL_FILE" ]; then
    echo "install.sh: SKILL.md was not found in the download" >&2
    exit 1
  fi
  SRC=$(dirname -- "$SKILL_FILE")
fi
fi

ROOTS_LIST=""
add_root() {
  root="$1"
  if [ -z "$root" ]; then
    return 0
  fi
  case "
$ROOTS_LIST" in
    *"
$root"*) return 0 ;;
  esac
  ROOTS_LIST="${ROOTS_LIST}${root}
"
}

XDG_CONFIG="${XDG_CONFIG_HOME:-$HOME_DIR/.config}"
if [ -n "${HERMES_HOME:-}" ]; then
  HERMES_ROOT="$HERMES_HOME"
elif [ "${OS:-}" = "Windows_NT" ]; then
  HERMES_ROOT="$HOME_DIR/AppData/Local/hermes"
else
  case "$(uname -s 2>/dev/null || true)" in
    MINGW*|MSYS*|CYGWIN*) HERMES_ROOT="$HOME_DIR/AppData/Local/hermes" ;;
    *) HERMES_ROOT="$HOME_DIR/.hermes" ;;
  esac
fi
HERMES_SKILLS="$HERMES_ROOT/skills"
CODEX_BASE="${CODEX_HOME:-$HOME_DIR/.codex}"

CODEX_AGENTS_ROOT=""
if [ "$UPDATE" -eq 1 ]; then
  for candidate in \
    "$HOME_DIR/.agents/skills" \
    "$HOME_DIR/.claude/skills" \
    "$HERMES_SKILLS" \
    "$XDG_CONFIG/opencode/skills" \
    "$HOME_DIR/.gemini/config/skills" \
    "$HOME_DIR/.cursor/skills" \
    "$HOME_DIR/.grok/skills" \
    "$PWD/.agents/skills" \
    "$PWD/.claude/skills" \
    "$PWD/.grok/skills"; do
    if [ -e "$candidate/$NAME" ] || [ -L "$candidate/$NAME" ]; then
      add_root "$candidate"
    fi
  done
  if [ -d "$CODEX_BASE" ] || has_cmd codex; then
    CODEX_AGENTS_ROOT="$CODEX_BASE/agents"
  fi
  if ls "$PWD/.codex/agents"/humanise_*.toml >/dev/null 2>&1; then
    CODEX_AGENTS_ROOT="$PWD/.codex/agents"
  fi
elif [ "$PROJECT" -eq 1 ]; then
  add_root "$PWD/.agents/skills"
  add_root "$PWD/.claude/skills"
  add_root "$PWD/.grok/skills"
  CODEX_AGENTS_ROOT="$PWD/.codex/agents"
elif [ "$ALL" -eq 1 ]; then
  add_root "$HOME_DIR/.agents/skills"
  add_root "$HOME_DIR/.claude/skills"
  add_root "$HERMES_SKILLS"
  add_root "$XDG_CONFIG/opencode/skills"
  add_root "$HOME_DIR/.gemini/config/skills"
  add_root "$HOME_DIR/.cursor/skills"
  add_root "$HOME_DIR/.grok/skills"
  CODEX_AGENTS_ROOT="$CODEX_BASE/agents"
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
  if [ -d "$HOME_DIR/.cursor" ] || has_cmd cursor || has_cmd agent; then
    add_root "$HOME_DIR/.cursor/skills"
  fi
  if [ -d "$HOME_DIR/.grok" ] || has_cmd grok; then
    add_root "$HOME_DIR/.grok/skills"
  fi
  if [ -d "$CODEX_BASE" ] || has_cmd codex; then
    CODEX_AGENTS_ROOT="$CODEX_BASE/agents"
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
  done <<EOF
$ROOTS_LIST
EOF
  if [ -n "$CODEX_AGENTS_ROOT" ]; then
    if [ "$DRY_RUN" -eq 1 ]; then
      echo "  would remove Codex custom agents from $CODEX_AGENTS_ROOT"
    else
      REMOVED_CODEX=0
      for f in "$CODEX_AGENTS_ROOT"/humanise_*.toml; do
        if [ -e "$f" ]; then
          rm -f -- "$f"
          REMOVED_CODEX=1
        fi
      done
      if [ "$REMOVED_CODEX" -eq 1 ]; then
        echo "  - removed Codex custom agents from $CODEX_AGENTS_ROOT"
      else
        echo "  = not installed: Codex custom agents in $CODEX_AGENTS_ROOT"
      fi
    fi
  fi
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
  case "$root" in
    "$PWD/.agents/skills") canonical="$PWD/.agents/skills/$NAME" ;;
    "$HOME_DIR/.agents/skills") canonical="$HOME_DIR/.agents/skills/$NAME" ;;
    "$PWD"/*) canonical="$PWD/.agents/skills/$NAME" ;;
    *) canonical="$HOME_DIR/.agents/skills/$NAME" ;;
  esac
  if [ "$COPY_MODE" -eq 0 ] && [ "$dest" != "$canonical" ] && [ -d "$canonical" ]; then
    if ln -s "$canonical" "$dest" 2>/dev/null && [ -L "$dest" ]; then
      echo "  + $dest -> $canonical"
    else
      rm -rf -- "$dest"
      cp -R -- "$SRC" "$dest"
      echo "  + $dest (copy fallback)"
    fi
  else
    cp -R -- "$SRC" "$dest"
    echo "  + $dest"
  fi
done <<EOF
$ROOTS_LIST
EOF

if [ -n "$CODEX_AGENTS_ROOT" ]; then
  if [ "$DRY_RUN" -eq 1 ]; then
    echo "  would install Codex custom agents to $CODEX_AGENTS_ROOT"
  else
    mkdir -p -- "$CODEX_AGENTS_ROOT"
    if [ "$BACKUP" -eq 1 ] && ls "$CODEX_AGENTS_ROOT"/humanise_*.toml >/dev/null 2>&1; then
      BACKUP_ROOT="${HUMANISE_BACKUP_DIR:-$HOME_DIR/.humanise/backups}"
      mkdir -p -- "$BACKUP_ROOT"
      STAMP=$(date -u +%Y%m%dT%H%M%SZ)
      BACKUP_PATH="$BACKUP_ROOT/$NAME-codex-agents-$STAMP"
      mkdir -p -- "$BACKUP_PATH"
      cp -R -- "$CODEX_AGENTS_ROOT"/humanise_*.toml "$BACKUP_PATH"/
      echo "  backed up previous Codex custom agents to $BACKUP_PATH"
    fi
    rm -f -- "$CODEX_AGENTS_ROOT"/humanise_*.toml
    cp "$SRC"/agents/humanise_*.toml "$CODEX_AGENTS_ROOT"/
    echo "  + Codex custom agents in $CODEX_AGENTS_ROOT"
  fi
fi

if [ "$DRY_RUN" -eq 1 ]; then
  echo
  echo "Updates: copied folders are not auto-updated by npm or npx."
  echo "Refresh detected copies: sh install.sh --update"
  echo "PowerShell: powershell -ExecutionPolicy Bypass -File .\\install.ps1 -Update"
  echo "npx skills installs: rerun npx skills add withkeshav/humanise, then copy humanise_*.toml to ~/.codex/agents/ for Codex specialists."
  exit 0
fi

echo
echo "Done. Restart your AI tool if Humanise does not appear."
echo "Claude Code, Antigravity, Hermes, Grok Build: /humanise"
echo 'Codex: $humanise or /skills'
echo "ChatGPT desktop: @humanise"
echo "OpenCode, Cursor, Antigravity: ask for the Humanise skill."
echo "Gemini web app: upload platforms/gemini-web-app/SKILL.md. Grok web app: upload platforms/grok-web-app/SKILL.md."
echo "Claude Desktop, claude.ai, Duet: add the withkeshav/humanise marketplace, or upload platforms/claude-desktop/humanise-plugin.zip."
echo "ChatGPT web and chats without skills: upload dist/humanise.zip or paste dist/humanise-prompt.md."
echo
echo "Updates: copied folders are not auto-updated by npm or npx."
echo "Refresh detected copies: sh install.sh --update"
echo "PowerShell: powershell -ExecutionPolicy Bypass -File .\\install.ps1 -Update"
echo "npx skills installs: rerun npx skills add withkeshav/humanise, then copy humanise_*.toml to ~/.codex/agents/ for Codex specialists."
VERIFY_SCRIPT="$PWD/.agents/skills/$NAME/scripts/humanise.py"
if [ ! -f "$VERIFY_SCRIPT" ]; then
  VERIFY_SCRIPT="$HOME_DIR/.agents/skills/$NAME/scripts/humanise.py"
fi
if [ -f "$VERIFY_SCRIPT" ]; then
  echo "Verify if Python 3.9+ is installed: python \"$VERIFY_SCRIPT\" doctor"
fi
