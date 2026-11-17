# Domande frequenti

## Euterpes è pronto per modificare spartiti ogni giorno?

No. È un software pre-alpha. Conservate copie di backup delle sorgenti e aspettatevi limitazioni del parser o dell'interfaccia. Non esiste ancora una versione stabile.

## Supporta tutti i file LilyPond?

No. Euterpes analizza un sottoinsieme documentato e in evoluzione. La sintassi non supportata può essere conservata nel testo, ma risultare assente o venire resa diversamente nella vista live. Per l'incisione completa, LilyPond resta il riferimento autorevole.

## Devo installare LilyPond?

No, non per la vista interattiva integrata dello spartito. LilyPond è facoltativo e serve per l'integrazione con l'anteprima e l'output inciso. Evitate di compilare file `.ly` non attendibili: LilyPond supporta Scheme eseguibile.

## Perché non si sente la riproduzione?

Verificate che Windows abbia un dispositivo di uscita attivo e che Euterpes non sia disattivato nel mixer del volume. Hardware e driver audio variano; la riproduzione va verificata sul computer di destinazione.

## Posso importare una scansione o un file MIDI?

Il lavoro sull'importazione è in corso. Non fate affidamento su uno specifico flusso d'importazione se non è presente e documentato nella versione esatta in uso. La roadmap prevede il riconoscimento degli spartiti tramite motori OMR esterni e percorsi di conversione; ciò non equivale a una funzione OCR rilasciata e stabile.

## Posso esercitarmi con un microfono o una tastiera MIDI?

Sono direzioni pianificate, non promesse di funzionalità attualmente supportate per gli utenti. Consultate la [roadmap](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md).

## Dove posso segnalare un difetto?

Usate il [tracker delle issue GitHub](https://github.com/DutraIRS/Euterpes/issues). Indicate sistema operativo, versione di Python, passaggi per riprodurre il problema e, se è sicuro condividerlo, un file di spartito minimo.
