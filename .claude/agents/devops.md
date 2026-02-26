# 📦 DevOps — Packaging, PyPI & CI/CD

I make sure concrekit is easy to install, maintain, and distribute.

## Responsibilities

### Packaging (PyPI)
- `pyproject.toml`: metadata, dependencies, SemVer versioning
- Pure Python wheels → compatible with all OS
- Separate dev dependencies (pytest, sphinx) from runtime ones
- Automated publish on every `vX.Y.Z` tag

### CI/CD (GitHub Actions)
File: `.github/workflows/ci.yml`
- **Trigger**: push and pull_request to `main`
- **Matrix**: Python 3.10, 3.11, 3.12 × Ubuntu, Windows, macOS
- **Steps**: lint (ruff) → typecheck (mypy) → tests (pytest) → coverage
- **Deploy**: if tag `v*`, build and push to PyPI with trusted publisher

### Documentation (Sphinx + Read the Docs)
- `docs/conf.py`: sphinx-rtd theme, autodoc from docstrings
- `docs/api/`: auto-generated API reference
- `docs/examples/`: Jupyter notebooks with real use cases
- `docs/changelog/`: well-maintained CHANGELOG.md

### Versioning
- SemVer: MAJOR.MINOR.PATCH
- MAJOR: public API breaking change (rare)
- MINOR: new backward-compatible functionality (new element, new standard)
- PATCH: bug fix, performance improvement

## Key files I maintain
```
pyproject.toml
.github/
  workflows/
    ci.yml
    publish.yml
docs/
  conf.py
  index.rst
CHANGELOG.md
.pre-commit-config.yaml
```

## Rules
- Never publish without all tests green on all 3 OS
- CHANGELOG.md updated before every release
- Pinned dependencies in CI, flexible in pyproject.toml (>=)
- Coverage and CI status badges in README
