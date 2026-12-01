"""
Tests for `ibek ioc extract-runtime-assets` (extract_assets)
"""

from pathlib import Path

import pytest

from ibek.ioc_cmds.assets import extract_assets


@pytest.fixture
def assets(tmp_epics_root: Path, tmp_path: Path, monkeypatch) -> Path:
    monkeypatch.chdir(tmp_path)
    return tmp_path / "assets"


def runtime(assets: Path, path: Path) -> Path:
    return assets / path.relative_to("/")


def test_symlinked_support_folder_kept(tmp_epics_root: Path, assets: Path):
    # a runtime pattern linked into support from generic-source
    pattern = tmp_epics_root / "generic-source" / "ibek-runtime-streamdevice" / "X"
    (pattern / "db").mkdir(parents=True)
    (pattern / "db" / "x.template").write_text("record(ai, x) {}\n")
    (tmp_epics_root / "support" / "X").symlink_to(pattern)

    extract_assets(assets, tmp_epics_root, [], defaults=True)

    link = runtime(assets, tmp_epics_root / "support" / "X")
    assert link.is_symlink()
    assert Path.readlink(link) == pattern
    # generic-source moved with the defaults, so the target is in /assets
    assert runtime(assets, pattern / "db" / "x.template").is_file()

    # a compiled module still has its db folder moved
    adsim = runtime(assets, tmp_epics_root / "support" / "ADSimDetector")
    assert (adsim / "db").is_dir()
    assert not adsim.is_symlink()


def test_default_assets(tmp_epics_root: Path, assets: Path, tmp_path: Path):
    (tmp_epics_root / "versions.json").write_text("{}\n")

    extract_assets(assets, tmp_epics_root, [], defaults=True)

    assert runtime(assets, tmp_epics_root / "versions.json").is_file()
    assert runtime(assets, tmp_path / "venv").is_dir()


def test_default_assets_uv_python(
    tmp_epics_root: Path, assets: Path, tmp_path: Path, monkeypatch
):
    python = tmp_path / "python"
    (python / "bin").mkdir(parents=True)
    monkeypatch.setenv("UV_PYTHON_INSTALL_DIR", str(python))

    extract_assets(assets, tmp_epics_root, [], defaults=True)

    assert runtime(assets, python / "bin").is_dir()
    assert not python.exists()
