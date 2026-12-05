"""Run the Lean statement extractor on a copy of a Lean file."""

from __future__ import annotations

import hashlib
import json
import subprocess
import tempfile
from importlib import resources
from pathlib import Path

from equireduce.cspr.ir import Extraction, ExtractionError, parse_extraction
from equireduce.result import LeanConfig

DEFAULT_LEAN_TIMEOUT_SECONDS = 240
_MAX_OUTPUT_CHARS = 50_000


def default_lean_config(project_dir: str | Path) -> LeanConfig:
    """Lean configuration with the CSPR timeout of 240 seconds per run."""
    return LeanConfig(str(project_dir), timeout_seconds=DEFAULT_LEAN_TIMEOUT_SECONDS)


def _extractor_source() -> str:
    template = resources.files("equireduce").joinpath("resources/cspr/Extract.lean")
    return template.read_text(encoding="utf-8")


def build_driver(source_text: str, output_path: Path) -> str:
    """Original text, then the extractor, then the command that runs it.

    Only theorems that start on or before the last line of the original text
    are reported, so the appended extractor never reports itself.
    """
    if not source_text.endswith("\n"):
        source_text += "\n"
    last_line = source_text.count("\n")
    target = json.dumps(str(output_path), ensure_ascii=False)
    return (
        f"{source_text}\n{_extractor_source()}\n"
        f"#eval EquiReduceCSPRExtract.run {target} {last_line}\n"
    )


def _clip(text: str) -> str:
    if len(text) <= _MAX_OUTPUT_CHARS:
        return text
    return text[:_MAX_OUTPUT_CHARS] + "\n... (output truncated)"


def extract_theorems(path: str | Path, config: LeanConfig) -> Extraction:
    """Extract top-level theorem statements from a Lean file.

    The file is copied, under its own name, into a temporary directory outside
    the Lean project; the original is only read. The copy is elaborated by
    ``config.command`` (by default ``lake env lean``) in ``config.project_dir``.
    Any Lean error in the original makes the extraction fail.
    """
    source = Path(path).resolve()
    if not source.is_file():
        raise ExtractionError(f"source file not found: {source}")
    data = source.read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ExtractionError(f"source file is not UTF-8: {source}") from exc
    with tempfile.TemporaryDirectory(prefix="equireduce_cspr_") as temp:
        output = Path(temp) / "extraction.json"
        driver = Path(temp) / source.name
        driver.write_text(build_driver(text, output), encoding="utf-8")
        command = (*config.command, str(driver))
        try:
            completed = subprocess.run(
                command,
                cwd=Path(config.project_dir).resolve(),
                capture_output=True,
                text=True,
                timeout=config.timeout_seconds,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            raise ExtractionError(
                f"Lean extraction timed out after {config.timeout_seconds} s: {source}"
            ) from exc
        except OSError as exc:
            raise ExtractionError(f"cannot run {command[0]!r}: {exc}") from exc
        log = completed.stdout + completed.stderr
        if completed.returncode != 0:
            raise ExtractionError(
                f"Lean failed on {source.name} (exit {completed.returncode}):\n"
                + _clip(log)
            )
        if not output.is_file():
            raise ExtractionError(
                f"no extraction output from Lean for {source.name}:\n" + _clip(log)
            )
        try:
            document = json.loads(output.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise ExtractionError(f"extraction output is not JSON: {exc}") from exc
    return parse_extraction(
        document,
        source_path=source,
        source_sha256=hashlib.sha256(data).hexdigest(),
    )
