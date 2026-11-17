# Per iniziare

Euterpes è un'applicazione desktop in fase iniziale. Al momento si avvia da un ambiente Python; non è disponibile un programma di installazione pubblico stabile. Salvate spesso il lavoro e conservate una copia di backup dei file degli spartiti.

## Requisiti

- Windows 10 o successivo, 64 bit.
- Python 3.12 o successivo.
- Un dispositivo di uscita audio per la riproduzione.
- LilyPond 2.24 o successivo è facoltativo e serve solo per l'incisione/anteprima LilyPond. Trattate con cautela i file di spartito provenienti da fonti non attendibili: i file LilyPond possono contenere espressioni Scheme eseguibili.

## Avvio dal codice sorgente

Da una copia del repository, create un ambiente e installate i requisiti dichiarati:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt -r requirements-dev.txt
.venv\Scripts\python -m euterpes
```

Per eseguire invece la suite di test, usate `.venv\Scripts\python -m pytest`. I comandi di lint, formattazione e controllo dei tipi sono descritti in [Configurazione dello sviluppo](development.md).

## Aprire e modificare uno spartito

Aprite un file `.ly` con il comando Apri dell'applicazione oppure iniziate dallo spartito di benvenuto incluso. L'editor di testo è la fonte autorevole: la vista dello spartito viene analizzata a partire da quel testo. Modificate la sorgente; i costrutti LilyPond non supportati potrebbero non apparire correttamente nella vista live. Consultate [Testo dello spartito](score-text.md).

Usate la barra di trasporto per riprodurre, mettere in pausa e spostarvi nello spartito. Con i controlli del metronomo potete impostare o rilevare tramite tap un tempo. Il backend audio dipende dal dispositivo audio disponibile nel sistema; se non si sente nulla, controllate prima il dispositivo di uscita Windows selezionato e il volume dell'applicazione.

## Limiti attuali

Euterpes è pre-alpha. La compatibilità è limitata al sottoinsieme documentato del parser. La conversione OCR/OMR, la modifica dell'intero linguaggio LilyPond, il riconoscimento dell'intonazione tramite microfono e una modalità di esercizio guidata sono lavori previsti nella roadmap, non promesse di questa build. La vista live dello spartito non sostituisce l'incisione di qualità editoriale di LilyPond.
