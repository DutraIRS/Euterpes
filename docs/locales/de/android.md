# Euterpes unter Android

Euterpes läuft auf Android-Tablets und -Handys über **Chaquopy**, das Python in eine normale Android-App einbettet: Native Kotlin- und Jetpack-Compose-Oberflächen, ähnlich der Desktop-Version, steuern über die Qt-freie Fassade [`euterpes.mobile`](../../../euterpes/mobile.py) denselben Python-Kern. Begründung: [ADR 7](../../adr/007-android-with-chaquopy.md).

## Status (Alpha, zunächst Tablets, Handys begonnen)

Geprüft mit einem tabletgroßen Emulator (1280 × 800 dp, Querformat), hell und dunkel, am 23. November 2026:

- **Fenster** wie am Desktop: Seitenleiste (Spenden und Optionen unten), Seite und untere Leiste (Abspielen, Stoppen, Tempo 25 bis 200 %, Metronom, Takt/Zeit, Klang).
- **Schreiben**: das Menüband (Reiter Schreiben, Zeichen, Partitur, Instrumente und Ansicht; Neu, Öffnen, Speichern, Importieren, Aufnehmen und Exportieren rechts), der LilyPond-Text, farbig wie am Desktop, mit seiner Schiebelasche, und die Partitur, gesetzt vom eigenen Notensetzer von Euterpes auf A4-Blättern mit 2 cm Rand: Zoomen mit zwei Fingern, Ziehen zum Scrollen, Einpassen, Umblättern und ein Cursor, der der Wiedergabe folgt. Die Partitur ist unabhängig vom Design des Programms hell, wie am Desktop.
- **Bearbeiten: erst scharfschalten, dann anwenden, wie am Desktop** ([ADR 9](../../adr/009-read-and-edit.md)): Ein Symbol im Menüband wird scharfgeschaltet und bleibt gedrückt; eine Zeile darunter nennt das aktive Werkzeug; jeder Tipp auf eine Note wendet es an. Dasselbe Symbol erneut oder *Stopp* legt es ab. Ein Notenwert schreibt, wo auf das Notensystem getippt wird, und ändert die Länge einer angetippten Note. Legatobögen, Gabeln und Oktavzeichen benötigen zwei Tipps – erste und letzte Note – wie Wiederholungen für erste und letzte Note ihrer Takte. Der Reiter Schreiben enthält Verschieben, die Taktwerkzeuge, Notenwerte, Pausen, Vorzeichen und die Zwischenablage (darin Löschen, am Desktop eine Taste). Am Desktop liegen Notenwerte, Pausen und Vorzeichen im eigenen Reiter Noten. Der Reiter Zeichen enthält Artikulationen, Verzierungen, Dynamik, Wörter, Wiederholungen und Pedal; der Reiter Partitur Schlüssel, Tonarten (*Andere Tonart…* listet alle dreißig) und Taktarten. Langer Druck benennt ein Symbol. Auf Handys wird jeweils ein Abschnitt eines Reiters angezeigt, in einer Zeile darunter benannt.
- **Wörter**: *Liedtext* oder *Akkord* scharfschalten; ein Tipp auf eine Note öffnet wie am Desktop darunter ein Feld und legt das Werkzeug ab. Beim Liedtext führt die Leertaste zur nächsten Note und ein Bindestrich verbindet die Silbe mit der nächsten; Fertig oder ✓ der Tastatur schreibt und schließt, ‹ und › gehen zurück und weiter (Umschalt+Tab und Tab an einer angeschlossenen Tastatur), ✕ schließt ohne zu schreiben. Auf einem Handy werden bei offenem Feld die Leisten ausgeblendet.
- **Noten auswählen**: Ohne scharfgeschaltetes Werkzeug wählt ein Tipp eine Note. Drücken und loslassen fügt sie zur Auswahl hinzu; drücken, halten und ziehen zieht einen Rahmen (mit scharfgeschaltetem Werkzeug erhält jede eingeschlossene Note das Werkzeug). Nur Ausschneiden, Kopieren, Einfügen, Löschen und Duplizieren wirken auf die Auswahl, wie die Auswahlbefehle am Desktop: Sie werden nie scharfgeschaltet.
- **Verschieben**: Die Hand des Reiters Schreiben wird scharfgeschaltet; ein Finger auf einer Note zieht sie – nach oben oder unten für die Tonhöhe (währenddessen benannt), seitwärts für den Schlag in ihrer eigenen Stimme oder auf das andere System eines Klaviers. Eine Note der Auswahl zieht die gesamte Auswahl mit. Ziehen anderswo bewegt weiterhin die Seite.
- **Takte**: *Dieses Notensystem* oder *Alle Notensysteme* scharfschalten, worauf die Taktstriche ⊕ zeigen: Ein Tipp fügt dort einen Takt ein; ein Tipp auf einen Takt wählt ihn (er wird getönt; Drücken und Halten reicht bis zu einem anderen); seitliches Ziehen eines Takts auf einen anderen verschiebt ihn. Das Menü *Taktaktionen* fügt Takte ein, dupliziert, löscht, leert oder verschiebt die ausgewählten Takte.
- Die Werkzeuge sind die des Desktops (`euterpes/core/editing/`). Rückgängig und Wiederherstellen bleiben oben, unabhängig vom Reiter. Auch das Textfeld ist editierbar; nach einer Tippause folgt die Partitur.
- **Instrumente**, der Reiter, der die Seite Komposition ersetzt hat, wie am Desktop: Ein Notensystem für ein Instrument hinzufügen oder einem vorhandenen System ein anderes zuweisen (Name, Klang, Schlüssel und Transposition). Stimme extrahieren und Transponieren werden angezeigt, sind aber noch nicht bedienbar.
- **Drei Partituransichten** wie am Desktop im Reiter Ansicht: *Seiten* (Blätter des gewählten Papiers), *Scrollen* (ein langer Streifen, dessen Zeilen so breit wie die Ansicht beim gewählten Zoom sind und beim Zoomen neu gesetzt werden) und *Folgen* (eine endlose Zeile ohne Titel, die am fest gehaltenen Cursor bei einem Fünftel vorbeiläuft, während Schlüssel, Tonart und Takt links über den vorbeiziehenden Takten bleiben). *Konstante Geschwindigkeit* in der unteren Leiste verteilt die Noten zeitlich, sodass sich der Cursor in allen drei Ansichten gleich schnell bewegt. Die Wahl wird gespeichert.
- **Bearbeiten oder Lesen**: *Bearbeiten* neben Rückgängig wechselt zwischen Bearbeiten und Lesen. Außerhalb des Bearbeitungsmodus verschiebt ein Finger die Musik beliebig und schleudert sie weiter, zwei Finger zoomen, Doppeltipp zoomt hinein oder auf Seitenbreite; nichts ist ausgewählt oder scharfgeschaltet. Auf Handys zeigt das Menüband seine Reiter nur beim Bearbeiten.
- **Neu und Speichern** wie am Desktop: Neu beginnt mit der kurzen Melodie des Desktops; ein mitgeliefertes Stück öffnet als Kopie, sodass das erste Speichern nach einem Titel fragt und es als eigenes Stück unter *Meine Partituren* in der Bibliothek ablegt (samt seinen Bildern); spätere Speichervorgänge schreiben dorthin zurück. Ein Stern vor dem Titel markiert ungespeicherte Änderungen, und Neu oder das Öffnen eines Stücks fragt zuerst, ob sie gespeichert werden sollen.
- **Export**, die Liste des Desktops, jeweils mit Androids Dateiauswahl für den Speicherort: PDF auf dem gewählten Papier mit Seitenzahlen, Kopf- und Fußzeile, ein hohes PNG- oder SVG-Bild (das SVG enthält die Musikzeichen als Konturen und die Bilder darin, sodass es keine Schrift braucht), MIDI, WAV (der additive Synthesizer des Desktops, nach Kotlin übertragen in `Rendering.kt`), MP3 (derselbe Klang mit 192 kbit/s über LAME: `lameenc`, das Chaquopys Paketindex für Android gebaut hat), MusicXML und eine Kopie des LilyPond-Texts.
- **Bibliothek** wie am Desktop: Suchfeld (Titel, Komponist, Nummer oder Ordner), Ordnerbaum, Details des gewählten Stücks mit *Dieses Stück öffnen* und Seiten (bis zu zwölf, aus dem PDF oder ohne PDF vom Kern gesetzt). Langes Drücken legt Kategorien und Stücke an, benennt sie um, verschiebt sie (*Verschieben nach…* statt Ziehen) oder entfernt sie; beim Entfernen eines Stücks werden seine Dateien gelöscht, da Android keinen Papierkorb besitzt. *Stück hinzufügen…* liest LilyPond-, MusicXML-, MIDI- oder LaTeX-Dateien und fragt Details ab. Die Bibliothek liegt im App-Speicher; ihr Ordner lässt sich nicht wählen. Auf einem Handy stehen Details unter dem Baum und Seiten über den ganzen Bildschirm (*Vorschau*).
- **Üben** wie am Desktop: deine Stimme ankreuzen; *Warte auf mich* oder *Tempo halten*; deine Stimme ebenfalls hören, die gespielten Noten erklingen lassen, jede Oktave; Takte in Schleife, langsamer beginnen und schneller werden; Start, Stopp und Neu starten (Wiedergeben in der Leiste tut dasselbe); bewertete Noten in der Partitur farbig, die erwarteten in der Akzentfarbe; das Ergebnis, die letzte Note und *Was als Nächstes zu üben ist*, auf dem Gerät gespeichert. Gespielt wird auf der Bildschirmklaviatur, mit allen 88 Tasten von A0 bis C8 (fünf Oktaven sichtbar auf einem Tablet, zwei auf einem Handy, mit Pfeilen zum Weiterschieben), mit dem Tempo der unteren Leiste und dem Vorzähler des Metronoms. Der Übungsdienst des Desktops bewertet (`euterpes/services/app_practice.py`) mit einem stummen Player; die App gibt die zu hörenden Stimmen aus einer synchron gehaltenen MIDI-Datei wieder. Eingabe kommt von Bildschirmtasten, einem MIDI-Keyboard (USB oder Bluetooth über Androids MIDI-Dienst) oder dem Mikrofon, einstimmig; *Kalibrieren* misst die Eingabeverzögerung beim Mittippen zu Klicks. *In der Partitur* zeigt gespielte Noten als Schatten, lässt die aktuelle Note pulsieren und zeichnet Notenlängen als Balken; die Optionen enthalten die Effekte einer getroffenen Note (Schütteln, Lichtring, Leuchten, Funken, Sterne, Herzen, Feuerwerk), ihre Palette und das Aussehen des Cursors (senkrechter Strich, Punkt, hüpfender Punkt, Emoji), wie am Desktop. *Diesen Durchlauf aufnehmen* speichert den Durchlauf auf dem Gerät, mit Mikrofonklang, wenn über das Mikrofon gespielt wurde; *Aufnahmen…* spielt ihn auf der Partitur ab, listet Fehler, benennt um, löscht und exportiert den Klang als WAV oder MP3. Kein Videoexport.
- **Werkzeuge**: Stimmgerät und Metronom auf einer Seite der Leiste. Vom Stimmgerät nach links wischen führt zum Metronom, nach rechts zurück, oder die Namen im Titel antippen; der angezeigte ist markiert. Der Stab des Pendels und das Rad des Stimmgeräts reagieren auf Ziehbewegungen, die auf ihnen beginnen.
- **Metronom** wie am Desktop: Den Stab des Pendels ziehen, um das Tempo zu setzen (stumm, solange gehalten; beginnt an der losgelassenen Stelle), antippen zum Stoppen; 30 bis 250 pro Minute, Schläge pro Takt, Akzent, Tempo tippen und ein Vorzähler von bis zu vier Takten vor der Partitur. Es ist das einzige Metronom der unteren Leiste: Beim Abspielen der Partitur klickt es zu deren Schlägen (Holzblockklänge in der wiedergegebenen MIDI-Datei), sonst eigenständig.
- **Stimmgerät** wie am Desktop: Notenrad per Ziehen, Tipp neben dem Visier oder Schritttasten drehen; Cent-Nadel innen und *Zuhören* in der Nabe; *Als Zielnote festlegen*; A4 von 400 bis 480 Hz; Referenzton haltend oder angeschlagen, für jede Saite eines Instruments oder jede Note; Verlaufsdiagramm und Sitzungsübersicht. Die YIN-Tonhöhenerkennung (`euterpes/dsp/pitch.py`, Kotlin in `Listening.kt`) hört von 40 bis 4300 Hz; der Kern speichert die Sitzung. Beim Verlassen des Stimmgeräts enden Hören und Ton. Android fragt beim ersten Mal nach Mikrofonzugriff; Gehörtes wird nicht gespeichert.
- **Globales Mikrofon-Stummschalten** in der unteren Leiste wie am Desktop: Ist es stumm, hört nichts zu.
- **Optionen** in den Seiten des Desktops. *Allgemein*: Notennamen (Buchstaben oder Solfège), mit dem letzten Stück starten, Partiturkopie in exportierten Dateien (nicht im PDF) und die Warnung, was ein Format nicht speichern kann, Spenden. *Erscheinungsbild*: die Designs, eigene Akzent-, Text- und Auswahlfarben, das Design der Partitur sowie Größe und Zeilenumbrüche des Texteditors. *Partituransicht*: Papier, Ausrichtung, Ränder, Druckgröße der Partitur und Abstände (die Blätter eines Tablets und das PDF; ein Handy setzt die Musik auf seine Breite) sowie Noten, zum leichteren Lesen eingefärbt. *Üben*: Modus, Eingabe und Schalter des Durchlaufs, langsame Schleife, Eingabeverzögerung, Effekte und Cursor. *Klang*: Stummschalten, Mikrofon-Stummschaltung, Vorzähler, Tonhöhe von A4 und Bild hinter dem Klang (0 bis 500 ms, nach Gehör bei tickendem Metronom eingestellt). Sprache, Bibliotheksordner, Updateprüfung, Mikrofonwahl und Soundfonts des Desktops fehlen hier.
- **Druckgröße der Partitur** ist ein Prozentsatz der automatischen physischen Notensystemgröße, unabhängig vom Bildschirmzoom. Ein größerer Wert kann mehr PDF-Seiten brauchen; ein System, das zu hoch für ein Blatt ist, wird passend verkleinert. Auf Handys ist das Blatt am Bildschirm schmaler als das für das PDF gewählte Papier.
- **Instrumentnamen nach der ersten Seite abkürzen**, anfangs aus: nutzt auf späteren Seiten der Ansicht und des PDFs den in Anführungszeichen gesetzten `shortInstrumentName` aus dem `\with`-Block eines Systems oder ein `\set Staff.shortInstrumentName` am Anfang; die Systeme der ersten Seite und Systeme ohne Kurznamen behalten den vollen Namen.
- **Seitengestaltung**, in *Optionen ▸ Partituransicht* und im Reiter Partitur der Seite Schreiben, gilt für die Seitenansicht und den PDF-Export: Position der Seitenzahl oder keine, ob die erste Seite eine Nummer trägt, und die erste Nummer. Vorlagen für Kopf- und Fußzeile kennen `{title}`, `{composer}`, `{page}` und `{pages}`; die Kopfzeile beginnt auf der zweiten Seite.
- **Orpheus’ Reise**, das Abenteuer des Desktops, wird beim ersten Start einmal angeboten und steht unter *Optionen ▸ Allgemein* (fortsetzen, neu starten). Geschichte, Reihenfolge der elf Kapitel und Lösung jeder Aufgabe liefert der gemeinsame Kern (`euterpes/core/quest.py`); die App formuliert jede Aufgabe für Touch, hebt die zu benutzende Steuerung hervor und beobachtet die Erledigung. Auf einem Handy klappt sich die Karte zur Aufgabe zusammen, sobald du daran vorbeikommst.
- **Schlaganzeigen** wie am Desktop: neben dem Pendel ein Takt aus Schlägen, eine schwingende Kugel und ein Kreis (Metronom, *Ansicht*); Antippen startet und stoppt das Metronom.
- **Das Symbol** ist adaptiv, aus der Zeichnung des Desktops (`tools/lyre.svg`) mit `tools/make_icon.py` erzeugt: Der Launcher maskiert es in seine eigene Form, und thematische Symbole färben die Leier ein.
- **Handys** (zuerst im Hochformat; eine einzige App, die auf einem Bildschirm schmaler als 600 dp oder niedriger als 480 dp das Handylayout annimmt und sofort wechselt, wenn ein Tablet gedreht oder ein Handy aufgeklappt wird): Schreiben, Üben, Werkzeuge, Bibliothek und Optionen (≡) liegen unten, mit Kurzwegen zu Stimmgerät und Metronom in der Steuerleiste. Eine schmale obere Leiste enthält den Seitennamen (auf Schreiben den Partiturtitel, mit Bearbeiten, Rückgängig, Wiederherstellen, dem Text und den Dateibefehlen; bei Werkzeuge die beiden Namen zum Umschalten). Die Reiter des Menübands liegen am Fuß von Schreiben und öffnen jeweils eine Zeile ihrer Abschnitte (bei Zeichen etwa Artikulationen, Verzierungen, Dynamik usw.); darüber liegen die Symbole des gewählten Abschnitts, sodass die Partitur zum Antippen von Noten sichtbar bleibt. Der Text erscheint an der Stelle der Partitur. Die Partitur wird auf 100 mm breitem Papier gesetzt, damit das Notensystem gut lesbar bleibt und die Musik sich dem Bildschirm anpasst. Wiedergabe, Stopp, die Position in der Musik, Stimmgerät, Metronom, Tempo (sein Menü enthält den Schalter des Metronoms), Mikrofon und Klang bleiben sichtbar; Bibliotheksdetails stehen unter dem Baum, die Metronombedienung bricht um und Stimmgerät-Karten rollen.

