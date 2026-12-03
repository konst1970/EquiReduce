"""Import selection, generation, and artifact replay without compiler mocks."""

import hashlib
from dataclasses import replace

import pytest
import sympy as sp

from equireduce import (
    ArtifactError,
    LeanConfig,
    System,
    export_artifact,
    generate_lean,
    load_artifact,
    reduce_system,
    verify_with_lean,
)
from equireduce.result import FormalCheck, ProofStatus


@pytest.fixture
def result():
    x, y = sp.symbols("x y", real=True)
    return reduce_system(System.algebraic((y - x, x + y - 1), (x, y)), candidates=(y,))


@pytest.mark.parametrize(
    "imports",
    [
        "Mathlib",
        b"Mathlib",
        42,
        (None,),
        ("",),
        (".Mathlib",),
        ("Mathlib.",),
        ("Mathlib..Tactic",),
        ("1Mathlib",),
        ("Mathlib/Tactic",),
        ("Mathlib Tactic",),
        ("Mathlib; axiom bad : False",),
        ("Mathlib\naxiom bad : False",),
    ],
)
def test_malformed_imports_are_rejected(imports, result):
    with pytest.raises(ValueError, match="imports"):
        LeanConfig("unused", imports=imports)
    with pytest.raises(ValueError, match="imports"):
        generate_lean(result.source, result.certificate, imports=imports)
    with pytest.raises(ValueError, match="imports"):
        verify_with_lean(
            result.source, result.certificate, config=None, imports=imports
        )


def test_imports_preserve_order_and_take_an_immutable_snapshot(result):
    imports = ["Mathlib.Tactic.Ring", "Mathlib", "Mathlib.Tactic.Ring"]
    config = LeanConfig("unused", imports=imports)
    imports[0] = "Changed.Module"
    assert config.imports == ("Mathlib.Tactic.Ring", "Mathlib")
    source = generate_lean(result.source, result.certificate, config=config)
    assert [line for line in source.splitlines() if line.startswith("import ")] == [
        "import Mathlib.Tactic.Ring",
        "import Mathlib",
    ]


def test_explicit_imports_override_the_config(result):
    config = LeanConfig("unused", imports=("Other.Module",))
    source = generate_lean(
        result.source, result.certificate, config=config, imports=("Mathlib",)
    )
    assert [line for line in source.splitlines() if line.startswith("import ")] == [
        "import Mathlib"
    ]


def test_empty_imports_remove_the_configured_imports(result):
    config = LeanConfig("unused", imports=("Mathlib",))
    source = generate_lean(result.source, result.certificate, config=config, imports=())
    assert not any(line.startswith("import ") for line in source.splitlines())


@pytest.mark.parametrize("use_config", [False, True])
def test_verification_uses_the_selected_imports_before_tool_discovery(
    result, use_config
):
    config = LeanConfig("unused", command=("no-such-lean",), imports=("Mathlib",))
    checked = verify_with_lean(
        result.source,
        result.certificate,
        config=config if use_config else None,
        theorem_name="RHMap.custom",
        imports=None if use_config else ("Mathlib",),
    )
    assert checked.status.value == "unavailable"
    assert checked.source == generate_lean(
        result.source,
        result.certificate,
        theorem_name="RHMap.custom",
        imports=("Mathlib",),
    )


def test_generate_mode_and_artifact_roundtrip_use_config_imports(result, tmp_path):
    config = LeanConfig("unused", imports=("Mathlib",))
    generated = reduce_system(
        result.source,
        candidates=tuple(result.reconstruction),
        proof="generate",
        lean=config,
    )
    assert generated.formal_check.status.value == "generated"
    assert generated.formal_check.source.startswith("import Mathlib\nset_option ")
    path = export_artifact(generated, tmp_path / "bundle")
    restored = load_artifact(path)
    assert restored.formal_check.source == generated.formal_check.source
    assert restored.formal_check.origin == "recorded"


@pytest.mark.parametrize("tamper", [False, True])
def test_named_custom_import_artifact_replays_the_complete_source(
    result, tmp_path, tamper
):
    source = generate_lean(
        result.source,
        result.certificate,
        theorem_name="RHMap.custom",
        imports=("Mathlib",),
    )
    if tamper:
        assert "(-1 : ℝ)" in source
        source = source.replace("(-1 : ℝ)", "(-2 : ℝ)", 1)
    generated = replace(
        result,
        formal_check=FormalCheck(
            ProofStatus.GENERATED,
            source=source,
            source_sha256=hashlib.sha256(source.encode()).hexdigest(),
        ),
    )
    path = export_artifact(generated, tmp_path / "artifact.json")
    if tamper:
        with pytest.raises(ArtifactError, match="stored proof does not match"):
            load_artifact(path)
    else:
        assert load_artifact(path).formal_check.source == source
