"""
Tests for the ibek runtime commands
"""

from pathlib import Path

from ibek.globals import GLOBALS
from ibek.runtime_cmds.autosave import AutosaveGenerator, link_req_files
from ibek.runtime_cmds.commands import place_runtime_files, warn_shadowed_modules


def test_place_runtime_files(tmp_epics_root):
    """Runtime artifacts in config/ are placed into their boot locations."""
    config_dir = GLOBALS.IOC_FOLDER / GLOBALS.CONFIG_DIR_NAME
    config_dir.mkdir(parents=True, exist_ok=True)
    (config_dir / "device.proto").write_text("Terminator = CR;\n")
    (config_dir / "extra.db").write_text("record(ai, x) {}\n")
    (config_dir / "ioc.yaml").write_text("ioc_name: test\n")  # not placed

    place_runtime_files(config_dir)

    assert (GLOBALS.RUNTIME_PROTOCOL / "device.proto").exists()
    assert (GLOBALS.RUNTIME_DB / "extra.db").exists()
    assert not (GLOBALS.RUNTIME_PROTOCOL / "ioc.yaml").exists()


def test_autosave_generator(samples, tmp_epics_root):
    """Test the autosave generator"""

    link_req_files()
    link_req_files()
    files = list((tmp_epics_root / "autosave").glob("*"))
    assert len(files) == 1

    autosave_gen = AutosaveGenerator(samples / "runtime" / "ioc.subst")
    assert (
        str(autosave_gen.subst_entries[0].template_file)
        == "$(IOCSTATS)/db/iocAdminSoft.db"
    )


def support_yaml(module: str) -> str:
    return (
        f"module: {module}\n"
        "entity_models:\n"
        "  - name: dev\n"
        "    description: a test device\n"
        "    parameters: {}\n"
    )


def test_warn_shadowed_modules(tmp_path: Path, capsys):
    image = tmp_path / "ibek-defs" / "dev.ibek.support.yaml"
    other = tmp_path / "ibek-defs" / "other.ibek.support.yaml"
    instance = tmp_path / "config" / "dev.ibek.support.yaml"
    for path, module in ((image, "dev"), (other, "other"), (instance, "dev")):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(support_yaml(module))
    broken = tmp_path / "config" / "broken.ibek.support.yaml"
    broken.write_text("module: [unclosed\n")

    warn_shadowed_modules([image, other], [instance, broken])
    err = capsys.readouterr().err
    assert "module 'dev' is defined by both the image" in err
    assert str(image) in err and str(instance) in err
    assert "'other'" not in err

    warn_shadowed_modules([other], [instance])
    assert capsys.readouterr().err == ""
