# Tutorial: deine ersten 30 Minuten

Eine praktische Tour. Jeder Schritt sagt, was du tun sollst und was du sehen solltest. Schritte mit *optional* brauchen ein MIDI-Keyboard, ein Mikrofon oder ein Instrument; überspringe sie, wenn du keins hast.

Lieber ein Spiel? *Hilfe ▸ Orpheus’ Reise* vermittelt dieselben Fähigkeiten als kurzes Abenteuer.

## 1. Installieren und die erste Partitur öffnen

1. Lade **Euterpes-Setup.exe** vom [neuesten Release](https://github.com/DutraIRS/Euterpes/releases/latest) herunter und starte sie. Unter Linux nimm eines der Linux-Pakete von derselben Seite; siehe [Erste Schritte](getting-started.md#install).
2. Starte Euterpes.

**Du solltest sehen:** die Seite „Schreiben“ mit dem *Epitaph des Seikilos*, dem ältesten vollständig erhaltenen Lied: links LilyPond-Text, rechts das Notensystem. Fragt ein Fenster, wo deine Bibliothek liegen soll, nimm den Vorschlag vorerst an.

![Die Seite „Schreiben“](../../../website/assets/screenshots/write-light.png)

## 2. Abspielen

Drücke **Strg+Leertaste** oder die grüne Schaltfläche Wiedergeben unten links.

**Du solltest sehen:** einen Cursor, der über das Notensystem wandert, während die Musik erklingt. Mit **Strg+Leertaste** pausierst du, mit **Strg+.** hältst du an und springst zum Anfang. Solange du in der Partitur arbeitest, tut die **Leertaste** allein dasselbe.

Probiere das Feld **Tempo** neben Wiedergeben: 50 spielt halb so schnell. Die Partitur bleibt unverändert, nur die Wiedergabe wird langsamer.

## 3. Den Takt halten

Klicke in der unteren Leiste auf **Metronom**: Das Metronom tickt. Drücke Wiedergeben: Jetzt klickt es mit der Musik. Ein weiterer Klick hält es an. Sein kleiner Pfeil öffnet die Seite „Metronom“ und stellt den Vorzähler ein.

**Du solltest sehen:** ein kleines Pendel, das auf der Schaltfläche Metronom schwingt, solange es tickt, und du hörst auf jeden Schlag einen Klick, mit einer Betonung auf dem ersten Schlag jedes Takts.

## 4. Eine Note im Text ändern

1. Suche im Text eine Note wie `d4` und ändere sie in `e4`.
2. Höre kurz auf zu tippen.

**Du solltest sehen:** wie die Note auf dem Notensystem wandert. Die Partitur folgt dem Text einen Moment nach deiner Pause.

## 5. Den Text kaputtmachen und reparieren

Tippe irgendwo zwischen die Noten `zz4`.

**Du solltest sehen:** den ungültigen Text unterstrichen. Halte die Maus darüber, um zu lesen, was falsch ist. Die untere Leiste zählt die Probleme; ein Klick auf ihr Symbol springt zum nächsten. Lösche `zz4`, und die Unterstreichung verschwindet. Alles andere wird weiter gespielt und gezeichnet: Euterpes behält, was es nicht lesen kann, und sagt es dir.

## 6. Eine Note anklicken

Ein Stück öffnet sich in **Lesen** (**Ansicht**, das Auge in der Gruppe *Maus* des Reiters Schreiben); ein Klick auf eine Note setzt dort nur die Stelle, an der die Wiedergabe beginnt, damit aus Versehen nichts geändert wird. Drücke **E** oder **Bearbeiten**, den Stift darunter, um zu **Bearbeiten** zu wechseln. Klicke dann auf einen Notenkopf im Notensystem.

**Du solltest sehen:** die Note hervorgehoben und ihren Text im Editor markiert. Es geht auch andersherum: Bewege den Textcursor, und die passende Note leuchtet auf.

## 7. Eine Note ziehen

Wähle in Bearbeiten **Verschieben**, die Hand im Reiter Schreiben. Drücke auf einen Notenkopf und ziehe ihn nach oben oder unten.

**Du solltest sehen:** einen Schatten der Note, der Stufe für Stufe über das Notensystem wandert. Lässt du los, ändert sich der Text (anderer Buchstabe oder andere Oktave), und **Strg+Z** macht es in einem Schritt rückgängig. Keine andere Note der Datei ändert sich.

## 8. Die Palette benutzen

Klicke auf ein Symbol im Menüband über dem Notensystem, um es zu aktivieren: einen anderen Notenwert (im Reiter Noten), eine Pause, einen Punkt, ein Kreuz, einen Staccato-Punkt (Zeichen), *mf*. Es bleibt gedrückt, der Mauszeiger trägt es über die Partitur, und die untere Leiste zeigt, was aktiv ist. Klicke dann jede Note an, auf die es angewendet werden soll, oder ziehe das Symbol auf eine Note. Dasselbe Symbol nochmals, **Esc** oder ein Rechtsklick deaktiviert es. Ohne Werkzeug in der Hand öffnet ein Rechtsklick ein Menü mit allem, was dort möglich ist.

Ist ein Notenwert aktiv, schreibt ein Klick auf eine freie Stelle des Notensystems dort eine Note.

**Du solltest sehen:** den Text entsprechend geändert. Probiere auch die Tastatur: Bei gewählter Note bewegen **Hoch** und **Herunter** sie um einen Schritt, **Strg+Hoch** um eine Oktave, **3** macht sie zur Viertelnote, **.** fügt einen Punkt hinzu, **+** ein Kreuz, **Entf** macht sie zur Pause. Die Buchstaben **A** bis **D**, **F** und **G** fügen danach eine Note ein (**E** wechselt zwischen Lesen und Bearbeiten). Siehe [Musik schreiben](writing.md).

## 9. Auswählen, kopieren und transponieren

1. Ziehe ein Rechteck über mehrere Noten im Notensystem. (Umschalt- oder Strg-Klick fügt eine Note hinzu oder nimmt sie heraus; **Strg+A** wählt alles.)
2. Drücke **Strg+C**, klicke eine spätere Note an und drücke **Strg+V**.
3. Wähle *Bearbeiten ▸ Transponieren…*, dann *Um ein Intervall*, *Aufwärts*, *Große Sekunde* und wende es auf *Die ausgewählten Noten* an.

**Du solltest sehen:** die Kopie nach der angeklickten Note eingefügt und die gewählten Noten einen Ganzton höher. Jede Aktion ist ein Schritt für Rückgängig.

## 10. Den Text ausblenden

Drücke **Strg+T**, klicke auf die Lasche am Trenner zwischen Text und Partitur oder drücke **Text** im Reiter Ansicht.

**Du solltest sehen:** den Text nach links wegrutschen und die Partitur die ganze Seite einnehmen. Mit **Strg+T** kommt er so zurück, wie du ihn verlassen hast.

## 11. Speichern und exportieren

Drücke **Strg+S** und gib der Partitur einen Namen. Klicke dann ganz rechts im Menüband auf **Exportieren**.

**Du solltest sehen:** ein Menü: PDF, PNG, JPEG, SVG, MIDI, WAV, FLAC, MP3, Ogg Vorbis, MusicXML und eine Kopie als LilyPond. Wähle *Als PDF exportieren* und öffne die Datei.

## 12. Üben

Öffne **Üben** (**Strg+2**). Wähle im Menüband deine Stimme, zum Beispiel *Rechte Hand*, lasse **Einrichtung** auf *Bildschirm- und Computertasten* und drücke **Üben beginnen**.

![Die Seite „Üben“](../../../website/assets/screenshots/practice-light.png)

Spiele die markierte Note auf der Bildschirmklaviatur (oder der Tastenreihe A, S, D, F …). Bei *Warte auf mich* wartet die Musik, bis du die richtige Note spielst.

**Du solltest sehen:** die Musik an jeder Note anhalten und weiterlaufen, wenn du sie spielst. Am Ende zeigt eine Zusammenfassung, wie viele Noten du gefunden hast und wie viele pünktlich waren. Mit einem MIDI-Keyboard drückst du **Einrichtung** und wählst es unter *Eingabe*.

## 13. Eine schwere Stelle wiederholen

Halte **Alt** gedrückt und ziehe über zwei, drei Takte der Partitur, dann drücke die Schaltfläche Schleife in der unteren Leiste. Setze den Haken bei *Langsamer beginnen, dann schneller werden*, um mit 60 Prozent zu beginnen und bei jedem Durchgang 10 Prozent zuzulegen.

**Du solltest sehen:** die Takte schattiert und die Musik jedes Mal zu ihrem Anfang zurückspringen. Siehe [Üben](practice.md).

## 14. Ein Instrument stimmen (optional)

Öffne **Stimmgerät** (**Strg+3**). Wähle ein Instrument, zum Beispiel *Violine*, und drücke **Dauerton**, um den Ton einer Saite zu hören. Oder drücke **Zuhören** und spiele eine Saite.

![Die Seite „Stimmgerät“](../../../website/assets/screenshots/tuner-light.png)

**Du solltest sehen:** eine Nadel, die sich mittig einstellt, wenn die Saite gestimmt ist, mit dem Notennamen und der Abweichung in Cent nach oben oder unten.

## 15. Umsehen

- **Metronom** (**Strg+4**): ein eigenständiger Klick mit Tap-Tempo.
- **Bibliothek** (**Strg+5**): deine Stücke. *Dieses Stück öffnen* öffnet eines.
- **Rhythmus**, **Vom-Blatt-Spiel** und **Diktat**, die Reiter neben Üben auf der Seite „Üben“: einen Rhythmus im Takt spielen, ein paar Takte vom Blatt spielen oder eine gehörte Melodie aufschreiben. Siehe [Üben](practice.md).
- *Ansicht ▸ Design des Programms*: probiere Dunkel oder Sepia.

## Wie geht es weiter?

- [Musik schreiben](writing.md) für alles, was der Notensystem-Editor kann.
- [Import und Export](import-export.md), um eine MusicXML- oder MIDI-Datei zu importieren.
- [Tastenkürzel](keyboard-shortcuts.md).
