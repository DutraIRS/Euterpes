# Domande frequenti

### Euterpes è gratuito?

Sì. È gratuito e open source, rilasciato nel pubblico dominio con [la Unlicense](https://github.com/DutraIRS/Euterpes/blob/main/LICENSE). Puoi sostenerlo con **Donate** (Ko-fi) nel programma o sul [sito web](https://dutrairs.github.io/Euterpes/).

### È pronto per l'uso quotidiano?

È software pre-alfa. Funziona e i suoi test sono accurati, ma non esiste ancora una versione stabile. Tieni una copia delle partiture a cui tieni.

### Serve internet?

No. Tutto funziona offline. L'unica richiesta propria è un piccolo controllo degli aggiornamenti all'avvio, che puoi disattivare. Vedi [Privacy](privacy.md).

### Supporta ogni file LilyPond?

No. Euterpes legge la parte comune di LilyPond. Tutto il resto resta nel testo, non viene mai cancellato, ed è mostrato come problema. Vedi [Testo della partitura](score-text.md).

### Devo avere LilyPond installato?

No. Euterpes disegna, riproduce, esporta e modifica le partiture senza. LilyPond è facoltativo, per PDF, PNG e SVG di qualità tipografica e un'anteprima di stampa. Vedi [Incisione con LilyPond](lilypond.md).

### Perché la riproduzione è muta?

Controlla che Windows abbia un dispositivo di uscita attivo, che Euterpes non sia silenziato nel mixer del volume e che l'interruttore **audio** nella barra in basso non sia su muto (**Ctrl+Maiusc+M** lo alterna).

### La partitura non segue ciò che scrivo

Segue un attimo dopo che smetti di scrivere. Se una riga è sottolineata, nel testo c'è un problema; ferma il mouse sopra.

### Posso importare una scansione, un file MIDI o MusicXML?

Sì: *File ▸ Import…*. MusicXML, MIDI e LaTeX vengono letti direttamente. Le scansioni (PDF, PNG, JPG, TIFF) richiedono il programma gratuito [Audiveris](https://audiveris.github.io/audiveris/), che Euterpes non installa. Vedi [Importare ed esportare](import-export.md).

### Posso suonare un brano e ottenere la partitura?

Sì, con una tastiera MIDI, i tasti a schermo o un microfono: *File ▸ Record from keyboard or microphone…*. Vedi [Registrare in notazione](recording.md).

### Posso esercitarmi con un microfono o una tastiera MIDI?

Sì. Nella pagina Practise scegli sotto *You play on* una tastiera MIDI o il microfono (una voce alla volta). Se le note suonate a tempo risultano in ritardo, misura il ritardo di ingresso. Vedi [Esercitarsi](practice.md).

### Posso usare i miei suoni di strumenti?

Sì: *Options ▸ Sound* aggiunge un file SoundFont 2 (`.sf2`). Vedi [Riproduzione e metronomo](playback.md).

### Il mio microfono viene registrato?

No. Il microfono si apre solo mentre accordatore, esercizio o registrazione ascoltano. Il suono viene analizzato appena arriva e non è mai salvato né inviato. Vedi [Privacy](privacy.md).

### Euterpes cerca aggiornamenti?

Sì, una volta all'avvio: una richiesta per un piccolo file sul sito del progetto, senza nulla su di te o sulle tue partiture. Una versione più recente produce un avviso, una volta. Disattivalo con *Help ▸ Check for updates at startup*.

### Come lo disinstallo e che ne è dei miei file?

Usa *Impostazioni ▸ App*. Il programma di disinstallazione chiede se eliminare la tua libreria e tutti i dati di Euterpes; per impostazione predefinita si conservano. Le partiture salvate altrove sono sempre conservate. Vedi [Per iniziare](getting-started.md).

### Che lingue parla?

L'interfaccia del programma è per ora in inglese. Questa documentazione esiste anche in arabo, tedesco, spagnolo, francese, italiano, giapponese, coreano, portoghese del Brasile, russo e cinese semplificato (alcune pagine ricadono sull'inglese).

### Dove segnalo un difetto?

Nel [tracker di GitHub](https://github.com/DutraIRS/Euterpes/issues). Se compare una finestra di errore, **Report on GitHub…** copia un rapporto da incollare nella segnalazione. Includi i passaggi per riprodurlo e, se puoi, una piccola partitura.
