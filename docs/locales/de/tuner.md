# Das Stimmgerät

Öffne **Stimmgerät** (**Strg+3**).

![Die Seite „Stimmgerät“](../../../website/assets/screenshots/tuner-light.png)

## Mit der Nadel stimmen

Das Stimmgerät besteht aus einem Zifferblatt. Der äußere Ring ist ein Notenrad: Die Note im Sichtfeld oben ist die Zielnote; die halbtönig benachbarten Noten liegen bei 45°, sodass die nächste sichtbar bleibt. Drehe das Rad durch Ziehen, durch Anklicken einer Note neben dem Sichtfeld, mit den Pfeiltasten (links/rechts ein Halbton, oben/unten eine Oktave) oder mit den runden Seitentasten: *‹‹* eine Oktave tiefer, *‹* einen Halbton tiefer, *›* einen Halbton höher, *››* eine Oktave höher. Jede Note zeigt Namen und Oktave samt enharmonischer Schreibweise: *C4 / B♯3*, *C♯4 / D♭4*. Die Namen folgen *Optionen ▸ Allgemein ▸ Notennamen*: Bei Solfège erscheinen sie in Solfège, und bei deutschen Buchstaben ist das B ohne Vorzeichen ein H (und B ist B♭). Innerhalb des Rads zeigt die Nadel die Abweichung in Cent, und die runde Schaltfläche **Zuhören** sitzt in der Mitte.

Klicke auf **Zuhören** und spiele jeweils eine Note. Das Stimmgerät zeigt:

- den **Notennamen** in der Mitte,
- eine **Nadel** auf einem Bogen von minus 50 bis plus 50 Cent: links bei zu tiefer und rechts bei zu hoher Tonhöhe,
- die Abweichung als Centzahl.

Innerhalb von 5 Cent zur Note liegt die Nadel im grünen Bereich und das Instrument ist gestimmt. Klicke anschließend auf **Zuhören beenden**.

Das Stimmgerät hört über das Mikrofon. Es öffnet dieses nur, während „Zuhören“ aktiv ist; Gehörtes wird sofort analysiert und nie gespeichert. Ist das Mikrofon in der unteren Leiste stummgeschaltet, weist die Schaltfläche darauf hin; klicke sie an, um das Zuhören zu erlauben.

## Nach Gehör stimmen: der Ton

**Dauerton** spielt die Note auf dem Rad und hält sie mit dem eingestellten A4; **Ton stoppen** beendet sie. **Anschlagen** lässt sie einmal erklingen und verklingen. Beide Schaltflächen sind gleich breit.

**Stimmen für.** Die Liste bestimmt das zu stimmende Ziel: *Beliebige Note* stimmt, was du spielst, mithilfe des Rads. *Gitarre*, *Bassgitarre*, *Ukulele*, *Violine*, *Bratsche* und *Violoncello* listen ihre Leersaiten in Standardstimmung auf. Wähle eine Saite; ihre Note wird ausgewählt und das Rad dreht sich dorthin.

**Anschlagen** lässt die Note einmal erklingen und verklingen wie eine gezupfte oder angeschlagene Saite: mit dem unter *Instrument (Soundfont)* gewählten Klang, falls vorhanden; sonst mit dem eigenen Instrumentenklang aus der Soundfont; andernfalls als einfacher Ton.

**Instrument.** Die Liste unter **Instrument (Soundfont)** bestimmt den Klang des gehaltenen Tons: einfacher Stimmton oder ein haltbares Instrument aus deiner Soundfont (Orgeln, Streicher, Bläser, Pads). Ein Klavier, eine Gitarre oder eine Glocke verklingt und wird nur über **Anschlagen** angeboten. Bei Violine, Bratsche oder Violoncello wird zugleich deren Klang für den Ton gewählt. Ein gehaltener Ton bleibt mit dem neuen Klang bestehen. Ohne Soundfont bietet die Liste nur den einfachen Stimmton; füge eine unter *Optionen ▸ Klang* hinzu ([Eigene Soundfonts](soundfonts.md)) oder wähle eine im Installationsprogramm.

## Zielnote

Aktiviere **Als Zielnote festlegen**, um das Rad auf der angezeigten Note zu sperren: Ziehen und die Pfeiltasten drehen es nicht mehr, die runden Schaltflächen verschieben dagegen die Zielnote selbst, und die Nadel misst die Abweichung von dieser Note oder Saite statt von der nächstgelegenen Note. Der grüne Bereich liegt 5 Cent um das Ziel. Ohne Sperre dreht das Rad zur gespielten Note und zeigt deren Abweichung. So lässt sich auch eine stark verstimmte Saite stimmen: Du siehst, wie weit du drehen musst, statt nur einen anderen Notennamen.

## Referenztonhöhe

**A4 =** stellt die Frequenz des A über dem eingestrichenen C von 400 bis 480 Hz ein. Es benennt die Note so wie *Notennamen* (*La4 =* in Solfège). Standard sind 440 Hz. Für viele Barockensembles eignet sich 415 Hz. Ton und Nadel folgen dieser Einstellung.

## Während des Stimmens

**Stimmungsverlauf** stellt die Centabweichung über die ganze Sitzung dar, links vom Beginn bis rechts zur Gegenwart, mit Zeitachse darunter. So erscheint etwa die langsame Verstimmung einer sich erwärmenden Flöte als schräge Linie, unabhängig von der Spieldauer. Unter dem Diagramm stehen Dauer, Anteil im grünen Bereich sowie Richtung und Cent pro Minute der Abweichung. Die Zusammenfassung zählt alle Messwerte der Sitzung, nicht nur die letzten Minuten. Abweichungen über 50 Cent – etwa bei noch stark verstimmter Saite im festgelegten Modus – zählen nicht als Stimmen.

Nach dem Ende des Zuhörens bleibt die Zusammenfassung als *Letzte Sitzung* sichtbar, bis erneut zugehört wird. Keine Stimmungsdaten werden gespeichert, auch nicht die Zahlen.