Noch nicht auf Android: Titel in der Partitur bearbeiten, Stimmen extrahieren, Notensysteme benennen, ordnen und entfernen, Tonumfangsprüfungen und Transponieren; beim Üben Schleifentakte in der Partitur auswählen und eine Aufnahme als Video exportieren; Desktop-Soundfonts (für Wiedergabe wird Androids General-MIDI-Synth verwendet und der Stimmgerätton ist einfach), Import auf der Seite Schreiben sowie von Scans und Aufnahmen, Übersetzungen und ein Handylayout im Querformat.

## Bauen

Das Gradle-Projekt liegt in `android/`.

- Installiere das Android SDK (API 36 und build-tools 36.0.0), NDK 30.0.16248370, JDK 17 oder
  neuer, Python 3.13, Bash und GNU make. Baue zuerst vom Stammverzeichnis des Repositorys aus die lokalen LAME-Wheels
  (ersetze den NDK-Pfad):
  `python android/build_lame_wheels.py --ndk "$ANDROID_HOME/ndk/30.0.16248370"`.
  Verwende unter Windows Git Bash und GNU make, und gib ihre Programmpfade mit `--bash`, `--shell`
  und `--make` an, wenn sie nicht im PATH liegen. Der Shell-Pfad muss einen kurzen Pfad ohne Leerzeichen haben.
  Öffne dann `android/` in Android Studio oder führe dort `gradlew assembleDebug` aus.
