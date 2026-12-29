import shutil
import subprocess

from runtime.bootstrap import bootstrap
from runtime.installer import install
from runtime.logger import get_logger
from runtime.paths import CACHE
from runtime.release_index import load_index

log = get_logger("launcher")


def pick_release(releases):
    """
    Pick exactly one release to run.

    Rules:
    1) If exactly one release is marked make_default → use it
    2) Otherwise → use highest semantic version
    """

    defaults = [r for r in releases if r.get("make_default") is True]
    if len(defaults) == 1:
        return defaults[0]

    def version_key(r):
        return tuple(map(int, r["version"].split(".")))

    return sorted(releases, key=version_key, reverse=True)[0]


def clean_cache_except(version: str):
    """
    Remove cached versions other than the selected one.
    Prevents stale execution.
    """
    if not CACHE.exists():
        return

    for d in CACHE.iterdir():
        if d.is_dir() and d.name != version:
            shutil.rmtree(d)


def launch():
    log.info("Launcher started")

    # Import release bundle into user space
    bootstrap()

    index = load_index()
    release = pick_release(index["releases"])
    version = release["version"]

    log.info(f"Selected version: {version}")

    # Prevent stale cache reuse
    clean_cache_except(version)

    app_dir = install(version)

    log.info(f"Executing app.exe from {app_dir}")
    subprocess.Popen([str(app_dir / "app.exe")])


if __name__ == "__main__":
    launch()
