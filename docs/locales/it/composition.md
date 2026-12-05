# Composizione: strumenti, estensioni e parti

Il gruppo **Strumenti** della scheda **Partitura** aggiunge strumenti, controlla che i righi siano adatti alle rispettive estensioni e salva un rigo come parte separata. Ogni modifica avviene nel testo, quindi **Ctrl+Z** la annulla. (Prima questi strumenti avevano una pagina tutta loro; ora stanno con gli altri strumenti di scrittura.)

## Aggiungere uno strumento

Premi **Aggiungi strumento** e scegline uno dal suo menu. Il rigo viene aggiunto sotto gli altri, con il nome dello strumento (il nome è disegnato a sinistra della prima riga, come in una partitura stampata), con la sua chiave, la tonalità della partitura e delle pause, ed Euterpes ti porta alla pagina Scrivi per riempirlo.

Uno strumento traspositore è scritto come lo legge chi lo suona e suonato all'altezza reale: il rigo di un clarinetto in si bemolle è scritto un tono sopra di come suona, nella sua tonalità, ed Euterpes lo sa (il `\transposition` di LilyPond).

Gli strumenti sono ottavino, flauto, oboe, clarinetto in si bemolle, fagotto, corno in fa, tromba in si bemolle, trombone, tuba, violino, viola, violoncello, contrabbasso e pianoforte.

## Cambiare lo strumento di un rigo

Premi **Cambia strumento**, scegli il rigo e poi lo strumento (una partitura con un solo rigo elenca subito gli strumenti). Euterpes scrive su quel rigo nome, timbro (`midiInstrument`), trasposizione e chiave del nuovo strumento, lasciando invariate le note e le altre impostazioni del rigo. Un pianoforte non cambia chiave, perché i suoi due righi ne hanno già una ciascuno. La musica al di fuori di `\new Staff` riceve un rigo. Se un rigo non si può cambiare senza cambiarne un altro, come due righi che condividono la musica che contiene la loro chiave, Euterpes lo dice e lascia stare il testo.

Con un [soundfont](playback.md#il-tuo-soundfont), il rigo suona poi con il suono dello strumento.

## Controllare l'estensione

Premi **Strumenti…**. La finestra **Strumenti** si apre accanto alla partitura, senza bloccarla. In **Un rigo della partitura**, scegli un **Rigo**. Euterpes deduce lo strumento dal nome del rigo e ne controlla subito l'estensione; cambia **Suonato da** per controllarlo con un altro. Il risultato è «Ogni nota rientra» oppure le note fuori estensione, elencate con le loro battute. Cliccane una per vederla selezionata sulla partitura, mentre la finestra resta aperta per la successiva. **Usa per questo rigo** dà al rigo quello strumento. La finestra può anche aggiungere, nominare, ordinare e rimuovere righi, ed estrarre una parte.

Le estensioni considerate sono quelle pratiche scritte, dalla nota più grave alla più acuta. In un rigo associato a uno strumento, le note fuori estensione sono disegnate in rosso sullo schermo; le esportazioni e le stampe restano invariate.

## Estrarre una parte

Premi **Estrai parte** e scegli il rigo dal suo menu (oppure premi **Estrai questa parte…** nella finestra Strumenti). Euterpes salva quel rigo come partitura a sé, nel file che scegli: il testo della partitura senza gli altri righi, così la parte conserva legature, dinamica, parole e testi. L'originale non cambia.
