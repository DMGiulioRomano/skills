---
name: zsh-autocomplete
description: Configura autocompletion zsh dinamica in un repository — analizza il Makefile per trovare target e variabili e crea .zsh_completions/_make_<slug> (più .envrc se servono variabili). Non tocca ~/.zshrc: il caricamento lo fa il loader generico dei dotfiles. Usa questa skill quando l'utente vuole aggiungere tab-completion a make in un repo o configurare .zsh_completions/.
---

# zsh-autocomplete

Configura tab-completion dinamica per `make` in un repo. Tutto vive nel repo stesso: la skill **non modifica mai `~/.zshrc`**.

## Come funziona

- Il loader generico sta nei dotfiles: `~/.zsh/repo-completions.zsh` (pacchetto `zsh` di `~/github/DMGiulioRomano/dotfiles`), caricato dal `.zshrc`.
- A ogni cambio di cartella (`chpwd`) il loader risale fino alla prima `.zsh_completions/` e fa `source` di tutti i suoi file `_*`.
- Un file il cui nome inizia con `_make` diventa il completamento di `make` (`compdef <nomefile> make`): per questo file e funzione devono avere lo stesso nome. Uscendo dal repo `make` torna a `_make` di zsh.
- `.envrc` (direnv) serve solo se i file del repo usano variabili, es. un alias `home='cd "$PROJ_ROOT"'`. Il completamento non ne ha bisogno.

## Passaggi

### 0. Verifica il loader

```bash
[ -f ~/.zsh/repo-completions.zsh ] && grep -q repo-completions ~/.zshrc
```

Se fallisce, avvisa l'utente che vanno installati i dotfiles (`./install.sh zsh` nel repo dotfiles) e non aggiungere niente a `~/.zshrc` di tua iniziativa.

### 1. Leggi il Makefile e proponi all'utente

Cerca variabili con `?=` che potrebbero puntare a directory, es. `STUDY ?=`, `YAML ?=`, `SCENE ?=`. Per ognuna, ipotizza la directory associata cercando nel repo una cartella con nome plausibile (`studies/` per `STUDY`, ecc.) o guardando come la variabile viene usata nel Makefile.

**Prima di fare qualsiasi cosa**, presenta all'utente un riepilogo e aspetta conferma:

```
Ho trovato queste variabili nel Makefile:

  STUDY ?=  →  directory: studies/   (trovata nel repo)
  YAML  ?=  →  directory: ?          (non riesco a dedurla)

I nomi che userei:
  - Funzione e file completion: _make_granulation_studies
  - Variabile root in .envrc:   GRANULATION_STUDIES_ROOT (solo se serve)

Confermi? Vuoi cambiare qualcosa?
```

Procedi solo dopo il via libera. Se l'utente corregge qualcosa, aggiorna tutti i nomi di conseguenza prima di andare avanti.

### 2. Determina i nomi

Dal nome della directory del repo (es. `granulation-studies`):
- `PROJ_UPPER`: uppercase + underscore, es. `GRANULATION_STUDIES`
- `PROJ_SLUG`: lowercase + underscore, es. `granulation_studies`
- Nome funzione e file: `.zsh_completions/_make_<proj_slug>` (devono iniziare con `_make`)

### 3. Crea `.zsh_completions/_make_<proj_slug>`

Template — una sezione per ogni variabile con directory, più il fallback a `_make`:

```zsh
_make_<proj_slug>() {
  local cur=${words[-1]}

  # VAR=<TAB> → lista sottocartelle di <dir>/
  if [[ $cur == VAR=* ]] && [[ -d <dir> ]]; then
    compadd -P 'VAR=' -- <dir>/*(/:t)
    return
  fi

  # Se c'è già un target nella riga (parola senza '='), proponi le variabili ?=
  local w has_target=0
  for w in ${words[2,-2]}; do
    [[ $w != *=* ]] && has_target=1 && break
  done

  if (( has_target )); then
    local -a vars
    vars=(${(f)"$(grep -h '^[A-Za-z_][A-Za-z0-9_]*[[:space:]]*?=' Makefile make/*.mk 2>/dev/null \
      | sed 's/[[:space:]]*?=.*//' \
      | sed 's/^[[:space:]]*//' \
      | sort -u)"})
    compadd -S '=' -- $vars
    return
  fi

  # Nessun target ancora: proponi i target .PHONY
  # Non delega a _make per evitare che zsh aggiunga i file della working directory.
  local -a targets
  targets=(${(f)"$(grep -h '^\.PHONY:' Makefile make/*.mk 2>/dev/null \
    | sed 's/^\.PHONY:[[:space:]]*//' \
    | tr ' ' '\n' \
    | sort -u)"})
  compadd -- $targets
}
```

Adatta il glob (`make/*.mk`) ai file che il progetto include nel Makefile.

### 4. `.envrc` (solo se serve)

Se l'utente vuole alias o funzioni che usano la radice del repo:

```bash
export <PROJ_UPPER>_ROOT="$PWD"
```

Se `.envrc` esiste già, aggiungi la riga solo se assente. Poi `direnv allow`. Se direnv non è installato, proponi di aggiungerlo a `tools.txt` dei dotfiles invece di installarlo da qui.

### 5. Comunica all'utente

- I file creati/modificati
- Che basta un `cd` nel repo (o un nuovo terminale) per attivare il completamento
- Come funziona: entrare nella cartella, anche in una sottocartella, attiva il completamento; uscire lo disattiva

## Note

- Niente `setup.sh` e niente target `make setup`: la colla è una sola, nei dotfiles. Se un repo ha ancora un vecchio `setup.sh` che scrive in `~/.zshrc`, proponi di rimuoverlo: con `~/.zshrc` linkato da stow scriverebbe nel repo dotfiles.
- Il loader usa `chpwd`, non direnv: non dipende da variabili d'ambiente, quindi non serve aspettare il `precmd` di direnv.
- `.zsh_completions/` è un punto di estensione: qualsiasi file `_*` aggiunto lì viene caricato (alias, funzioni, altri `compdef`) senza toccare niente fuori dal repo. Un file che non inizia con `_make` deve fare da sé il suo `compdef`.
