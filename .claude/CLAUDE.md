# concrekit — Global Project Context

## What is this?
Open-source Python library for structural design of reinforced concrete elements.
Generic architecture (core) + code plugins (codes): ACI 318, EC2, AS 3600, NSR-10.

## Package structure
```
concrekit/
├── core/          ← pure physics, standard-independent
│   ├── materials.py
│   ├── sections.py
│   └── elements/
│       ├── beam.py
│       ├── column.py
│       └── foundation.py
├── codes/         ← Strategy pattern: one class per standard
│   ├── base.py    ← abstract class CodeBase
│   ├── aci318.py
│   ├── ec2.py
│   ├── as3600.py
│   └── nsr10.py
└── utils/
    ├── units.py
    └── diagrams.py
```

## Code conventions
- Python 3.10+, static typing with mypy
- SI units by default (MPa, kN·m, mm)
- NumPy-style docstrings with bibliographic references
- Tests with pytest, minimum 90% coverage
- Ruff for linting, pre-commit hooks

## Cardinal rule
`core/` NEVER imports from `codes/`. Design codes are injected at runtime.

## Current project status
- Phase: 1 — Initialization
- Next milestone: core/materials.py + core/sections.py + codes/base.py with tests passing
