#!/usr/bin/env bash
# Linka in ~/.claude/skills/ solo le skill elencate in core.txt.
# Le altre restano nel vault e si attivano on-demand con link-skill.sh.
# Rimuove i symlink rotti che puntano in questo repo (skill cancellate).
# Con --prune rimuove anche i link validi a skill NON core: serve per la
# migrazione una tantum, non nell'uso normale — un link on-demand attivato
# di proposito non va disfatto da un sync.
set -euo pipefail

PRUNE=0
[[ "${1:-}" == "--prune" ]] && PRUNE=1

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILLS_SRC="$REPO_DIR/vault"
SKILLS_DST="$HOME/.claude/skills"
CORE_FILE="$REPO_DIR/core.txt"

mkdir -p "$SKILLS_DST"

# core.txt -> lista, senza commenti e righe vuote
core_skills() {
    [[ -f "$CORE_FILE" ]] || return 0
    sed -e 's/#.*//' -e 's/[[:space:]]//g' "$CORE_FILE" | grep -v '^$' || true
}

is_core() {
    core_skills | grep -qxF "$1"
}

# Remove broken symlinks that point into this repo
for link in "$SKILLS_DST"/*; do
    if [[ -L "$link" && ! -e "$link" ]]; then
        target="$(readlink "$link")"
        # $REPO_DIR, non $SKILLS_SRC: così ripulisce anche i link a percorsi
        # vecchi dentro il repo (es. il precedente .claude/skills/)
        if [[ "$target" == "$REPO_DIR"* ]]; then
            echo "Removing broken symlink: $link"
            rm "$link"
        fi
    fi
done

# Con --prune: slinka le skill non-core ancora presenti (migrazione una tantum)
if [[ $PRUNE -eq 1 ]]; then
    for link in "$SKILLS_DST"/*; do
        [[ -L "$link" ]] || continue
        target="$(readlink "$link")"
        [[ "$target" == "$SKILLS_SRC"* ]] || continue
        name="$(basename "$link")"
        if ! is_core "$name"; then
            echo "Pruned (torna nel vault): $name"
            rm "$link"
        fi
    done
fi

# Linka le skill core mancanti
for skill_name in $(core_skills); do
    skill_dir="$SKILLS_SRC/$skill_name"
    target="$SKILLS_DST/$skill_name"
    if [[ ! -d "$skill_dir" ]]; then
        echo "Attenzione: core.txt elenca '$skill_name' ma non esiste nel vault" >&2
        continue
    fi
    if [[ ! -e "$target" && ! -L "$target" ]]; then
        ln -s "$skill_dir/" "$target"
        echo "Linked: $target"
    fi
done

# --- Migrazione: CLAUDE.md, rules e hook ora stanno nei dotfiles ---
# Fino a dicembre 2026 questo script collegava ~/.claude/CLAUDE.md e
# ~/.claude/rules/*.md ai file di questo repo. Ora li installa lo stow del
# pacchetto claude/ dei dotfiles. Qui si tolgono solo i vecchi link che
# puntano in questo repo (validi o rotti), così stow può prenderne il posto.
# I file reali e i link verso altri percorsi non si toccano.
old_links=("$HOME/.claude/CLAUDE.md")
for l in "$HOME/.claude/rules"/*; do old_links+=("$l"); done
for link in "${old_links[@]}"; do
    [[ -L "$link" ]] || continue
    if [[ "$(readlink "$link")" == "$REPO_DIR/"* ]]; then
        rm "$link"
        echo "Removed old config link (now in dotfiles): $link"
    fi
done
