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
- `\break` e `\pageBreak`,
- la dimensione, il colore e lo stile richiesti da un markup, e i comandi di markup che un file
  definisce per sé senza Scheme,
- il foglio, la dimensione del rigo, le spaziature, i numeri di pagina e il piè di pagina fissati
  da `\paper`,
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
- righi nascosti finché sono vuoti, anche nella prima riga, con
  `\with { \override VerticalAxisGroup.remove-first = ##t }`.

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

## Due incisori

Il rigo che modifichi è l'incisore dal vivo di Euterpes: veloce, e abbastanza buono per leggere e modificare. Per la pagina che stampi, LilyPond incide meglio lo stesso testo. Vedi [Incisione con LilyPond](lilypond.md).

## Sicurezza

Il lettore di Euterpes non esegue mai codice Scheme. LilyPond sì, quando incide, quindi non incidere una partitura di una fonte non affidabile senza averla letta. Vedi [Privacy](privacy.md#sicurezza-dei-file-di-partitura).
