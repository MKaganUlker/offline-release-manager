# Offline Release System

[![ci](https://github.com/MKaganUlker/offline-release-manager/actions/workflows/ci.yml/badge.svg)](https://github.com/MKaganUlker/offline-release-manager/actions/workflows/ci.yml)

Publish and run versioned Windows executables on machines without network access, such as lab
or industrial PCs. The developer publishes a bundle; the user only opens a launcher.
Python standard library only.

```
app.exe + release.json --publish--> release_bundle/ --launcher--> verify SHA-256 --> run
        developer                   (copied by hand)                   user
```

## Behaviour

| Concern | How it is handled |
|---|---|
| Released versions change | Publishing an existing version number is refused |
| Corrupt package | Unpacked to a staging folder and moved into place only if its SHA-256 matches |
| File changed after install | The cached executable is verified again on every launch |
| Which version runs | The one marked `make_default`, otherwise the highest version number |
| Stale versions | Other cached versions are removed before launch |
| Rollback | Older packages stay in the bundle and can be chosen in the launcher window |

The checksum travels inside the package, so it detects corruption and accidental changes. It is
not a signature and does not stop someone who can rebuild the package.

## Use

Put your program at `dev/release_input/app.exe`, set the version in
`dev/release_input/release.json`, then from the repository root:

```bash
python dev/publish_release.py      # writes release_bundle/
python -m runtime.ui               # launcher window with version list and notes
python -m runtime.launcher         # or start the default version directly
```

Ship `runtime/` and `release_bundle/` together.

## Test

```bash
pip install -e ".[dev]"
pytest -q
```

The tests publish, import, install and tamper with releases in temporary folders.

More detail: [docs/overview.md](docs/overview.md)
