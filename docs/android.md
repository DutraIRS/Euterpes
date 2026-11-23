# Euterpes on Android

Euterpes runs on Android tablets through **Chaquopy**, which embeds Python in a normal Android
app: native Kotlin and Jetpack Compose screens, laid out as the desktop's, drive the same Python
core the desktop uses through the Qt-free facade [`euterpes.mobile`](../euterpes/mobile.py). Why:
[ADR 7](adr/007-android-with-chaquopy.md).

## Status (alpha, tablets first)

Checked on a tablet-sized emulator (1280 × 800 dp, landscape), light and dark, 23 November 2026:

- **The window** as the desktop's: the rail of pages (Donate and Options at its foot), the page,
  and the bottom bar (play, stop, tempo from 25 to 200 %, the metronome, the bar and time, sound).
- **Write:** the ribbon (Write, Marks, Score and View tabs; New, Open, Save, Import, Record and
  Export at its right), the LilyPond text coloured as on the desktop with its slide tab, and the
  score engraved by Euterpes' own engraver on A4 sheets with 2 cm margins: pinch to zoom, drag to
  scroll, Fit, page turning, and a cursor following playback. The score is light whatever the
  program's theme, as on the desktop.
- **Library:** the bundled pieces, copied into the app's storage on first start, as the
  desktop's folder tree (era, author, piece); tap a piece for its details, again to open it.
- **Metronome:** the desktop's pendulum. Drag the stick to set the tempo (silent while held,
  beating from where it is let go), tap it to stop; 30 to 250 a minute, beats per bar, accent,
  tap tempo. It is the same metronome as the bottom bar's.
- **Tuner:** the reference tone, held or struck, for each instrument's strings or any note,
  with A4 from 400 to 480 Hz.
- **Options:** the six themes.

Not yet on Android: editing (the Write tab's tools show but are inactive), Practice, Composition,
listening with the microphone, the desktop's own synthesiser and soundfonts (playback uses
Android's General MIDI synthesiser), import and export, scroll and follow modes, translations, and
phones (see [what phones need](../android/PHONES.md)).

## Building

The Gradle project lives in `android/`.

- Open `android/` in Android Studio, or run `gradlew assembleDebug` there with a JDK 17 or newer
  and the Android SDK (API 35). On Windows, for example:
  `set JAVA_HOME=%LOCALAPPDATA%\Programs\Eclipse Adoptium\jdk-21…` then `gradlew assembleDebug`.
- The build copies the repository's `euterpes` package into the app, without `ui/`, the desktop
  adapters and the command line, and the Bravura font and the icon as Android resources.
- `adb install -r android/app/build/outputs/apk/debug/app-debug.apk` puts it on a device or
  emulator. To try a tablet layout on a phone emulator: `adb shell wm size 2560x1600` and
  `adb shell wm density 320` (undo with `wm size reset` and `wm density reset`).

## Where the code lives

| Piece | Location |
|---|---|
| The facade Kotlin calls (library, engraving, MIDI, metronome, tuner) | `euterpes/mobile.py` |
| The page layout shared with the desktop's page view | `euterpes/core/engraving/pages.py` |
| Android paths (`IS_ANDROID`, the app's private folder) | `euterpes/paths.py` |
| The window: rail, bottom bar, Options | `android/app/src/main/java/io/github/dutrairs/euterpes/Shell.kt` |
| Pages | `WritePage.kt`, `LibraryPage.kt`, `MetronomePage.kt`, `TunerPage.kt` |
| The score's drawing and the cursor | `ScoreView.kt`, `Engraving.kt` |
| State and calls to Python | `AppState.kt`, `Python.kt` |
| Sound: playback, clicks, the tone | `Player.kt`, `Sound.kt` |
| Colours and widgets copied from the desktop | `Theme.kt`, `Widgets.kt` |
| Facade tests | `tests/test_mobile.py` |
