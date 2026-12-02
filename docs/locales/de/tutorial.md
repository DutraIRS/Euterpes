# Tutorial: deine ersten 30 Minuten

Eine praktische Tour. Jeder Schritt sagt, was du tun sollst und was du sehen solltest. Schritte mit *optional* brauchen ein MIDI-Keyboard, ein Mikrofon oder ein Instrument; überspringe sie, wenn du keins hast.

Lieber ein Spiel? *Help ▸ Orpheus' Journey* vermittelt dieselben Fähigkeiten als kurzes Abenteuer.

## 1. Installieren und die erste Partitur öffnen

1. Lade **Euterpes-Setup.exe** vom [neuesten Release](https://github.com/DutraIRS/Euterpes/releases/latest) herunter und starte sie.
2. Starte Euterpes.

**Du solltest sehen:** die Seite Write mit dem *Song of Seikilos*, dem ältesten vollständig erhaltenen Lied: links LilyPond-Text, rechts das Notensystem. Fragt ein Fenster, wo deine Bibliothek liegen soll, nimm vorerst den Vorschlag.

![Die Seite Write](../../../website/assets/screenshots/write-light.png)

## 2. Abspielen

Drücke **Strg+Leertaste** oder die grüne Play-Schaltfläche unten links.

**Du solltest sehen:** einen Cursor, der über das Notensystem wandert, während die Musik erklingt. Mit **Strg+Leertaste** pausierst du, mit **Strg+.** hältst du an und springst zum Anfang.

Probiere das Feld **Tempo** neben Play: 50 spielt halb so schnell. Die Partitur bleibt unverändert, nur die Wiedergabe wird langsamer.

## 3. Den Takt halten

Klicke in der unteren Leiste auf **Metronome**: Das Metronom tickt. Drücke Play: Jetzt klickt es mit der Musik. Ein weiterer Klick hält es an. Sein kleiner Pfeil öffnet die Metronom-Seite und den Einzähler.

**Du solltest sehen:** ein kleines Pendel neben dem Metronome-Knopf, solange es tickt, und du hörst auf jeden Schlag einen Klick, betont auf dem ersten jedes Takts.

## 4. Eine Note im Text ändern

1. Suche im Text eine Note wie `d4` und ändere sie in `e4`.
2. Höre kurz auf zu tippen.

**Du solltest sehen:** die Note wandert auf dem Notensystem. Die Partitur folgt dem Text einen Moment nach deiner Pause.

## 5. Den Text kaputtmachen und reparieren

Tippe irgendwo zwischen die Noten `zz4`.

**Du solltest sehen:** den Unsinn im Text unterstrichen. Halte die Maus darüber, um zu lesen, was falsch ist. Die untere Leiste zählt die Probleme; ein Klick auf ihr Symbol springt zum nächsten. Lösche `zz4`, und die Linie verschwindet. Alles andere wurde weiter gespielt und gezeichnet: Euterpes behält, was es nicht lesen kann, und sagt es dir.

## 6. Eine Note anklicken

Ein Stück öffnet sich in **Lesen**; ein Klick auf eine Note setzt dort nur die Stelle, an der die Wiedergabe beginnt, damit aus Versehen nichts geändert wird. Drücke **E** oder die Stiftschaltfläche neben Rückgängig, um zu **Bearbeiten** zu wechseln. Klicke dann auf einen Notenkopf im Notensystem.

**Du solltest sehen:** die Note hervorgehoben und ihren Text im Editor markiert. Es geht auch andersherum: Bewege den Textcursor, und die passende Note leuchtet auf.

## 7. Eine Note ziehen

Wähle in Bearbeiten **Verschieben**, die Hand auf dem Tab Schreiben. Drücke auf einen Notenkopf und ziehe ihn nach oben oder unten.

**Du solltest sehen:** einen Schatten der Note, der am Notensystem entlangschreitet. Lässt du los, ändert sich der Text (anderer Buchstabe oder andere Oktave), und **Strg+Z** macht es in einem Schritt rückgängig. Keine andere Note der Datei ändert sich.

## 8. Die Palette benutzen

Klicke auf ein Symbol im Ribbon über dem Notensystem, um es scharfzuschalten: einen anderen Notenwert (im Tab Noten), eine Pause, einen Punkt, ein Kreuz, einen Staccato-Punkt (Zeichen), *mf*. Es bleibt gedrückt, und eine Zeile unter dem Ribbon zeigt, was scharfgeschaltet ist. Klicke dann jede Note an, auf die es angewendet werden soll, oder ziehe das Symbol auf eine Note. Dasselbe Symbol nochmals oder **Stopp** legt es ab.

Ist ein Notenwert scharfgeschaltet, schreibt ein Klick auf eine freie Stelle des Notensystems dort eine Note.

**Du solltest sehen:** den Text entsprechend geändert. Probiere auch die Tastatur: Bei gewählter Note bewegen **Auf** und **Ab** sie um einen Schritt, **Strg+Auf** um eine Oktave, **3** macht sie zur Viertelnote, **.** fügt einen Punkt hinzu, **+** ein Kreuz, **Entf** macht sie zur Pause. Die Buchstaben **A** bis **G** fügen danach eine Note ein. Siehe [Musik schreiben](writing.md).

## 9. Auswählen, kopieren und transponieren

1. Ziehe ein Rechteck über mehrere Noten. (Umschalt- oder Strg-Klick fügt eine Note hinzu oder nimmt sie heraus; **Strg+A** wählt alles.)
2. Drücke **Strg+C**, klicke eine spätere Note an und drücke **Strg+V**.
3. Wähle *Edit ▸ Transpose…*, dann *By an interval*, *Up*, *Major second* und wende es auf *The selected notes* an.

**Du solltest sehen:** die Kopie nach der angeklickten Note eingefügt und die gewählten Noten einen Ganzton höher. Jede Aktion ist ein Schritt für Rückgängig.

## 10. Den Text ausblenden

Drücke **Strg+T** oder die erste Schaltfläche der Werkzeugleiste.

**Du solltest sehen:** den Text nach links wegrutschen und die Partitur die ganze Seite einnehmen. Mit **Strg+T** kommt er so zurück, wie du ihn verlassen hast.

## 11. Speichern und exportieren

Drücke **Strg+S** und gib der Partitur einen Namen. Klicke dann in der Werkzeugleiste auf **Export**.

**Du solltest sehen:** ein Menü: PDF, PNG, SVG, MIDI, WAV, MP3, MusicXML und eine Kopie als LilyPond. Wähle *Export as PDF* und öffne die Datei.

## 12. Üben

Öffne **Practice** (**Strg+2**). Wähle deinen Part, zum Beispiel *Right hand*, lasse die Eingabe auf *On-screen and computer keys* und drücke **Start practicing**.

![Die Seite Practice](../../../website/assets/screenshots/practice-light.png)

Spiele die markierte Note auf der Bildschirmklaviatur (oder der Tastenreihe A, S, D, F …). Bei *Wait for me* wartet die Musik, bis du die richtige Note spielst.

**Du solltest sehen:** die Musik an jeder Note anhalten und weiterlaufen, wenn du sie spielst. Am Ende zeigt eine Zusammenfassung, wie viele Noten du gefunden hast und wie viele pünktlich waren. Mit einem MIDI-Keyboard wählst du es unter *You play on*.

## 13. Eine schwere Stelle wiederholen

Halte **Alt** gedrückt und ziehe über zwei, drei Takte der Partitur, dann drücke die Loop-Schaltfläche in der unteren Leiste. Setze den Haken bei *Start slower, then speed up*, um mit 60 Prozent zu beginnen und bei jedem Durchgang 10 Prozent zuzulegen.

**Du solltest sehen:** die Takte schattiert und die Musik jedes Mal zu ihrem Anfang zurückspringen. Siehe [Üben](practice.md).

## 14. Ein Instrument stimmen (optional)

Öffne **Tuner** (**Strg+3**). Wähle ein Instrument, zum Beispiel *Violin*, und drücke **Play tone**, um den Ton einer Saite zu hören. Oder drücke **Listen** und spiele eine Saite.

![Die Seite Tuner](../../../website/assets/screenshots/tuner-light.png)

**Du solltest sehen:** eine Nadel, die sich mittig einstellt, wenn die Saite gestimmt ist, mit Notennamen und den Cent darüber oder darunter.

## 15. Umsehen

- **Metronome** (**Strg+4**): ein eigenständiger Klick mit Tap-Tempo.
- **Composition** (**Strg+5**): ein System für Flöte, Cello und mehr hinzufügen.
- **Library** (**Strg+6**): deine Stücke. *Open to practice* öffnet eines.
- *View ▸ Theme*: probiere Dark oder Sepia.

## Wie weiter?

- [Musik schreiben](writing.md) für alles, was der Notensystem-Editor kann.
- [Import und Export](import-export.md), um eine MusicXML- oder MIDI-Datei zu öffnen.
- [Tastenkürzel](keyboard-shortcuts.md).
