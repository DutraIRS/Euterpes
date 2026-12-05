# Komposition: Instrumente, Tonumfänge und Einzelstimmen

Die Gruppe **Instrumente** im Reiter **Partitur** fügt Instrumente zu einer Partitur hinzu, prüft, ob jedes Notensystem zu den Möglichkeiten seines Instruments passt, und speichert ein Notensystem als eigene Stimme. Jede Änderung erfolgt im Text, daher kann **Strg+Z** sie zurücknehmen. (Diese Werkzeuge hatten früher eine eigene Seite; jetzt stehen sie bei den anderen Schreibwerkzeugen.)

## Ein Instrument hinzufügen

Klicke auf **Instrument hinzufügen** und wähle eines aus dem Menü. Das Notensystem wird unter den anderen eingefügt, nach dem Instrument benannt (der Name erscheint links in der ersten Zeile wie in einer gedruckten Partitur), und erhält seinen Schlüssel, die Tonart und Pausen der Partitur. Euterpes wechselt zur Seite „Schreiben“, damit du es ausfüllen kannst.

Ein transponierendes Instrument wird so notiert, wie der Spieler es liest, und in klingender Tonhöhe abgespielt: Das Notensystem einer B-Klarinette wird einen Ganzton höher notiert als es klingt, in ihrer eigenen Tonart; Euterpes erkennt dies über LilyPonds `\transposition`.

Verfügbare Instrumente sind Piccoloflöte, Querflöte, Oboe, B-Klarinette, Fagott, Horn in F, B-Trompete, Posaune, Tuba, Violine, Bratsche, Violoncello, Kontrabass und Klavier.

## Das Instrument eines Notensystems ändern

Klicke auf **Instrument ändern**, wähle das Notensystem und anschließend das Instrument (bei einer Partitur mit nur einem Notensystem werden die Instrumente direkt aufgelistet). Euterpes schreibt den Instrumentennamen, den Klang (`midiInstrument`), die Transposition und den Schlüssel in dieses Notensystem. Die Noten und die übrigen Einstellungen bleiben unverändert. Bei einem Klavier wird kein Schlüssel geändert, da seine beiden Notensysteme jeweils einen eigenen haben. Musik außerhalb eines `\new Staff` erhält ein Notensystem. Wenn ein Notensystem nicht geändert werden kann, ohne ein anderes mitzuzuändern, etwa wenn zwei Notensysteme gemeinsam Musik verwenden, die ihren Schlüssel enthält, weist Euterpes darauf hin und lässt den Text unverändert.

Mit einer [Soundfont](playback.md#your-own-soundfont) spielt das Notensystem anschließend mit dem Klang des Instruments.

## Den Tonumfang eines Notensystems prüfen

Klicke auf **Instrumente…**. Das Fenster **Instrumente** öffnet sich neben der Partitur, ohne sie zu blockieren. Wähle unter **Ein Notensystem der Partitur** ein **Notensystem**. Euterpes erkennt das Instrument am Namen des Notensystems und prüft sofort seinen Tonumfang; unter **Gespielt von** kannst du ein anderes Instrument wählen. Das Ergebnis ist entweder „Jede Note passt“ oder eine Liste der außerhalb des Tonumfangs liegenden Noten samt Takten. Klicke auf eine Note, um sie in der Partitur auszuwählen; das Fenster bleibt für die nächste Prüfung geöffnet. **Für dieses Notensystem verwenden** weist dem Notensystem dieses Instrument zu. Im Fenster lassen sich Notensysteme außerdem hinzufügen, benennen, anordnen und entfernen sowie eine Stimme extrahieren.

Die Tonumfänge sind notierte Tonumfänge von der tiefsten bis zur höchsten praktisch spielbaren Note. Auf einem Notensystem, dem ein Instrument zugewiesen ist, werden Noten außerhalb seines Tonumfangs auf dem Bildschirm rot gezeichnet; Exporte und Ausdrucke bleiben unverändert.

## Eine Stimme extrahieren

Klicke auf **Stimme extrahieren** und wähle das Notensystem im Menü (oder klicke im Fenster „Instrumente“ auf **Diese Stimme extrahieren…**). Euterpes speichert dieses Notensystem als eigene Partitur in der gewählten Datei: den Text der Partitur ohne die anderen Notensysteme. Bindebögen, Dynamikangaben, Wörter und Liedtext bleiben erhalten. Die Originalpartitur wird nicht verändert.
