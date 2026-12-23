"""Tools for making transferred input files available to containers."""

import json
import logging
import shutil
from pathlib import Path

LOGGER = logging.getLogger(__name__)


class InputFileError(Exception):
    """Raised when an input file cannot be placed in the data hub."""


def move_input_files(names_json: str, src_dir: Path, data_hub: Path) -> None:
    """Move each listed file from `src_dir` to `data_hub`.

    Only listed files are moved, since `src_dir` (the job's working directory)
    also holds files that containers must not see, like the envfile's queue tokens.
    """
    try:
        names = json.loads(names_json)
    except json.JSONDecodeError as e:
        raise InputFileError(f"Input files are not valid JSON: {names_json!r}") from e
    if not isinstance(names, list):
        raise InputFileError(f"Input files must be a JSON list: {names_json!r}")

    for name in names:
        # must be a bare filename -- note: Path("..").name == ".."
        if not isinstance(name, str) or name == ".." or Path(name).name != name:
            raise InputFileError(f"Input file must be a filename, not a path: {name!r}")

        src, dst = src_dir / name, data_hub / name
        if not src.is_file():
            raise InputFileError(f"Input file not found: {src}")
        if dst.exists():
            raise InputFileError(f"Input file already exists in data hub: {dst}")

        data_hub.mkdir(parents=True, exist_ok=True)
        shutil.move(src, dst)  # works across filesystems
        LOGGER.info(f"Moved input file to data hub: {dst}")
