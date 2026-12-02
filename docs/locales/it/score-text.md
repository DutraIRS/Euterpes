# Testo dello spartito e modifica

Uno spartito è un file di testo LilyPond `.ly`. Euterpes usa quel testo come documento canonico e analizza un sottoinsieme supportato per ricavarne il modello interno dello spartito, usato per la visualizzazione e la riproduzione. In questo modo non è necessario mantenere un modello modificabile separato che potrebbe divergere dal file.

## Modello di modifica

Aprite o scrivete lo spartito nell'editor di testo. La vista live dello spartito riflette il testo analizzato; non è un editor di notazione indipendente. Il salvataggio conserva il testo scritto invece di rigenerare il file a partire dalla vista renderizzata. Se il parser non riconosce un costrutto, la sua rappresentazione nella vista live può essere incompleta. Prima di modificare spartiti importanti, conservate una copia di backup della sorgente.

La struttura minima di uno spartito è:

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

È un esempio della notazione LilyPond, non una garanzia che ogni comando o costrutto sia supportato dal parser attuale. Per un esempio incluso nel progetto, consultate `euterpes/resources/scores/welcome.ly`.

## Incisione

La tela integrata dello spartito offre una vista interattiva immediata. Se LilyPond è installato, l'applicazione può usarlo per un'anteprima incisa. Sono renderer distinti: la tela live privilegia la reattività, mentre LilyPond produce il risultato di qualità tipografica.

## Compatibilità e sicurezza

Euterpes non implementa l'intero linguaggio LilyPond. Scheme complesso, incisori personalizzati e comandi non supportati potrebbero non essere rappresentati dal parser live. Il sorgente LilyPond può eseguire codice Scheme durante la compilazione: non compilate spartiti di origine non attendibile senza averli prima esaminati. Gli importatori attuali e i formati supportati sono ancora in sviluppo; per il comportamento esatto di una copia del repository, controllate l'applicazione e i test del progetto.

Euterpes legge la parte comune di LilyPond, compresi i dieci brani della biblioteca. Fra le strutture riconosciute ci sono i gruppi irregolari, incluso `\scaleDurations`, accordi, legature, più voci e più righi.
