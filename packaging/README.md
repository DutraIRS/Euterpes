# Release checklist

1. Update `CHANGELOG.md` and the version in `euterpes/__init__.py`.
2. `powershell -ExecutionPolicy Bypass -File packaging\build.ps1` — runs tests, builds the
   folder, the portable zip and the installer, each self-tested.
3. Install `dist\Euterpes-Setup.exe` on a clean machine (or a VM) and open a `.ly` file.
4. Tag `vX.Y.Z` and push; `release.yml` builds again on the runner and publishes the
   artefacts with their checksums.
