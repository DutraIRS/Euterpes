# Die Bibliothek

Die Bibliothek ist ein Ordner, in dem Euterpes deine Stücke zusammenhält, ähnlich wie Calibre Bücher verwaltet.

![Die Seite „Bibliothek“](../../../website/assets/screenshots/library-light.png)

## Den Speicherort wählen

Das Windows-Installationsprogramm fragt auf seiner Seite *Bibliothek* danach; vorgeschlagen wird *Documents\Euterpes\Library* oder dein bisheriger Ordner. Du kannst jeden Ordner wählen. Eine erneute Installation lässt die Bibliothek unverändert und fügt nichts hinzu. Beim portablen ZIP und unter Linux, wo kein Installationsprogramm fragt, erscheint beim ersten Start stattdessen **Wo soll es gespeichert werden?**. Später lässt sie sich auf der Seite „Bibliothek“ mit **Bibliotheksort ändern…** verschieben; **Bibliothek auswählen…** erscheint, solange noch keine vorhanden ist.

Eine neue Bibliothek erhält zehn Beispielstücke, nach Epoche und Autor geordnet (`antiquity/seikilos/seikilos-epitaph/`, `romantic/chopin/…`):

- Seikilos, *Das Epitaph des Seikilos*, unter *Antike* (die Partitur, mit der Euterpes startet, mit ihrer Zeichnung des Seikilos)
- Bach, *Polonaise in F-Dur*
- Petzold, *Menuett in G* (seine ersten acht Takte waren früher die Startpartitur von Euterpes)
- Mozart, *Menuett KV 2*
- Beethoven, *Klaviersonate Nr. 1, I. Allegro*
- Chopin, *Nocturne op. 9 Nr. 2*
- Debussy, *Clair de lune*
- Rachmaninow, *Präludium op. 3 Nr. 2*
- Beethoven, *Sinfonie Nr. 5, I. Allegro con brio*, und *Klavierkonzert Nr. 3, I. Allegro con brio*: vollständige erste Sätze mit Partituren von zwölf bzw. siebzehn Notensystemen, transponierenden Instrumenten und eigenem Klang, um Layout und Wiedergabe eines Orchesters auszuprobieren. Sie sind aus den LilyPond-Quellen des Mutopia Project gesetzt, die Euterpes unverändert öffnet.

Eine mit einer älteren Version erstellte Bibliothek erhält die in neueren Versionen mitgelieferten Stücke jeweils einmal; ein entferntes Stück wird nicht wieder hinzugefügt.

Einrichtung und Audioberechnung laufen im Hintergrund; die Seite zeigt den Fortschritt an.

## Durchsuchen und öffnen

Öffne **Bibliothek** (**Strg+5**). Das Feld **Suchen** über dem Baum behält alle Stücke, deren Titel, Komponist, Katalognummer, Jahr, Charakter, Quelle oder Ordner sämtliche eingegebenen Wörter enthält; Großschreibung und Akzente spielen keine Rolle. Der Baum bildet genau die Ordnerstruktur der Bibliothek ab: Jeder Ordner ist eine Kategorie, jedes Stück ein Blatt. Ordnernamen stehen auf der Platte in Kebab-Schreibweise und erscheinen als Titel (`late-romantic` wird *Late Romantic*); ein Stück zeigt seinen Titel. Ein Klick zeigt Komponist, Katalognummer, Jahr, Charakter, Quelle und Lizenz. Enthält der Stückordner ein PDF, erscheinen die ersten zwölf Seiten daneben und lassen sich durchscrollen.

## Ordnen

**Neue Kategorie…** neben *Stück hinzufügen…* legt eine Kategorie an. Auch ein Rechtsklick auf den Baum bietet das, dazu **Kategorie umbenennen…** und **Kategorie entfernen** (nur leere). Bei einem Stück vergibt **Stück umbenennen…** einen neuen Titel; Ordner und Dateien (`.ly`, `.pdf`, `.wav`, `.mid`) erhalten den passenden Namen. **Stück entfernen…** fragt nach und verschiebt den Ordner danach in den Papierkorb, aus dem er wiederhergestellt werden kann. **Im Ordner anzeigen** öffnet den Stück- oder Kategorieordner im Dateimanager. Ziehe Stück oder Kategorie auf eine andere Kategorie oder in den leeren Bereich für die oberste Ebene. Jede Änderung wirkt sofort auf die Ordner auf der Platte, sodass Ordner und Seite übereinstimmen. Umgekehrt erscheinen von Hand erstellte, umbenannte, verschobene oder gelöschte Ordner sowie Änderungen an `metadata.json` nach einem Moment in der Seite. Bibliotheken älterer Versionen mit Stücken direkt in Epochenordnern werden beim nächsten Öffnen nach Epoche und Autor geordnet; anderswo abgelegte Stücke bleiben.

**Dieses Stück öffnen** öffnet eine **neue, ungespeicherte** Partitur auf der Seite „Schreiben“. Ein Doppelklick im Baum öffnet sie sofort, ohne den Umweg über die Schaltfläche. Die Bibliothek selbst bleibt beim Bearbeiten dieser Kopie unverändert. Speichere Änderungen mit **Strg+S**.

## Ein Stück hinzufügen

Klicke in der Bibliothek auf **Stück hinzufügen…** oder drücke **Strg+Umschalt+I** (*Datei ▸ Zur Bibliothek hinzufügen…*) und wähle eine LilyPond-, MusicXML-, MEI-, ABC-, MIDI-, LaTeX-, Scan- oder Aufnahmedatei (siehe [Import und Export](import-export.md)). LilyPond-Dateien kommen samt den darin benannten Bildern unverändert hinzu. Die geöffnete Partitur wird nicht berührt. Euterpes liest die Datei und schlägt Titel und Komponisten vor. Prüfe sie, ergänze *Katalognummer*, *Jahr*, *Charakter*, *Quelle*, *Lizenz* und *Ordner* (beispielsweise `romantic/chopin`) und bestätige. Euterpes erzeugt anschließend PDF, MIDI und Audio.

## Auf der Platte

Jedes Stück besitzt einen nach ihm benannten Ordner mit:

- LilyPond-Quelltext (`.ly`),
- MIDI-Datei,
- gesetztem PDF,
- Audio (WAV: Ein hinzugefügtes Stück erklingt in der in den Optionen gewählten Soundfont; die mit Euterpes gelieferten Stücke und neu berechnetes Audio verwenden den integrierten Synthesizer),
- `metadata.json`.

Übergeordnete Ordner kannst du beliebig tief nach Komponist, Epoche oder anderem System anlegen, auf der Seite oder in deinem Dateimanager. Ein Ordner mit `metadata.json` ist ein Stück. Die Bibliothek lässt sich wie jeder andere Ordner kopieren, sichern oder synchronisieren.

Audio einer älteren Euterpes-Version wird einmal im Hintergrund neu berechnet.

Die mitgelieferten Stücke sind gemeinfrei oder stehen unter Creative-Commons-Namensnennung-Weitergabe-unter-gleichen-Bedingungen; Quelle und Lizenz erscheinen in den Details.
