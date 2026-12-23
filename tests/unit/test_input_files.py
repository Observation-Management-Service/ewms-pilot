"""Test moving input files into the data hub."""

import json
from pathlib import Path

import pytest

from ewms_pilot.input_files import InputFileError, move_input_files


@pytest.fixture
def dirs(tmp_path: Path) -> tuple[Path, Path]:
    """Get a working directory (with files) and a data hub path."""
    cwd, hub = tmp_path / "cwd", tmp_path / "data" / "hub"
    (cwd / "subdir").mkdir(parents=True)
    (cwd / "subdir" / "file").write_text("nested")
    (cwd / "abc-s3-object").write_text("startup")
    (cwd / "ewms_htcondor_envfile.sh").write_text("token")
    return cwd, hub


def test_000__moves_only_listed(dirs: tuple[Path, Path]) -> None:
    """Listed files move; everything else stays."""
    cwd, hub = dirs
    move_input_files('["abc-s3-object"]', cwd, hub)

    assert [p.name for p in hub.iterdir()] == ["abc-s3-object"]
    assert (hub / "abc-s3-object").read_text() == "startup"
    assert not (cwd / "abc-s3-object").exists()
    assert (cwd / "ewms_htcondor_envfile.sh").exists()


def test_010__empty_list(dirs: tuple[Path, Path]) -> None:
    """An empty list does nothing."""
    cwd, hub = dirs
    move_input_files("[]", cwd, hub)
    assert not hub.exists()


@pytest.mark.parametrize(
    "name",
    ["", ".", "..", "subdir/file", "subdir/", "./abc-s3-object", "/etc/passwd", 1],
)
def test_100__unsafe_name(dirs: tuple[Path, Path], name: str | int) -> None:
    """Anything but a bare filename fails."""
    cwd, hub = dirs
    with pytest.raises(InputFileError):
        move_input_files(json.dumps([name]), cwd, hub)
    assert not hub.exists()


@pytest.mark.parametrize("name", ["missing", "subdir"])
def test_110__not_found(dirs: tuple[Path, Path], name: str) -> None:
    """A missing file (or a directory) fails."""
    with pytest.raises(InputFileError, match="not found"):
        move_input_files(json.dumps([name]), *dirs)


def test_120__already_in_data_hub(dirs: tuple[Path, Path]) -> None:
    """An existing data hub file is not overwritten."""
    cwd, hub = dirs
    hub.mkdir(parents=True)
    (hub / "abc-s3-object").write_text("original")
    with pytest.raises(InputFileError, match="already exists"):
        move_input_files('["abc-s3-object"]', cwd, hub)
    assert (hub / "abc-s3-object").read_text() == "original"


@pytest.mark.parametrize("value", ["abc-s3-object", '"abc-s3-object"', "{}"])
def test_130__not_a_json_list(dirs: tuple[Path, Path], value: str) -> None:
    """Anything but a JSON list fails."""
    with pytest.raises(InputFileError, match="JSON"):
        move_input_files(value, *dirs)
