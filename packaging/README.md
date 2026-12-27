# Release checklist

1. Read the whole benchmark with the program to be released, the last commit that changes it
   (`CONTRIBUTING.md`, "Import accuracy"; it takes many hours, and a run that was stopped goes
   on where it was):
   `python tools/accuracy/benchmark.py train --at COMMIT`, then the same with `test`.
2. Publish the numbers: `python tools/accuracy/release_record.py X.Y.Z RUN`, where `RUN` is
   `scratch/benchmark/runs/` followed by the commit's short hash. It writes
   `tools/accuracy/releases/X.Y.Z.json` and `ACCURACY.md`, and refuses when a number fell since
   the release before. A loss on the train set is mended; the cause of a loss on the test set
   is sought on the train set or on fresh pieces, never on the test pieces. Only the project's
   owner lets a release out with a loss (`--accept "why"`, which the record then shows).
3. Update `CHANGELOG.md` and the version in `euterpes/__init__.py`, and commit them with the
   record: the tests fail for a version that has none.
4. `powershell -ExecutionPolicy Bypass -File packaging\build.ps1` — runs tests, builds the
   folder, the portable zip and the installer, each self-tested.
5. Install `dist\Euterpes-Setup.exe` on a clean machine (or a VM) and open a `.ly` file.
6. Tag `vX.Y.Z` and push; `release.yml` builds again on the runner and publishes the
   artefacts with their checksums. Only then, with the snap in its store, does it run *Pages*:
   the website's `version.json` tells copies of the program of a version once it can be had.
   The merge of the version changes nothing on the website (*Pages* builds nothing while the
   version on `main` has no published release).

## Snap Store

The release workflow builds a snap after the other release jobs pass. On a tag push it
attaches the snap to the GitHub release and publishes to the Snap Store's `stable` channel
when the `SNAPCRAFT_STORE_CREDENTIALS` repository secret exists. A manual run builds the
snap without publishing it.

To configure the secret, install Snapcraft (`sudo snap install snapcraft --classic`) and run
the following in a terminal authenticated with `gh` and the Snap Store account that owns
`euterpes`:

```sh
(
  umask 077
  key_dir="$(mktemp -d)"
  key="$key_dir/snap-key.txt"
  trap 'rm -f "$key"; rmdir "$key_dir"' EXIT
  snapcraft export-login --snaps euterpes --channels stable \
    --acls package_access,package_push,package_release "$key" &&
    gh secret set SNAPCRAFT_STORE_CREDENTIALS -R DutraIRS/Euterpes < "$key"
)
```

Replace the secret when the exported credentials expire or are revoked.

## Google Play

The release workflow also builds the Android bundle (`play.yml`), signs it with the upload key
and sends it to the closed-testing track (`alpha`) when three repository secrets exist:
`PLAY_SERVICE_ACCOUNT_JSON` (a Google Cloud service account's JSON key, invited in Play Console
with "Release apps to testing tracks"), `ANDROID_UPLOAD_KEYSTORE_BASE64` (the upload key's
`.jks`, base64) and `ANDROID_UPLOAD_PASSWORD`. The repository variables `PLAY_TRACK` and
`PLAY_STATUS` change the track (`production` once Play allows it) and the release's status.
Without the secrets the bundle is kept as the artifact `play-bundle`, for uploading by hand.

Locally, `bundleRelease` signs with the key named in `android/local.properties`
(`euterpes.upload.storeFile`, `.storePassword`, `.keyAlias`, `.keyPassword`); each version
needs a higher version code, which comes from the version in `euterpes/__init__.py`.

## The installer's own test

`powershell -ExecutionPolicy Bypass -File packaging\test_installer.ps1` builds a probe copy of
the installer under other names, installs it silently (with `/LIBRARY=` for a throwaway
library), checks the self-test, the shortcut, the library and soundfont settings, uninstalls it
and checks what is left. `-DeleteData` deletes the data on uninstalling, `-Soundfont light`
downloads a soundfont, `-Interactive` drives the uninstaller's window.

## The Microsoft Store package (MSIX)

1. Build the folder (`build.ps1 -SkipInstaller -SkipZip`), then
   `powershell -ExecutionPolicy Bypass -File packaging\make_msix.ps1 -Sign`: the package in
   `dist\msix\`, signed with a self-signed certificate made once in the current user's store,
   its tile logos drawn from `tools\lyre.svg` (`packaging\msix_logos.py`).
2. `powershell -ExecutionPolicy Bypass -File packaging\test_msix.ps1` (with Euterpes closed)
   trusts the certificate on the local machine (a UAC prompt), installs the package, checks its
   logos and Start menu entry, runs the packaged program's self-test through its `euterpes`
   alias, opens a `.ly` file in it, uninstalls it, checks nothing is left and takes the trust
   back (a second UAC prompt).
3. For the Store, build without `-Sign`; the Store signs it. The name, publisher and publisher
   display name in `make_msix.ps1` are the ones Partner Center gives under *Product identity*;
   the release workflow's package is made with them too, and a tag's release submits it to the
   Store itself (job `msstore`), "What's new" included, when the four `PARTNER_CENTER_*` secrets
   are set. It replaces a pending submission, so don't tag while one made by hand is still in
   certification. *Partner Center sign-in test* (Actions) checks the secrets without submitting.
4. On Windows the update notice tells of a new version only once the Store offers it. A
   release turns the hourly *Store check* workflow on; when the Store offers the version, the
   check runs *Pages*, and the website's `version.json` then names it as `"windows"`; at its
   next run the check sees that the website says so and turns itself off, until the next
   release. `python tools/store_version.py` prints the version the Store offers.

An MSIX installs to a read-only folder and keeps what the program writes to `%LOCALAPPDATA%`
and to the registry in private copies of its own, removed when it is uninstalled; the library,
in Documents, is not redirected and stays.
