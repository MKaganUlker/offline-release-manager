"""Import the developer-provided release bundle into user space."""

import shutil

from runtime.paths import BUNDLE_INDEX, BUNDLE_PACKAGES, BUNDLE_ROOT, DATA


def bootstrap():
    if not BUNDLE_ROOT.exists():
        raise RuntimeError("Release bundle missing")

    packages = DATA / "packages"
    packages.mkdir(parents=True, exist_ok=True)

    # Published packages are immutable, so an existing copy is never replaced.
    for pkg in BUNDLE_PACKAGES.glob("*.zip"):
        target = packages / pkg.name
        if not target.exists():
            shutil.copy(pkg, target)

    # The index changes with every release, so it is always refreshed.
    shutil.copy(BUNDLE_INDEX, DATA / "releases.json")
