# Per iniziare

## Requisiti

- Windows 10 o successivo, a 64 bit, oppure un desktop Linux a 64 bit: provato su Debian 13; Ubuntu 24.04 o successivo e le altre distribuzioni con glibc 2.39 o successiva dovrebbero funzionare.
- Un dispositivo di uscita audio.
- Facoltativo: una tastiera MIDI o un microfono, per [esercitarsi](practice.md) e [registrare](recording.md).
- Facoltativo: [LilyPond](https://lilypond.org/) 2.24 o successivo, per un'incisione di qualità da stampa.

## Installare

1. Scarica **Euterpes-Setup.exe** dall'[ultima versione](https://github.com/DutraIRS/Euterpes/releases/latest) ed eseguilo. Oppure decomprimi **Euterpes-Portable.zip** ed esegui `Euterpes.exe`.
2. Il programma di installazione chiede quale soundfont scaricare, se vuoi, e dove tenere la tua **libreria** di pezzi (*Documents\Euterpes\Library* a meno che tu non scelga un'altra cartella); vedi [La libreria](library.md#scegliere-la-posizione). Un'installazione silenziosa accetta `/LIBRARY=<cartella>` e `/SOUNDFONT=light|standard|best|none`.
3. Il programma di installazione può anche creare un'icona sul desktop e associare i file `.ly` a Euterpes, così un doppio clic li apre. Euterpes tiene una sola finestra: un file aperto mentre è in esecuzione va in quella finestra, che chiede prima di salvare le tue modifiche e viene in primo piano.

Ogni pacchetto è nell'[ultima versione](https://github.com/DutraIRS/Euterpes/releases/latest), ciascuno con il suo checksum SHA-256 in `SHA256SUMS.txt`:

| Pacchetto | Per | Come |
|---|---|---|
| **Euterpes-Setup.exe** | Windows 10 e 11, 64 bit | Eseguilo. Chiede del soundfont e della libreria, come sopra. |
| **Euterpes-Portable.zip** | Windows, senza installare | Decomprimilo dove vuoi ed esegui `Euterpes.exe`. Impostazioni e log vanno in `%LOCALAPPDATA%\Euterpes`, come con il programma di installazione, e la prima volta chiede dove tenere la libreria. |
| **Microsoft Store** | Windows | Scaricalo dallo Store; lo Store lo tiene aggiornato. |
| **Euterpes-Linux-amd64.deb** | Debian e Ubuntu | `sudo apt install ./Euterpes-Linux-amd64.deb` |
| **Euterpes-Linux-x86_64.tar.gz** | Qualsiasi Linux a 64 bit | Estrailo dove vuoi ed esegui `Euterpes/Euterpes`. |
| **Euterpes-Linux-x86_64.flatpak** | Qualsiasi Linux con Flatpak | `flatpak install --user ./Euterpes-Linux-x86_64.flatpak`, poi `flatpak run io.github.dutrairs.euterpes` |
| **Snap Store** | Qualsiasi Linux con snapd | `sudo snap install euterpes`, o dallo [Snap Store](https://snapcraft.io/euterpes), che lo tiene aggiornato. |

Il suono richiede PortAudio (`libportaudio2`), che il .deb installa; per un'incisione di qualità da stampa, `sudo apt install lilypond`. Il Flatpak può leggere la tua cartella home e usa i dispositivi audio; lo snap chiede lo stesso tramite le sue interfacce.

Euterpes non richiede account né internet.

## Il primo avvio

**Dovresti vedere** la pagina Scrivi con l'*Epitaffio di Seikilos* aperto: il testo LilyPond a sinistra, il rigo a destra e la barra di riproduzione in basso.

Una sola volta possono essere proposte due cose:

- **Scegli la tua libreria.** Scegli una cartella per la tua [libreria](library.md). Quella predefinita è *Documents\Euterpes\Library*. Vi vengono messi dieci pezzi da provare. Dopo il programma di installazione per Windows, che l'ha già chiesto, questo passo viene saltato e la libreria viene riempita subito.
- **Viaggio di Orfeo.** Una breve avventura che insegna il programma, un'abilità alla volta. Scegli *Inizia l'avventura* o *Non ora*. Ti aspetta nel menu **Aiuto** quando vuoi.

## La finestra

Una barra a sinistra sceglie la pagina:

| Pagina | Scorciatoia | Per |
|---|---|---|
| Scrivi | Ctrl+1 | Il testo e il rigo. |
| Pratica | Ctrl+2 | Suonare la tua parte. |
| Accordatore | Ctrl+3 | Accordare uno strumento. |
| Metronomo | Ctrl+4 | Un clic con un pendolo che oscilla. |
| Libreria | Ctrl+5 | I tuoi pezzi. |

Sotto la barra: **Dona** (Euterpes è gratuito; Dona apre Ko-fi) e **Opzioni** (Ctrl+,).

La barra in basso ha Riproduci, Ferma, il tempo, un pulsante per il metronomo, gli interruttori di microfono e audio e un contatore dei problemi del testo.

## Aprire una partitura

Premi **Ctrl+O** e scegli un file `.ly`. Puoi anche avviare Euterpes con un file: `Euterpes.exe piece.ly`, oppure trascinare un file da Esplora file o da un gestore di file sulla finestra: un file `.ly` si apre, e qualsiasi altro (MusicXML, MIDI, una registrazione, una pagina scansionata) viene importato. Per altri tipi di file vedi [Importare ed esportare](import-export.md).

Premi **Ctrl+S** per salvare. Euterpes salva esattamente il testo che vedi. Se un altro programma ha modificato il file da quando Euterpes lo ha letto, prima ti viene chiesta conferma, e quella versione viene conservata accanto con un altro nome.

## Temi e lingua

*Visualizza ▸ Tema del programma* (oppure Opzioni) offre Segui Windows (su Linux, Segui il sistema), Chiaro, Scuro, Seppia, Mezzanotte, Nero e Contrasto elevato. La scelta viene ricordata. *Opzioni ▸ Generale ▸ Lingua* sceglie la lingua, usata dal prossimo avvio, e *Opzioni ▸ Accessibilità* la dimensione dell'intero programma, dal 100 al 200 %. Le Opzioni hanno anche *Va' a capo automaticamente nell'editor al bordo della finestra*: disattivato di base, così una battuta lunga resta su una sola riga del testo; spuntalo per mandare invece a capo il testo alla larghezza del pannello.

## Aggiornamenti

Circa quattro secondi dopo l'avvio, Euterpes fa una sola richiesta HTTPS a `https://dutrairs.github.io/Euterpes/version.json`. Invia la versione del programma nello user agent e nient'altro. Se esiste una versione più recente, un piccolo avviso dice in una frase cosa c'è di nuovo e offre **Scarica**; compare una volta per versione. **Scarica** apre lo Snap Store per uno snap, il `.deb` più recente per un'installazione da `.deb`, il Microsoft Store su Windows e, negli altri casi, i download del sito. Su Windows l'avviso aspetta che il Microsoft Store offra la nuova versione, il che può richiedere alcuni giorni dalla sua uscita. Gli errori sono silenziosi.

Per disattivare il controllo, togli la spunta a *Aiuto ▸ Controlla gli aggiornamenti all'avvio* o all'opzione omonima nelle Opzioni.

## Disinstallare

Usa *Impostazioni ▸ App* o il programma di disinstallazione nella cartella di installazione. Mostra una casella non spuntata, **Delete the library, the settings, the logs and the caches** (è solo in inglese): premi *OK* così com'è e se ne va solo il programma, così puoi reinstallare senza perdere nulla. Vedi [Privacy](privacy.md#dove-sono-i-tuoi-dati) per sapere cosa c'è dove.

## Avviare dal codice sorgente

Gli sviluppatori possono avviare Euterpes da un ambiente Python 3.12; vedi [Sviluppo](development.md).
