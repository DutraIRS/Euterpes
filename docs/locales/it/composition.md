# Composizione: strumenti, estensioni e parti

Il gruppo **Strumenti** della scheda **Partitura** aggiunge strumenti, controlla che i righi siano adatti alle rispettive estensioni e salva un rigo come parte separata. Ogni modifica avviene nel testo, quindi **Ctrl+Z** la annulla.

## Aggiungere uno strumento

Premi **Aggiungi strumento** e scegline uno. Il nuovo rigo viene aggiunto in fondo, con nome, chiave, armatura e pause, poi si apre la pagina Scrivi.

Gli strumenti traspositori sono scritti come li legge l'esecutore e suonano all'altezza reale. Per esempio, il rigo di un clarinetto in si bemolle è scritto un tono più in alto e nella relativa armatura. Sono disponibili ottavino, flauto, oboe, clarinetto in si bemolle, fagotto, corno in fa, tromba in si bemolle, trombone, tuba, violino, viola, violoncello, contrabbasso e pianoforte.

## Cambiare lo strumento di un rigo

Premi **Cambia strumento**, scegli rigo e strumento. Euterpes scrive nome, timbro (`midiInstrument`), trasposizione e chiave del nuovo strumento, lasciando le note e le altre impostazioni. Un pianoforte non cambia chiave, perché i suoi due righi ne hanno già una ciascuno. La musica al di fuori di `\new Staff` riceve un rigo. Se la modifica implicherebbe anche cambiare un altro rigo, Euterpes lo segnala senza alterare il testo.

Con un [soundfont](soundfonts.md), il rigo usa il timbro dello strumento.

## Controllare l'estensione

Premi **Strumenti…**. Nella finestra **Strumenti**, scegli un **Rigo**: Euterpes ne deduce lo strumento dal nome e controlla subito l'estensione; cambia **Suonato da** per provarne un altro. Il risultato è «Ogni nota rientra» oppure l'elenco delle note fuori estensione, con le misure. Fai clic su una voce per selezionarla nella partitura. **Usa per questo rigo** assegna lo strumento.

La finestra permette anche di aggiungere, nominare, ordinare ed eliminare righi ed estrarre una parte. Le estensioni considerate sono quelle pratiche scritte, dalla nota più grave alla più acuta. In un rigo associato a uno strumento, le note fuori estensione sono disegnate in rosso sullo schermo; le esportazioni e le stampe restano invariate.

## Estrarre una parte

Premi **Estrai parte** e scegli il rigo, oppure **Estrai questa parte…** nella finestra Strumenti. Euterpes salva quel rigo come partitura autonoma, conservando legature, dinamiche, indicazioni e testo. La partitura originale non cambia.
