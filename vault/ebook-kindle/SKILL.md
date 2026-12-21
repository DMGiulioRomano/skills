---
name: ebook-kindle
description: Libri, ebook (EPUB/MOBI/PDF) e manga per il Kindle con KOReader: calibre, metadati e nomi (bookfix), controllo qualità senza aprirli, confronto tra versioni, riparazione di EPUB da scansione, trasferimento sul Kindle via SSH. Usare quando si parla di libri, ebook, Kindle, KOReader, calibre o manga da mettere sull'e-reader.
---

# Libri e manga per il Kindle

Kindle 11ª gen. con **KOReader**: legge EPUB direttamente, non convertire in
AZW3/MOBI. I **manga** hanno un repo dedicato: segui il `CLAUDE.md` di
`~/github/DMGiulioRomano/manga-library` (OCR, KCC, `Serie/Vol_NN`), questa skill
serve lì solo per il trasferimento (sezione Kindle).

## Strumenti

- `bookfix` (dotfiles, `~/.local/bin`): metadati e nome `cognome-nome-titolo.ext`,
  `-d DIR` sposta in `DIR/cognome-nome/` insieme alla `.sdr`. È interattivo:
  `bookfix -n` per la prova, `-y` per confermare; `-o` offline. **Usalo per nomi
  e autore**, non reinventare la convenzione.
- `bookcheck` (dotfiles): qualità di un EPUB senza aprirlo — corsivi ogni 1000
  parole, paragrafi spezzati, di una parola, enormi, OCR, titoli, voci d'indice,
  immagini. Euristico: guarda gli esempi che stampa prima di concludere
  (cronologie "1923", date "11 giugno", elenchi voluti sono falsi allarmi).
- calibre: `/Applications/calibre.app/Contents/MacOS/{ebook-meta,ebook-convert}`.
- Script di questa skill, in `${CLAUDE_SKILL_DIR}/scripts/`, tutti con `python3 -I`
  e solo libreria standard:
  - `epub2text.py libro.epub` — un paragrafo per riga, in ordine di lettura;
  - `compare_versions.py A B --from "prima frase" --to "ultima"` — diff parola per
    parola: pezzi mancanti e campione degli errori OCR di ciascuna versione;
  - `mobi2html.py in.mobi out.html` — testo di un MOBI senza calibre;
  - `reflow.py righe.txt out.html --title T --h2 REGEX` — riunisce in paragrafi un
    testo con una riga stampata per paragrafo e marca i titoli per l'indice.

## Problemi noti

L'utente usa questa skill su più computer: controlla l'ambiente invece di
darlo per scontato.

- Se calibre è più recente di quanto il sistema supporti (es. calibre 9.x su
  macOS 13), Qt non si carica: `ebook-meta` legge e scrive (stampa un traceback
  su `QBuffer` ma salva: verifica rileggendo), `ebook-convert` da HTML/EPUB
  funziona, **la lettura MOBI no** (usa `mobi2html.py`), l'editor grafico è
  inaffidabile. Se vedi `ImportError … QBuffer`, sei in questo caso.
- `ebook-meta -d 1957-01-01` può slittare all'anno prima per il fuso: usa `-06-15`.
- `--rights` non esiste in `ebook-meta`.
- `bookfix` vuole bash ≥ 4 (su macOS `/bin/bash` è la 3.2: cerca una bash
  recente da Homebrew o MacPorts). Controlla se `sed` è GNU o BSD prima di `sed -i`.

## Procedura

1. **Inventario**: `ebook-meta` su ogni file, `md5` per i doppioni, copertina
   (`--get-cover`, dimensioni con `sips`), `bookcheck`.
2. **Giudizio per libro**. Segni di scansione/OCR: produttore "Acrobat
   PDFWriter", "Microsoft Word", "e-book realizzato da …", calibre vecchio,
   0 corsivi, indice di 1-4 voci ("Avvio", "Part 1"), paragrafi spezzati,
   copertina 200-300 px. Gli ebook dell'editore hanno ISBN vero (Mondadori
   `978885…`), corsivi, indice completo.
