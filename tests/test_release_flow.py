"""Publish, import, verify and select releases, using only temporary folders."""

import importlib.util
import json
import zipfile
from pathlib import Path

import pytest

from runtime import bootstrap, installer, launcher, release_index

spec = importlib.util.spec_from_file_location(
    "publish_release", Path(__file__).parents[1] / "dev" / "publish_release.py"
)
publisher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(publisher)


@pytest.fixture
def system(tmp_path, monkeypatch):
    source, bundle = tmp_path / "input", tmp_path / "bundle"
    data, cache = tmp_path / "data", tmp_path / "cache"
    for folder in (source, data, cache):
        folder.mkdir()
    monkeypatch.setattr(publisher, "INPUT", source)
    monkeypatch.setattr(publisher, "BUNDLE", bundle)
    monkeypatch.setattr(publisher, "PACKAGES", bundle / "packages")
    monkeypatch.setattr(publisher, "INDEX", bundle / "releases.json")
    monkeypatch.setattr(bootstrap, "BUNDLE_ROOT", bundle)
    monkeypatch.setattr(bootstrap, "BUNDLE_INDEX", bundle / "releases.json")
    monkeypatch.setattr(bootstrap, "BUNDLE_PACKAGES", bundle / "packages")
    for module in (bootstrap, installer, release_index):
        monkeypatch.setattr(module, "DATA", data)
    for module in (installer, launcher):
        monkeypatch.setattr(module, "CACHE", cache)

    def publish(version, content=b"app", make_default=True):
        (source / "app.exe").write_bytes(content)
        release = {"version": version, "notes": "", "make_default": make_default}
        (source / "release.json").write_text(json.dumps(release), encoding="utf-8")
        publisher.publish()

    publish.data, publish.cache = data, cache
    return publish


def selected():
    bootstrap.bootstrap()
    return launcher.pick_release(release_index.load_index()["releases"])["version"]


def test_published_release_is_installed(system):
    system("1.0.0", b"first")
    assert (installer.install(selected()) / "app.exe").read_bytes() == b"first"


def test_later_release_reaches_an_existing_user(system):
    system("1.0.0")
    assert selected() == "1.0.0"
    system("1.1.0")
    assert selected() == "1.1.0"


def test_non_default_release_does_not_replace_the_default(system):
    system("1.0.0")
    system("2.0.0", make_default=False)
    assert selected() == "1.0.0"


def test_versions_are_compared_as_numbers(system):
    system("1.9.0", make_default=False)
    system("1.10.0", make_default=False)
    assert selected() == "1.10.0"


def test_published_version_cannot_be_overwritten(system):
    system("1.0.0")
    with pytest.raises(RuntimeError, match="already exists"):
        system("1.0.0", b"changed")


def test_corrupt_package_is_rejected_on_every_attempt(system):
    system("1.0.0")
    bootstrap.bootstrap()
    with zipfile.ZipFile(system.data / "packages" / "app_1.0.0.zip", "w") as z:
        z.writestr("app.exe", b"tampered")
        z.writestr("checksum.sha256", "0" * 64)
    for _ in range(2):
        with pytest.raises(RuntimeError, match="Integrity"):
            installer.install("1.0.0")
    assert list(system.cache.iterdir()) == []


def test_tampered_cache_is_rejected(system):
    system("1.0.0")
    app_dir = installer.install(selected())
    (app_dir / "app.exe").write_bytes(b"tampered")
    with pytest.raises(RuntimeError, match="Integrity"):
        installer.install("1.0.0")
