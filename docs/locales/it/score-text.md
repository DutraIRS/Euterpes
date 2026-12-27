# Testo della partitura

Una partitura è un file di testo LilyPond `.ly`. Euterpes usa quel testo come unica copia della partitura e lo legge in un modello per disegnarla, suonarla e modificarla sul rigo. Il salvataggio scrive esattamente il testo che vedi. Vedi [Scrivere musica](writing.md) per come modificarlo.

Una partitura minima:

```lilypond
\version "2.24.0"
\score {
  \new Staff {
    \time 4/4
    \tempo 4 = 80
    c'4 d' e' f'
  }
  \layout { }
}
```

Il file incluso `euterpes/resources/library_seed/seikilos-epitaph/seikilos-epitaph.ly` (*L'epitaffio di Seikilos*, con un disegno sopra il nome del compositore, una pagina di parole sotto la musica, e le sue parole in greco e in lettere latine) è un esempio più grande.

## Cosa viene capito

Euterpes legge la parte comune di LilyPond, compresi i dieci brani della libreria:

- altezze relative e assolute, in qualsiasi lingua dei nomi delle note di LilyPond (scelta anche con `\include "english.ly"`),
- accordi, legature di valore, legature di portamento, gruppi irregolari (anche `\scaleDurations`), appoggiature, e più voci e righi (`\new Staff`, `\new PianoStaff`, `\parallelMusic`, `\change Staff`),
- chiavi, tonalità, metri, indicazioni di andamento e ripetizioni,
- i file accanto alla partitura inclusi con `\include`, mostrati e suonati; le loro note si
  modificano nel loro file,
- `\break`, `\pageBreak` e `\noBreak`, e `\autoBreaksOff` (anche `\autoLineBreaksOff` e `\autoPageBreaksOff`), dopo il quale righe e pagine si interrompono solo dove lo dice il file,
- la dimensione, il colore e lo stile richiesti da un markup, e i comandi di markup che un file
  definisce per sé senza Scheme,
- il foglio, la dimensione del rigo, le spaziature, i numeri di pagina e il piè di pagina impostati da `\paper`, e dove sta ogni riga (`line-break-system-details`): il suo `Y-offset` è misurato come lo misura LilyPond, dalla cima dell'area della musica della pagina alla cima dell'inchiostro della riga, qualunque cosa la pagina contenga sopra, e `alignment-distances` distanzia i suoi righi,
- un `\markup` di primo livello prima di uno `\score`, stampato sopra la sua musica,
- dinamica, articolazioni, fermate, trilli e gli altri ornamenti e segni comuni,
- il pedale di risonanza (`\sustainOn`, `\sustainOff`), parole sulle note (`^"dolce"`, `-\markup`),
- i nomi brevi che un file dà da sé ai segni, letti come il file li definisce: con `sn = \sustainOn`
  e `sf = \sustainOff`, `\sf` rilascia il pedale invece di indicare uno sforzando,
- un'immagine sopra il nome del compositore: `composer = \markup \center-column { \image #Y #16
  "picture.png" "Name" }` nell'`\header`, con il PNG accanto alla partitura (16 è la sua altezza in
  spazi del rigo), l'immagine e il nome centrati l'una sull'altro al margine destro; oppure
  sopra il titolo, come `dedication`; anche LilyPond 2.24 e successivi la stampano,
- parole sotto la musica: ogni `\markup` di primo livello dopo di essa è un paragrafo, con spazio
  tra i paragrafi: `\justify-string` riempie la larghezza (Euterpes fa anche rientrare la prima
  riga; LilyPond no), `\wordwrap-string` lo allinea a bandiera, `\fill-line` centra una riga,
  `\center-column { ... }` centra più righe tenute insieme, ciascuna nel suo `\italic`
  o `\bold`; `\with-url` crea un collegamento che si apre con un clic,
- una prefazione: un `\bookpart` che contiene solo markup occupa pagine proprie, `\pageBreak` inizia la successiva, con `\box \column` incorniciato e `\justify-line` distribuito sulla sua `line-width`,
- righi nascosti finché sono vuoti, anche nella prima riga, con
  `\with { \override VerticalAxisGroup.remove-first = ##t }`,
- l'aspetto dei numeri di battuta all'inizio delle righe, in `\context { \Score … }`: `\omit BarNumber`, e `\override BarNumber` con `font-size`, `font-series`, `font-shape`, `self-alignment-X` e `padding`,
- il numero di una battuta dove non è il successivo del conteggio: `\set Score.currentBarNumber = #20`,
- un nome nel `\header` su più righe: `composer = \markup \right-column { "Franz Schubert" "(1797-1828)" }`, oppure `\column` o `\center-column`,
- le intestazioni e i piè di pagina (`oddHeaderMarkup`, `oddFooterMarkup`): righe in una `\column` distanti quanto dice il suo `baseline-skip`, `\pad-markup` per lo spazio intorno, `\hspace` prima di una riga, e `\if \on-first-page`, `\unless \on-first-page` o `\if \on-last-page`,
- l'aspetto del testo cantato, in `\context { \Lyrics … }`: `\override LyricText` con `font-size`, `font-series` e `font-shape`, e `\override VerticalAxisGroup` con `nonstaff-relatedstaff-spacing.basic-distance` (dal rigo alla prima strofa), `nonstaff-unrelatedstaff-spacing.padding` (lo spazio fino al rigo sotto le parole) e `nonstaff-nonstaff-spacing.minimum-distance` (da strofa a strofa),
- dove sta una riga di dinamiche e forcelle, dal centro del rigo: `\once \override DynamicLineSpanner.Y-offset = #-6`, e una dinamica spostata dalla sua nota: `-\tweak extra-offset #'(1.5 . 0)\f`,
- quanto è grande un'indicazione di tempo e dove sta: `\once \override Score.MetronomeMark.font-size` e `extra-offset`,
- a che distanza dalla chiave stanno le armature di chiave, per tutta la partitura: `\override Score.Clef.space-alist.key-signature = #'(minimum-space . 3.5)`.

Legature di portamento, legature di valore, articolazioni, fermate, trilli e dinamica vengono disegnati sul rigo.

Ciò che Euterpes non capisce resta nel testo, mai cancellato, ed è elencato come problema: sottolineato nel testo, spiegato quando il mouse ci si appoggia, e contato nella barra in basso. Il resto della partitura viene comunque mostrato e suonato. Le cose che il lettore conserva ma non disegna non sono problemi.

## Aggiunte proprie di Euterpes

Un file può portare dati che legge solo Euterpes (per esempio da dove viene un'immagine), in due
modi sicuri per LilyPond:

- **campi `\header` personalizzati**, i cui nomi possono contenere trattini (`euterpes-source = "..."`);
  LilyPond conserva i campi di intestazione sconosciuti senza lamentarsi, e
- **funzioni che non fanno nulla, con argomenti stringa semplici**, definite in un blocco all'inizio del file
  (`euterpes-note = #(define-void-function (text) (string?) #t)`) e chiamate al livello principale,
  dentro la musica o attorno alla musica (`\euterpes-note "from page 12 of the scan"`). Il file si compila
  con qualsiasi LilyPond senza include, ed Euterpes conserva ogni chiamata e i suoi argomenti byte per byte.

Entrambi vengono letti in silenzio: non sono problemi, e nessuna nota va persa a causa loro.

### Comandi muti

Dove LilyPond non ha una scrittura per ciò che serve a una pagina, lo dicono i comandi propri di Euterpes: funzioni che non fanno nulla, che LilyPond esegue e ignora, e che l'incisore di Euterpes segue ([ADR 12](adr/012-silent-commands.md)). Un file che ne chiama uno lo definisce in un blocco che Euterpes scrive dopo `\version`, tra `% euterpes-commands: begin` e `% euterpes-commands: end`. Senza il blocco LilyPond non potrebbe eseguire il file, perciò `check` segnala un avviso.

| Comando | Dice |
|---|---|
| `\euterpes-bars "e1 e2 … en"` | Scritto dove inizia la prima battuta di una riga, come `line-break-system-details`: dove inizia la stanghetta che chiude ogni battuta della riga, in spazi del rigo dall'estremità sinistra delle sue linee (dopo il rientro), un numero per battuta. Le note di ogni battuta sono distribuite sulla sua larghezza, e la riga finisce all'ultimo numero. |
| `\euterpes-places "x1 x2 \| x3 … xn"` | Scritto accanto a `\euterpes-bars`: dove stanno le note della riga, battuta per battuta, con un segno di stanghetta tra le battute. Un numero per ogni momento della battuta in cui qualcosa inizia su un rigo qualsiasi: il centro delle teste delle note, o della pausa, negli stessi spazi del rigo. Una battuta senza numeri, o con un conteggio diverso da quello dei suoi momenti (una a cui è stata aggiunta una nota), è spaziata da Euterpes. |
| `\euterpes-space "n"` | Scritto al livello principale, tra partiture e markup: `n` spazi del rigo di posto in più lì sulla pagina di Euterpes, o in meno se negativo. La pagina di LilyPond non si sposta; `\vspace` sposta entrambe. |

## Due incisori

Il rigo che modifichi è l'incisore dal vivo di Euterpes: veloce, e abbastanza buono per leggere e modificare. Per la pagina che stampi, LilyPond incide meglio lo stesso testo. Vedi [Incisione con LilyPond](lilypond.md).

## Sicurezza

Il lettore di Euterpes non esegue mai codice Scheme. LilyPond sì, quando incide, quindi non incidere una partitura di una fonte non affidabile senza averla letta. Vedi [Privacy](privacy.md#sicurezza-dei-file-di-partitura).