3. **Se è da scansione, chiedi un'altra versione** all'utente invece di
   ripararla a mano: dì cosa cercare (editore, ISBN `978…`, niente PDF/OCR).
   Con più versioni: `md5` (doppioni), `bookcheck` su tutte, poi
   `compare_versions.py` sul solo testo del libro (escludi presentazioni e
   cronologie con `--from/--to`): blocchi presenti solo in una = testo mancante
   nell'altra. Conta anche ciò che bookcheck non vede: immagini (es. i tarocchi
   del *Castello*), note, postfazioni. Un MOBI può essere la stessa scansione
   di un EPUB ma con i paragrafi giusti: usalo come riferimento.
4. **Riparare solo se non c'è alternativa**: estrai le righe, `reflow.py`, poi
   `ebook-convert out.html libro.epub --level1-toc '//h:h1' --level2-toc '//h:h2'
   --chapter '//*[name()="h1" or name()="h2"]' --cover cop.jpg --language ita`.
   Per un EPUB quasi buono modifica l'HTML estratto e riconverti
   `epub → epub --use-auto-toc`. Correggi l'OCR solo dove è certo ("I1" → "Il");
   "E"/"È" non si corregge in automatico. Ricontrolla con `bookcheck`.
5. **Metadati** (dopo `bookfix`): lingua (`-l ita`: conta per sillabazione e
   dizionario di KOReader), editore, `--title-sort` senza articolo
   ("Barone rampante, Il"), serie se c'è (`-s "I nostri antenati" -i 1`), ISBN
   falsi (tutti zeri) tolti. Data: chiedi se l'utente vuole l'anno della prima
   edizione o dell'ebook (la prima volta si è usata la prima edizione).
6. **Mai cancellare**: originali e scarti nel Cestino con Finder
   (`osascript -e 'tell application "Finder" to delete (POSIX file "…" as alias)'`),
   così si ripristinano. Non toccare download in corso (`.part`).

## Kindle

- Via USB il Kindle è **MTP**: macOS non lo monta come disco. Invece di
  installare strumenti MTP si usa il **server SSH di KOReader** (Strumenti → Altro → Server SSH, porta
  2222, utente `root`). L'accesso è **solo a chiave**: ogni computer usa la propria,
  elencata in `/mnt/us/koreader/settings/SSH/authorized_keys`. Se la chiave di
  questo computer non c'è (`Permission denied (publickey)`): chiedi all'utente di
  attivare per un momento "Login senza password" e riavviare il server, entra
  con password vuota (`SSH_ASKPASS` che stampa una riga vuota,
  `SSH_ASKPASS_REQUIRE=force`), aggiungi la chiave pubblica senza duplicarla,
  verifica l'accesso a chiave e chiedi di togliere subito la spunta.
- IP variabile: prima `arp -an`, poi la porta 2222 sulla /24 della rete del computer
  (`nc -z -G 1 IP 2222` in parallelo). Il MAC Amazon inizia per `3c:e4:41`.
- `scp -O -P 2222 …` (serve `-O`: niente sftp). Verifica con `md5sum` remoto.
- Libri: `/mnt/us/documents/Libri/<cognome-nome>/<cognome-nome>-<titolo>.epub`
  (la home di KOReader; nomi come li fa `bookfix`). Manga: vedi `manga-library`.
- **Prima di scrivere** controlla se il titolo c'è già: confronta con `bookcheck`
  e guarda la `.sdr` accanto (`metadata.epub.lua`, `percent_finished`): se il
  libro è in lettura chiedi prima di sostituirlo, perché la posizione salvata
  può non valere per una versione diversa.
- A fine lavoro ricorda all'utente di spegnere il server SSH.
