# Euterpes su Android

Euterpes funziona su tablet e telefoni Android tramite **Chaquopy**, che integra Python in una normale app Android: schermate Kotlin e Jetpack Compose native, disposte come quelle desktop, usano lo stesso nucleo Python attraverso la facciata senza Qt [`euterpes.mobile`](../euterpes/mobile.py). Motivazione: [ADR 7](adr/007-android-with-chaquopy.md).

## Stato (alfa; prima i tablet)

Verificato il 23 novembre 2026 su emulatore tablet da 1280 × 800 dp, in orizzontale, con tema chiaro e scuro:

- **Finestra** equivalente al desktop: barra delle pagine, pagina corrente e barra inferiore con riproduzione, arresto, tempo 25–200%, metronomo, posizione e audio.
- **Scrivi**: barra con schede Scrivi, Segni, Partitura e Vista; comandi Nuovo, Apri, Salva, Importa, Registra ed Esporta; testo LilyPond colorato; partitura incisa da Euterpes su fogli A4 con margini di 2 cm. Pinch per zoom, trascinamento, adattamento, pagine e cursore durante la riproduzione. La carta resta chiara come sul desktop.
- **Modifica**: tocca una nota e scegli dalla barra valori, pause, alterazioni, cambio d'altezza, nuova nota o appunti; dalla scheda Segni scegli articolazioni, abbellimenti, dinamiche, forcelle e parole; dalla scheda Partitura scegli tempo, ritornelli, pedali, chiavi e metri. Una pressione lunga nomina il simbolo. I comandi sono quelli desktop di `euterpes/core/lilypond/commands.py`; Annulla e Ripeti restano visibili. Anche il testo è modificabile e la partitura si aggiorna dopo una pausa nella digitazione.
- **Leggi/Modifica**: **Modifica** alterna la selezione al solo scorrimento. In Lettura un dito sposta la musica con inerzia, due dita ingrandiscono e il doppio tocco alterna il dettaglio con la larghezza del foglio. Sul telefono le schede della barra compaiono solo in Modifica.
- **Nuovo e Salva**: Nuovo usa la breve melodia desktop. Un brano incluso si apre come copia e il primo Salva richiede un titolo, salvandolo nelle *Mie partiture* insieme alle immagini; i salvataggi successivi aggiornano la copia. L'asterisco indica modifiche e il cambio o l'apertura chiedono di salvarle.
- **Esporta**: il selettore Android chiede la destinazione. Sono disponibili PDF A4 con margini e numeri, PNG o SVG verticale (con glifi e immagini incorporati), MIDI, WAV con il sintetizzatore portato in `Rendering.kt`, MusicXML e copia del testo. MP3 è elencato con la spiegazione: Android non dispone di codificatore MP3.
- **Biblioteca**: i brani inclusi vengono copiati nello spazio dell'app al primo avvio e organizzati come sul desktop; tocca un brano per i dettagli e di nuovo per aprirlo.
- **Metronomo**: pendolo condiviso con la barra. Trascinalo per il tempo (silenzioso mentre lo trascini), toccalo per fermarlo; 30–250 pulsazioni, battiti per misura, accento e tap tempo.
- **Accordatore**: ascolto YIN (`euterpes/dsp/pitch.py`, portato in `Listening.kt`), nota e cent dall'ago; tono di riferimento continuo o colpito per corde o qualsiasi nota, La4 da 400 a 480 Hz. Il microfono viene richiesto al primo uso e l'audio non è conservato.
- **Audio e microfono globali** nella barra, come sul desktop: disattivati non ascoltano o non producono suono.
- **Opzioni**: sei temi, ritardo dell'immagine rispetto all'audio (0–500 ms), donazione e informazioni.
- **Vista del battito**: pendolo, barra, palla oscillante e cerchio; un tocco avvia o ferma il metronomo.
- **Icona adattiva** derivata da `tools/lyre.svg`: la forma è adattata al launcher e i temi ne colorano la lira.
- **Telefoni**: app unica, interfaccia stretta sotto 600 dp di larghezza o 480 dp di altezza. Scrivi, Esercitati, Composizione, Biblioteca e Opzioni sono in fondo; Accordatore e Metronomo si aprono dalla barra. Una barra superiore contiene titolo, Modifica, Annulla, Ripeti, testo e file. Le schede di Scrivi aprono pannelli sopra la barra, lasciando visibili le note. Il testo sostituisce il rigo e la musica viene reimpaginata su carta larga 100 mm. Riproduzione, posizione, Accordatore, Metronomo, tempo, microfono e audio restano visibili. I dettagli della Biblioteca stanno sotto l'albero.

Non ancora disponibili su Android: testo e titoli dalla barra, trascinamento e selezione multipla di note, Esercitati, Composizione, soundfont desktop (si usa General MIDI Android), MP3, grafico e riepilogo dell'accordatore, importazione, modalità di scorrimento/seguito, traduzioni e disposizione orizzontale del telefono. Vedi [telefoni](../android/PHONES.md).

## Compilazione

Il progetto Gradle è in `android/`.

- Aprilo in Android Studio oppure esegui `gradlew assembleDebug` con JDK 17 o successivo e SDK Android API 35. Su Windows imposta per esempio `JAVA_HOME` alla cartella Eclipse Adoptium e poi esegui il comando.
- La compilazione copia il pacchetto `euterpes` senza `ui/`, adattatori desktop e riga di comando; Bravura e icona diventano risorse Android.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` installa l'app. Per simulare un tablet su telefono: `adb shell wm size 2560x1600` e `adb shell wm density 320`; ripristina con `wm size reset` e `wm density reset`.

## Posizione del codice

| Parte | Posizione |
|---|---|
| Facciata Kotlin: biblioteca, incisione, MIDI, metronomo, accordatore | `euterpes/mobile.py` |
| Impaginazione condivisa | `euterpes/core/engraving/pages.py` |
| Percorsi Android | `euterpes/paths.py` |
| Finestra, barra e scelte layout | `Shell.kt` |
| Interfaccia telefono | `Phone.kt` |
| Pagine | `WritePage.kt`, `LibraryPage.kt`, `MetronomePage.kt`, `TunerPage.kt` |
| Disegno partitura e cursore | `ScoreView.kt`, `Engraving.kt` |
| Stato e chiamate Python | `AppState.kt`, `Python.kt` |
| Audio | `Player.kt`, `Sound.kt` |
| Microfono e rilevamento | `Listening.kt` |
| Esportazione | `Exports.kt`, `Rendering.kt` |
| SVG condiviso | `euterpes/core/engraving/svg.py` |
| Colori e widget | `Theme.kt`, `Widgets.kt` |
| Test facciata | `tests/test_mobile.py` |
