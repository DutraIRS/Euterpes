# Security policy

## Reporting a vulnerability

Email the maintainer through the GitHub profile of the repository owner, or open a private
security advisory at https://github.com/DutraIRS/Euterpes/security/advisories. Please do not
open a public issue for a vulnerability. You will hear back within 14 days.

## Design commitments

- Opening a score never runs anything. The parser reads LilyPond text; it never executes the
  Scheme inside it. LilyPond itself does run Scheme, so the program asks before it runs
  LilyPond on a file it did not create.
- Imported files (MusicXML, compressed MusicXML) are treated as untrusted: size limits,
  no entity declarations, decompression-bomb checks.
- External programs are started with argument lists, never through a shell.
- Microphone input is processed in memory and never written to disk or sent anywhere.
- No telemetry. The only network request Euterpes makes is the update check at startup, which
  can be turned off. See [PRIVACY.md](PRIVACY.md).

## Supported versions

None yet; the project is pre-alpha and only the development branch receives fixes.
