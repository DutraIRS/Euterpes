# Ins Notenbild aufnehmen

Spiele ein Stück, und Euterpes schreibt es auf. Öffne **Datei ▸ Über Tastatur oder Mikrofon aufnehmen…** oder klicke rechts im Menüband auf **Aufnehmen**.

1. **Spielen mit**: den Bildschirm- und Computertasten (A S D F… für die weißen Tasten, Z und X zum Wechseln der Oktave), einem MIDI-Keyboard (klicke auf *Nach Keyboards suchen*, falls deines nicht aufgeführt ist) oder dem Mikrofon, das jeweils eine Note hört.
2. Wähle **Tempo**, **Taktart**, ob das **Metronom** klickt und wie viele Takte **Vorzähler** vorher gespielt werden, sowie unter **Rhythmus runden auf** den kürzesten Notenwert, den die Partitur verwenden soll.
3. Klicke auf **Start**, spiele nach dem Vorzähler und klicke auf **Stoppen und Partitur erstellen**.

Das Ergebnis wird als neue, noch nicht gespeicherte Partitur geöffnet: Speichere sie, um sie zu behalten. Die Notation folgt derselben Logik wie beim Import einer MIDI-Datei. Positionen werden auf das gewählte Raster gerundet; gleichzeitig beginnende Noten werden zu Akkorden; ein mit beiden Händen gespieltes Stück wird auf zwei Notensysteme verteilt; lange Noten werden über Taktstriche gebunden; eine etwas zu früh losgelassene Note (weniger als eine Achtel vor der nächsten, nach drei Vierteln ihrer Dauer) wird bis zur nächsten verlängert; größere Lücken werden zu Pausen; und die Tonart wird anhand der Noten vermutet. Die Partitur ist einfacher LilyPond-Text, sodass du alles von Hand nachbearbeiten oder erneut aufnehmen kannst.

Ohne Metronom gibt es keinen Vorzähler: Deine erste Note beginnt den ersten Takt, und das gewählte Tempo ist weiterhin die Grundlage für die Rhythmusmessung.

Auch die Android-App hat *Aufnehmen*, mit denselben Einstellungen und derselben Notation; siehe [Android](android.md).

## Datenschutz und Grenzen

Das Mikrofon wird während des Spielens analysiert und niemals aufgezeichnet. Die gespielten Noten bleiben nur so lange im Arbeitsspeicher, bis du die Partitur speicherst. Eine Aufnahme endet nach zwanzig Minuten automatisch; dies wird in der Partitur vermerkt.

## Noch nicht verfügbar

Triolen werden nicht angeboten: Sie würden auf die nächste Sechzehntelnote gerundet.
