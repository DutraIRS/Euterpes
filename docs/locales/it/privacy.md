# Privacy

## Cosa lascia il computer

**Nulla, salvo un piccolo controllo degli aggiornamenti e i download richiesti.** Euterpes non ha account, telemetria o pubblicità.

| Quando | Contatto | Dati inviati |
|---|---|---|
| Circa quattro secondi dopo l'avvio, se abilitato | `https://dutrairs.github.io/Euterpes/version.json` | Una richiesta HTTPS con `User-Agent: Euterpes/<versione>`; nessuna partitura, impostazione o identificativo |
| Link web, **Dona**, documentazione, **Scarica** o **Ottieni Audiveris** | Il browser | Nulla da Euterpes |
| **Segnala su GitHub…** | Una nuova segnalazione vuota | Nulla finché non incolli e invii tu il rapporto |
| Soundfont scelto nell'installatore | GitHub o mirror MuseScore OSU OSL | Il solo download del file |
| **Scarica** accanto a un soundfont gratuito | Gli stessi indirizzi | Il solo file, conservato se SHA-256 è corretto |

Disattiva il controllo da *Aiuto ▸ Controlla aggiornamenti all'avvio*. LilyPond, Audiveris e i soundfont lavorano sul computer; nulla viene caricato.

## Microfono

Il microfono si apre solo quando accordatore, esercizio o registrazione stanno ascoltando. Il suono è analizzato senza essere inviato né scritto nei log. Viene salvato soltanto se scegli **Registra questo esercizio** con il microfono: la registrazione resta in `Documents\Euterpes\Recordings`. La trascrizione in notazione mantiene le note soltanto in memoria finché salvi.

I pulsanti globali del microfono e dell'audio impediscono rispettivamente l'ascolto e l'uscita sonora; le scelte vengono ricordate.

## Dove sono i dati

| Dato | Posizione |
|---|---|
| Partiture | Dove le salvi |
| Biblioteca | Cartella scelta, di norma *Documents\Euterpes\Library* |
| Preferenze e progresso dell'avventura | Registro `HKEY_CURRENT_USER\Software\Euterpes\Euterpes` |
| Cosa esercitare | `%LOCALAPPDATA%\Euterpes\practice-progress.json`; soli conteggi, massimo 200 brani |
| Log | `%LOCALAPPDATA%\Euterpes\Logs`; errori, non musica |
| Copie dei soundfont | `%LOCALAPPDATA%\Euterpes\Soundfonts` |
| Copia del testo | Nei file esportati; il destinatario la riceve, salvo disattivazione in *Opzioni ▸ Generali* |

La finestra d'errore mostra la traccia completa. **Copia rapporto** sostituisce nel testo la cartella utente con `~`.

## Sicurezza dei file di partitura

Un `.ly` può contenere codice Scheme. Il lettore interno non lo esegue. LilyPond lo esegue con i tuoi permessi, quindi Euterpes chiede conferma per `\include` o Scheme e usa un limite di tempo. Vedi [LilyPond](lilypond.md#sicurezza).

## Rimuovere tutto

Il disinstallatore chiede se eliminare anche biblioteca e dati. **No** rimuove solo il programma; **Sì** elimina anche biblioteca, impostazioni, log e dati locali. La disinstallazione silenziosa conserva tutto salvo `/DELETEDATA`. Manualmente, elimina la biblioteca, `%LOCALAPPDATA%\Euterpes` e la chiave di registro indicata.
