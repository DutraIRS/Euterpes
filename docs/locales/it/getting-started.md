# Per iniziare

## Requisiti

- Windows 10 o successivo, a 64 bit, oppure un desktop Linux a 64 bit: provato su Debian 13; Ubuntu 24.04 o successivo e le altre distribuzioni con glibc 2.39 o successiva dovrebbero funzionare.
- Un dispositivo di uscita audio.
- Facoltativo: una tastiera MIDI o un microfono, per [esercitarsi](practice.md) e [registrare](recording.md).
- Facoltativo: [LilyPond](https://lilypond.org/) 2.24 o successivo, per un'incisione di qualità tipografica.
- Facoltativo: [Audiveris](https://audiveris.github.io/audiveris/), per leggere spartiti scansionati.

## Installare

1. Scarica **Euterpes-Setup.exe** dall'[ultima versione](https://github.com/DutraIRS/Euterpes/releases/latest) ed eseguilo. Oppure decomprimi **Euterpes-Portable.zip** ed esegui `Euterpes.exe`.
2. Il programma di installazione può anche creare un'icona sul desktop e associare i file `.ly` a Euterpes, così un doppio clic li apre.

Su Linux, installa **Euterpes-Linux-amd64.deb** su Debian o Ubuntu (`sudo apt install ./Euterpes-Linux-amd64.deb`), oppure decomprimi **Euterpes-Linux-x86_64.tar.gz** dove vuoi ed esegui `Euterpes/Euterpes`. Su un sistema con Flatpak, scarica [**Euterpes-Linux-x86_64.flatpak**](https://github.com/DutraIRS/Euterpes/releases/latest/download/Euterpes-Linux-x86_64.flatpak) dalla release, installa il file locale con `flatpak install --user ./Euterpes-Linux-x86_64.flatpak` e avvialo con `flatpak run io.github.dutrairs.euterpes`; non è un pacchetto Flathub. Il suono richiede PortAudio (`libportaudio2`), che il .deb installa; per un'incisione di qualità tipografica, `sudo apt install lilypond`. Flatpak può leggere la cartella home e usare i dispositivi audio.

Euterpes non richiede account né internet.

## Il primo avvio

**Dovresti vedere** la pagina Scrivi con il *Canto di Seikilo* aperto: il testo LilyPond a sinistra, il pentagramma a destra e la barra di riproduzione in basso.

Una sola volta possono essere proposte due cose:

- **Scegli la tua libreria.** Scegli una cartella per la tua [libreria](library.md). Per impostazione predefinita è *Documents\Euterpes\Library*. Vi vengono messi dieci brani da provare.
- **Il viaggio di Orfeo.** Una breve avventura che insegna il programma, abilità per abilità. Scegli *Inizia l'avventura* o *Non ora*. Resta nel menu **Aiuto**.

## La finestra

Una barra a sinistra sceglie la pagina:

| Pagina | Scorciatoia | Per |
|---|---|---|
| Scrivi | Ctrl+1 | Il testo e il pentagramma. |
| Esercitati | Ctrl+2 | Suonare la tua parte. |
| Accordatore | Ctrl+3 | Accordare uno strumento. |
| Metronomo | Ctrl+4 | Un clic con pendolo oscillante. |
| Composition | Ctrl+5 | Aggiungere pentagrammi di strumenti. |
| Library | Ctrl+6 | I tuoi brani. |

Sotto la barra: **Dona** (Euterpes è gratuito; Dona apre Ko-fi) e **Opzioni** (Ctrl+,).

La barra in basso ha Riproduci, Ferma, il tempo, un pulsante per il metronomo, gli interruttori di microfono e audio e un contatore dei problemi del testo.

## Aprire una partitura

Premi **Ctrl+O** e scegli un file `.ly`. Puoi anche avviare Euterpes con un file: `Euterpes.exe piece.ly`. Per altri tipi di file vedi [Importare ed esportare](import-export.md).

Premi **Ctrl+S** per salvare. Euterpes salva esattamente il testo che vedi.

## Temi

*Visualizza ▸ Tema* (oppure Opzioni) offre Segui Windows (su Linux, Segui il sistema), Chiaro, Scuro, Seppia, Notte e Contrasto elevato. La scelta viene ricordata.

## Aggiornamenti

Circa quattro secondi dopo l'avvio, Euterpes fa una sola richiesta HTTPS a `https://dutrairs.github.io/Euterpes/version.json`. Invia la versione del programma nello user agent e nient'altro. Se esiste una versione più recente, un piccolo avviso offre **Download** (apre la pagina delle versioni); compare una volta per versione. Gli errori sono silenziosi.

Per disattivare il controllo, togli la spunta a *Aiuto ▸ Controlla gli aggiornamenti all'avvio* o all'opzione omonima nelle Opzioni.

## Disinstallare

Usa *Impostazioni ▸ App* o il programma di disinstallazione nella cartella di installazione. Chiede se eliminare **la tua libreria e tutti i dati di Euterpes** (impostazioni, registri, cache, copie di soundfont). Per impostazione predefinita si conserva tutto, così puoi reinstallare senza perdere nulla. Vedi [Privacy](privacy.md) per sapere cosa c'è dove.

## Avviare dal codice sorgente

Gli sviluppatori possono avviare Euterpes da un ambiente Python 3.12; vedi [Sviluppo](development.md).
