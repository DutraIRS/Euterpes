# Frequently asked questions

## Is Euterpes ready for everyday score editing?

No. It is pre-alpha software. Keep source backups and expect parser or interface limitations. There is no stable release yet.

## Does it support every LilyPond file?

No. Euterpes parses a documented, evolving subset. Unsupported syntax can be preserved in the text while missing or rendering differently in the live view. LilyPond remains the authority for full engraving.

## Do I need LilyPond installed?

No, not for the built-in interactive score view. LilyPond is optional and is used for its engraved preview/output integration. Avoid compiling untrusted `.ly` files because LilyPond supports executable Scheme.

## Why is playback silent?

Check that Windows has an active output device and that Euterpes is not muted in the volume mixer. Audio hardware and drivers vary; playback should be tested on the target machine.

## Can I import a scan or a MIDI file?

Import work is in progress. Do not rely on a specific import workflow unless it is present and documented in the exact version you are using. The roadmap includes score recognition through external OMR engines and conversion paths; that is not the same as a shipped, stable OCR feature.

## Can I practise with a microphone or MIDI keyboard?

These are planned directions, not currently supported end-user promises. See [the roadmap](https://github.com/DutraIRS/Euterpes/blob/main/ROADMAP.md).

## Does Euterpes check for updates online?

By default, about four seconds after startup it requests the public `version.json` file from the project website. It sends no score contents, preferences or personal identifiers. The check fails silently when the network or website is unavailable. A newer version produces a small notice no more than once for that version. Disable or re-enable the check under **Tools → Check for updates at startup**.

## Where can I report a defect?

Use the [GitHub issue tracker](https://github.com/DutraIRS/Euterpes/issues). Include the operating system, Python version, steps to reproduce, and a minimal score file when safe to share.
