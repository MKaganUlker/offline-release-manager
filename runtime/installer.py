import shutil
import zipfile

from runtime.paths import CACHE, DATA
from runtime.verifier import sha256


def verify(app_dir):
    expected = (app_dir / "checksum.sha256").read_text(encoding="utf-8").strip()
    if sha256(app_dir / "app.exe") != expected:
        raise RuntimeError("Integrity verification failed")


def install(version: str):
    """Return a verified install directory for the version.

    A package is unpacked beside the cache entry and moved into place only after
    it passes verification. A cached version is verified again on every launch.
    """
    target = CACHE / version
    if target.exists():
        verify(target)
        return target

    zip_path = DATA / "packages" / f"app_{version}.zip"
    if not zip_path.exists():
        raise RuntimeError("Package missing")

    staging = CACHE / f"{version}.partial"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)

    try:
        with zipfile.ZipFile(zip_path) as z:
            z.extractall(staging)
        verify(staging)
        staging.rename(target)
    finally:
        if staging.exists():
            shutil.rmtree(staging)

    return target
