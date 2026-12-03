# Development, packaging, and releases

## Current status

The directory contains the `src/equireduce` package, tests, packaging, and a
Lean environment. The checkout, runtime API, and distribution metadata use
version `0.1.1`. Use `pip install -e '.[dev,docs]'` to work on this checkout,
or install a wheel built from it. The [validation record](progress.md) identifies
the locally tested source and environment.

## Python package

- Python 3.11+; import name `equireduce`.
- `src` layout; metadata and tool configuration in `pyproject.toml`.
- PEP 517/518/621; initial build backend `setuptools`.
- Required core dependency: `sympy>=1.14,<2`; each supported range must be
  tested, starting with SymPy 1.14.0.
- Extras: `dev` for pytest, Hypothesis, Ruff, mypy, build, and twine;
  `docs` for Sphinx and MyST. Lean is not installed through an extra.
- Public API annotations, `py.typed`, and NumPy-style Python docstrings.
- Identifiers, docstrings, comments, messages, and project documentation are
  written in English. Sphinx uses the English locale.

Before 1.0, incompatible API changes are recorded in `CHANGELOG.md` and the
minor version. Certificate formats have separate schema versions.
The Sphinx release value is read from the package version; a regression test
checks that the runtime version agrees with `pyproject.toml`.

## Style and change structure

Ruff rules: `E`, `F`, `I`, `UP`, `B`, `SIM`, with line length 88;
format using `ruff format`. Public mathematical types use immutable
dataclasses, tuples, and immutable SymPy matrices. Broad `except Exception`
without diagnostics and hidden approximation are forbidden in the mathematical
pipeline.

Every new transformation includes a theorem statement, validity conditions,
an example, a counterexample violating the conditions, a certificate, and
appropriate tests. Default logging does not print large expressions;
diagnostics are available through structured results and an explicit verbosity
level.

## Developer environment

Workflow from the EquiReduce root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -e '.[dev,docs]'
.venv/bin/python -m ruff check src tests examples docs/conf.py
.venv/bin/python -m ruff format --check src tests examples docs/conf.py
.venv/bin/python -m mypy src/equireduce
.venv/bin/python -m pytest -m 'not lean'
.venv/bin/python -m sphinx -n -W --keep-going -b html docs docs/_build/html
```

Sphinx autodoc imports the local package for the API reference.
Installing `.[docs]` includes the core and SymPy; Lean is not required for
documentation. `docs/requirements.txt` contains only Sphinx and MyST.

The standalone repository is [konst1970/EquiReduce](https://github.com/konst1970/EquiReduce).
Its `.github/workflows/ci.yml` runs on pushes and pull requests, with Python
3.11/3.13 checks and a separate pinned Lean job. CI prepares the complete
`Mathlib` import cache, including the umbrella-import regression tests.
Dnipro adapter tests are optional integrations: without a parent Dnipro checkout,
those tests explicitly skip; the independent mathematical tests still run.
Hosted results are recorded by the repository Actions runs.

HTML supports formulas through MathJax; the default Sphinx configuration
loads it from a CDN when viewing pages. Offline publication requires a local
copy of MathJax with a pinned version. This does not affect building the
textual HTML documentation itself.

## Lean environment

The separate `lean/` directory contains `lean-toolchain`, `lakefile.toml`,
and `lake-manifest.json`. The initial toolchain and Mathlib revision are
specified in the [backend specification](lean.md).

Prepare the pinned Lean 4.36.0 environment:

```bash
cd lean
MATHLIB_NO_CACHE_ON_UPDATE=1 lake update
lake exe cache get Mathlib
cd ..
EQUIREDUCE_REQUIRE_LEAN=1 .venv/bin/python -m pytest -m lean
```

The initial dependency and cache downloads require network access. The full
formal suite includes `imports=("Mathlib",)`, so its setup needs the umbrella
module and its dependencies. A narrower application can prepare only the
modules it imports.
The library does not install dependencies during ordinary reduction.
To run the selected compatibility regressions against another existing
project, follow [the external-project test instructions](testing.md).

## License and code provenance

EquiReduce is distributed under the
[MIT License](https://github.com/konst1970/EquiReduce/blob/main/LICENSE), selected
by the project owner. Code and example origins are recorded in `PROVENANCE.md`.
The license text is included in source and wheel distributions; `pyproject.toml`
declares the SPDX expression `MIT` using PEP 639 metadata.
Preserve SymPy, Lean, Mathlib, and transitive component licenses according to
their terms. Dependency source is not copied into the package unnecessarily;
`.lake` is not published.

The repository address is https://github.com/konst1970/EquiReduce.
Publishing a distribution is a separate release operation. The MIT source
license is already assigned.

## Packaging and release

After meeting the [readiness criteria](testing.md):

```bash
.venv/bin/python -m build
.venv/bin/python -m twine check dist/*
```

Install the wheel in a clean environment without a Dnipro checkout, editor
paths, or Lean. Check import, ordinary algebraic reduction, and a clear failure
when formal verification is requested without Lean.

For version `0.1.1`, use separate environments for each distribution:

```bash
python3 -m venv /tmp/equireduce-wheel-check
/tmp/equireduce-wheel-check/bin/python -m pip install dist/equireduce-0.1.1-py3-none-any.whl
/tmp/equireduce-wheel-check/bin/python -I -c "import equireduce; print(equireduce.__version__)"

python3 -m venv /tmp/equireduce-sdist-check
/tmp/equireduce-sdist-check/bin/python -m pip install dist/equireduce-0.1.1.tar.gz
/tmp/equireduce-sdist-check/bin/python -I -c "import equireduce; print(equireduce.__version__)"
```

Choose fresh environment directories for each check. `-I` prevents the current
checkout and `PYTHONPATH` from supplying the imported package. Compare
`equireduce.__version__` with `importlib.metadata.version("equireduce")`, and
exercise configured imports, named Lean generation, DAE export, and artifact
round trips. The [latest validation](progress.md) also includes actual Lean
verification through an installed wheel.

The package contains Python code, `py.typed`, a license, and required formal
backend templates. Test results, local caches, virtual environments, and large
benchmark artifacts are excluded from the wheel.

Publication to PyPI, GitHub Releases, or another service is a separate action
after preparing a verified release. This documentation does not perform it.
