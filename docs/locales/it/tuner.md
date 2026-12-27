# L'accordatore

Apri **Accordatore** (**Ctrl+3**).

![La pagina Accordatore](../../../website/assets/screenshots/tuner-light.png)

## Accordare con l'ago

L'accordatore è un unico quadrante. Il suo anello esterno è una ruota di note: la nota nella finestrella in alto è quella su cui accordare, e le note a un semitono da ciascun lato stanno a 45°, così la successiva è in vista. Girala trascinando l'anello, cliccando una nota accanto alla finestrella, con i tasti freccia (sinistra e destra un semitono, su e giù un'ottava), o con i pulsanti rotondi ai lati: *‹‹* giù di un'ottava, *‹* giù di un semitono, *›* su di un semitono, *››* su di un'ottava. Ogni nota mostra il suo nome e la sua ottava con l'altra grafia: *C4 / B♯3*, *C♯4 / D♭4*. I nomi seguono *Opzioni ▸ Generale ▸ Nomi delle note*: con il solfeggio sono in solfeggio, e con le lettere tedesche B naturale diventa H (e B è B♭). Dentro la ruota, l'ago mostra i cent, e il pulsante rotondo **Ascolta** sta al centro.

Premi **Ascolta** e suona una nota alla volta. L'accordatore mostra:

- il **nome della nota** al centro,
- un **ago** su un arco da meno 50 a più 50 cent: pende a sinistra quando sei calante e a destra quando sei crescente,
- i **cent** di scarto, come numero.

Entro 5 cent dalla nota, l'ago è nella zona verde e sei intonato. Premi **Ferma l'ascolto** quando hai finito.

L'accordatore ascolta il microfono. Lo apre solo mentre Ascolta è attivo; ciò che sente viene analizzato subito e non viene mai conservato. Se il microfono è disattivato, la barra in basso lo dice; clicca lì sul microfono per consentire l'ascolto.

## Accordare a orecchio: il tono

**Nota tenuta** suona la nota della ruota, tenuta, all'A4 che hai impostato; premi **Ferma la nota** per terminarla. **Pizzica** la suona una volta e la lascia spegnere. I due pulsanti hanno la stessa larghezza.

**Accordatura per.** L'elenco sceglie cosa accordi: *Qualsiasi nota* accorda qualunque cosa suoni, con la ruota. *Chitarra*, *Basso*, *Ukulele*, *Violino*, *Viola* e *Violoncello* elencano le loro corde a vuoto nell'accordatura standard; scegli una corda e la sua nota viene scelta per te, e la ruota gira fino a lei.

**Pizzica** suona la nota una volta e la lascia spegnere, come fa una corda pizzicata o percossa: nel suono scelto in *Strumento (soundfont)* quando ce n'è uno, altrimenti nel suono proprio dello strumento quando il tuo soundfont lo ha, altrimenti come tono puro.

**Strumento.** L'elenco sotto **Strumento (soundfont)** dà il suono al tono tenuto: il tono puro, o uno strumento del tuo soundfont che tiene il suono (organi, archi, fiati, pad). Un pianoforte, una chitarra o una campana si spengono, quindi sono proposti solo con **Pizzica**. Scegliere il violino, la viola o il violoncello sceglie anche il suo suono per il tono. Un tono tenuto continua nel nuovo suono. Senza soundfont la casella propone solo il tono puro; aggiungine uno in *Opzioni ▸ Suono* ([I tuoi soundfont](soundfonts.md)), o scegline uno nel programma di installazione.

## Nota obiettivo

Spunta **Imposta come nota obiettivo** e la ruota si blocca sulla nota che mostra: il trascinamento e i tasti freccia non la girano più, mentre i pulsanti rotondi spostano la nota obiettivo stessa, e l'ago misura quanto sei lontano da quella nota o corda, invece che dalla nota più vicina. La fascia verde è di 5 cent da ciascun lato dell'obiettivo. Togli la spunta e la ruota gira sulla nota che suoni, e l'ago mostra i cent da quella nota. È il modo per accordare una corda molto lontana: vedi quanto girare il pirolo, invece del nome di un'altra nota.

## La frequenza di riferimento

**A4 =** imposta la frequenza del la sopra il do centrale, da 400 a 480 Hz. Chiama la nota come fa *Nomi delle note* (*La4 =* con il solfeggio). Il valore predefinito è 440 Hz. Usa 415 Hz per molti ensemble barocchi. Il tono e l'ago la seguono entrambi.

## Mentre accordi

**Evoluzione dell'accordatura** traccia i cent di scarto lungo tutta la sessione, dal suo inizio a sinistra fino a ora a destra, con il tempo sotto, così una lenta deriva (un flauto che cresce mentre si scalda, per esempio) appare come una pendenza per quanto a lungo tu suoni. Sotto il grafico, la sessione a parole: quanto è durata, la quota intonata, e se sta calando o crescendo, e di quanti cent al minuto. Il riepilogo conta ogni lettura della sessione, non solo i suoi ultimi minuti. Le letture con più di 50 cent di scarto, come quando una corda è ancora lontana dalla sua nota in modalità fissa, non contano come accordatura.

Quando smetti di ascoltare, il riepilogo resta come *Ultima sessione* finché non ascolti di nuovo. Nulla della tua accordatura viene conservato: nessuna cronologia, nemmeno i numeri.