- Die App-Version ist die des Programms und wird aus `euterpes/__init__.py` gelesen.
- Chaquopy installiert `lameenc` und die neu gebaute LAME-Bibliothek nur aus `android/build/lame-wheels`;
  es kann nicht unbemerkt auf die alte, auf 4 KB ausgerichtete Bibliothek im Paketindex zurückfallen. Der Wheel-Builder
  prüft die festgelegten Hashes der Quelle und des Upstream-Wheels, linkt LAME mit dem NDK mit
  16-KB-Ausrichtung und entfernt das ungenutzte alte Kommandozeilenprogramm. Diese Wheels sind
  nur für diese App gedacht: Die neu gebaute Bibliothek zielt auf API 26, obwohl ihr geerbtes Wheel-Tag API 21 nennt;
  der Gradle-Build erzwingt API 26 oder höher. Der Builder braucht Netzwerkzugriff für seine festgelegten Eingaben.
  Chaquopy braucht Python 3.13 auf dem Computer, passend zur App. Wo das Standard-`python`
  eine andere Version ist, setze `euterpes.buildPython=<Pfad zu Python>` in `android/local.properties`.
- Der Bibliotheksquelltext von LAME 3.100 steht unter LGPL Version 2 oder später; das Wheel `lameenc` 1.7.0 gibt
  LGPL Version 3 an. Ihre Lizenzdateien bleiben in den gepackten Abhängigkeiten. Der Builder verwendet das
  unveränderte [LAME-Quellarchiv](https://downloads.sourceforge.net/project/lame/lame/3.100/lame-3.100.tar.gz)
  und das [Encoder-Wheel von Chaquopy](https://chaquo.com/pypi-13.1/lameenc/), das auf
  [lameenc 1.7.0](https://github.com/chrisstaite/lameenc/tree/v1.7.0) mit
  [Chaquopys Build-Patch](https://github.com/chaquo/chaquopy/blob/0438424bfc4cb582e4b214bbabfcd4bdf1152bb5/server/pypi/packages/lameenc/patches/chaquopy.patch) beruht.
  Das Binding-Wheel enthält den LGPLv3-Text, aber nicht den GPLv3-Text, den dieser einbezieht.
  Wer die App verbreitet, muss die geltenden GPL-/LGPL-Texte sowie die Anforderungen an Quelltext, Hinweise, Austausch und
  Installation prüfen; die Lizenzdateien des Wheels beizubehalten, stellt allein noch keine
  Einhaltung sicher.
- Quelle, Hashes der Eingabe-Wheels, NDK-Revision und Build-Flags sind festgelegt. Die Zeitstempel im Archiv des neu gebauten Wheels
  sind fest; identische Bytes auf verschiedenen Rechnern oder Toolchains sind nicht
  garantiert.
- Führe nach dem Bauen `python android/verify_16k.py android/app/build/outputs/apk/debug/app-debug.apk`
  aus und denselben Befehl mit `android/app/build/outputs/bundle/release/app-release.aab` nach
  `bundleRelease`. Diese prüfen die ELF-Ladesegmente, auch in den verschachtelten Archiven von Chaquopy, nicht die ZIP-Ausrichtung.
  Prüfe die APK getrennt mit `zipalign -c -P 16 4 <apk>` aus dem SDK. Ein Release-Bundle
  braucht außerdem eine Signatur, die APK-Ausrichtungsprüfung von Play und einen Test auf einem Android-Gerät oder Emulator
  mit 16-KB-Seiten vor der Veröffentlichung.
- Der Build kopiert das Paket `euterpes` des Repositorys in die App, ohne `ui/`, die Desktop-Adapter
  und die Kommandozeile, sowie die Schrift Bravura und das Symbol als Android-Ressourcen.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` installiert sie auf einem Gerät oder
  Emulator. Ein Tablet-Layout im Handy-Emulator: `adb shell wm size 2560x1600` und
  `adb shell wm density 320` (rückgängig mit `wm size reset` und `wm density reset`, was das
  Handylayout zurückbringt, während die App läuft).

## Wo der Code liegt

| Bereich | Ort |
|---|---|
| Die Fassade, die Kotlin aufruft (Bibliothek, Notensatz, MIDI, Metronom, Stimmgerät) | `euterpes/mobile.py` |
| Mit Desktop gemeinsames Seitenlayout | `euterpes/core/engraving/pages.py` |
| Android-Pfade (`IS_ANDROID`, privater App-Ordner) | `euterpes/paths.py` |
| Fenster, Leisten, Optionen, Layoutwahl | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| Handyfenster, untere Seiten und Bedienelemente | `Phone.kt` |
| Seiten | `WritePage.kt`, `LibraryPage.kt`, `ToolsPage.kt` |
| Bibliothek | `LibraryDialogs.kt`, `LibraryPreview.kt` |
| Üben | `PracticePage.kt`, `Practice.kt`, `Piano.kt`, `MidiKeys.kt`; `euterpes/services/app_practice.py` |
| Werkzeuge | `MetronomePage.kt`, `BeatViews.kt`; `TunerPage.kt`, `TunerDial.kt`, `TunerChart.kt` |
| Partiturzeichnung und Cursor | `ScoreView.kt`, `Engraving.kt` |
| Zustand und Python-Aufrufe | `AppState.kt`, `Python.kt` |
| Wiedergabe, Klick, Ton | `Player.kt`, `Sound.kt` |
| Mikrofon und YIN | `Listening.kt` (Tests in `app/src/test/`) |
| Export und WAV | `Exports.kt`, `Rendering.kt` |
| SVG-Schreiber | `euterpes/core/engraving/svg.py` |
| Abenteuer: Geschichte und Regeln; Text für Touch; Karte | `euterpes/core/quest.py`; `mobile.py`; `Quest.kt`, `QuestCard.kt` |
| Farben und Widgets | `Theme.kt`, `Widgets.kt` |
| Fassadentests | `tests/test_mobile.py` |
