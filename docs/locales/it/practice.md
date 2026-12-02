# Esercitarsi

Apri **Esercitati** (**Ctrl+2**). Euterpes accompagna la parte non tua e valuta ciò che suoni.

![La pagina Esercitati](../website/assets/screenshots/practice-light.png)

## Disposizione

La scheda **Esercitati** contiene **La tua parte**, **La musica**, **Suoni con** e **Sulla partitura**. Il pannello sinistro contiene **Ciclo**, **Inizia**, **Risultati** e **Cosa esercitare dopo**; può essere raccolto e ridimensionato.

## Avviare un esercizio

1. **La tua parte.** Scegli il rigo che suoni: *Mano destra*, *Mano sinistra*, un rigo dal nome dello strumento (*Flauto*, *Corno in fa*) oppure, se non ne ha, dal numero e dalla chiave. Una sola voce alla volta.
2. Scegli il comportamento:
   - **Aspettami** si ferma a ogni nota finché la suoni. I tasti premuti prima che la musica raggiunga una nota, giusti o sbagliati, non contano per quella nota: la musica aspetta a ogni nota, per quanti tasti tu prema in anticipo.
   - **Mantieni il tempo** prosegue; ogni nota è corretta, anticipata, ritardata, errata o mancata.
3. Scegli tastiera a schermo/computer, tastiera MIDI o microfono.
4. Premi **Inizia**, oppure Riproduci (**Ctrl+Spazio**). **Ferma** termina; **Riavvia** (**Ctrl+R**) ricomincia eliminando i voti correnti.

Durante l'esercizio il cursore raggiunge la prima nota e le note vengono valutate; al termine il riepilogo indica quante note attese sono state trovate e puntuali.

Le opzioni **Ascolta anche la mia parte**, **Suona le note che eseguo** e **Qualsiasi ottava vale** modificano guida e riconoscimento.

### Tasti a schermo e microfono

I tasti **A W S E D F T G Y H U J** suonano un'ottava; **K O L P ; '** la continuano; **Z** e **X** cambiano ottava. Il microfono segue una voce, si apre solo durante l'ascolto e non conserva il segnale. Vedi [Scorciatoie](keyboard-shortcuts.md#tastiera-sullo-schermo) e [Privacy](privacy.md).

## Ritardo d'ingresso

Premi il metronomo accanto alla scelta d'ingresso e suona a tempo. La distanza mediana tra clic e tocco diventa il ritardo per l'esercizio. Puoi anche impostarlo in *Opzioni ▸ Ritardo d'ingresso* (0–400 ms).

## Ciclo

Seleziona le note e premi **Ciclo** per ripetere le rispettive misure. In alternativa tieni **Alt** e seleziona le misure sul rigo, oppure imposta **Dalla misura** e **alla**. Le misure sono ombreggiate e il ciclo vale anche durante la normale riproduzione.

**Inizia più lento, poi accelera** imposta percentuale iniziale, incremento e passaggi fino al 100%. In **Aspettami** la musica attende a ogni giro; in **Mantieni il tempo** ogni passaggio è valutato separatamente.

## Indicazioni sulla partitura

- **Mostra ciò che ho suonato come ombra** disegna nota e durata in blu.
- **Fai pulsare la nota corrente** evidenzia la nota o l'accordo atteso.
- **Mostra la durata come barra** disegna barre lunghe quanto i suoni.

## Come un gioco ritmico

Scegli **Segui** nella scheda Vista: la musica scorre su una linea davanti a un cursore fermo. Il cursore **Punto rimbalzante** cade su ogni nota prevista. *Opzioni ▸ Esercitati* configura cursore ed effetti: pulsazione, aure, scintille, stelle, cuori e fuochi d'artificio. Verde e ambra indicano esito e tempo; una nota errata o mancata non produce lo scoppio.

## Registrare e rivedere

Seleziona **Registra questo esercizio**. Al termine, se hai suonato qualcosa, la presa viene salvata; il riavvio elimina quella incompleta e il limite è 30 minuti.

**Registrazioni…** permette di rinominare, eliminare e riprodurre le prese. La riproduzione ricrea cursore, giudizi, ombre, effetti, altre voci e metronomo; un cursore temporale raggiunge qualunque punto. L'elenco indica note anticipate, ritardate, errate o mancate. **Esporta audio…** salva WAV/MP3; **Esporta video…** crea MP4 se ffmpeg è nel `PATH`.

I file si trovano in `Documents\Euterpes\Recordings\<brano>` e contengono `take.json` e, con microfono, `microphone.wav`.

## Cosa esercitare dopo

Ogni esercizio concluso aggiorna una cronologia minima e produce fino a tre suggerimenti: una mano e misure in cui continui a sbagliare (con il pulsante **Ripeti queste misure**), una parte sbagliata molto più spesso delle altre (esercitala prima da sola), la tendenza a suonare in anticipo o in ritardo (esercitati con il metronomo), oppure un tipo di nota che sbagli più del resto: salti di sesta o maggiori, alterazioni, ritmi puntati o sincopati, passaggi rapidi, note sui tagli addizionali, accordi o armature difficili.

Le note anticipate o ritardate non vengono conteggiate come errori, ma solo quelle sbagliate o mancate; sono invece conteggiate separatamente per capire se tendi a correre o a trascinare (almeno 5 note anticipate o ritardate, un quarto di quelle suonate). Un singolo errore non è uno schema: un tipo di nota richiede almeno 8 tentativi e 3 errori e una misura deve essere sbagliata in due esecuzioni. Sono conservati solo conteggi, mai note o titoli; i vecchi dati svaniscono e si ricordano al massimo 200 brani. **Dimentica la mia cronologia** elimina `practice-progress.json`.
