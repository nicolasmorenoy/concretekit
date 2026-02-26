# 🏗️ concrekit

> **Reinforced concrete structural design, for everyone.**

[![PyPI version](https://badge.fury.io/py/concrekit.svg)](https://badge.fury.io/py/concrekit)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Tests](https://github.com/your-username/concrekit/actions/workflows/ci.yml/badge.svg)](https://github.com/your-username/concrekit/actions)
[![Coverage](https://img.shields.io/codecov/c/github/your-username/concrekit)](https://codecov.io/gh/your-username/concrekit)

`concrekit` is an open-source Python library for the structural design of reinforced concrete elements. It provides a **generic, code-agnostic core** (physics, mechanics) and **pluggable design code modules** (ACI 318, Eurocode 2, AS 3600, NSR-10), so you can switch between international standards with a single line of code.

---

## ✨ Features

- 🧱 **Elements**: Beams (flexure, shear, torsion), Columns (axial, buckling, P-M interaction), Foundations (spread footings, piles)
- 📐 **Design Codes**: ACI 318-19 (USA), Eurocode 2 (EU/CO), AS 3600-2018 (AU), NSR-10 (CO)
- 🔄 **Units**: SI by default (MPa, kN·m, mm) with built-in converters
- 📊 **Diagrams**: P-M interaction diagrams, moment-curvature plots
- 📄 **Reports**: Exportable calculation memos (PDF)
- ✅ **Validated**: All calculations verified against code examples

---

## 🚀 Quick Start

```bash
pip install concrekit
```

```python
from concrekit import Beam, Concrete, Steel
from concrekit.codes import ACI318

# Define materials
fc = Concrete(fc=28, units='MPa')   # f'c = 28 MPa
fy = Steel(fy=420, units='MPa')     # fy = 420 MPa

# Create beam and assign design code
beam = Beam(b=300, d=500, units='mm', concrete=fc, steel=fy)
beam.set_code(ACI318(year=2019))

# Flexural design
result = beam.design_flexure(Mu=120)  # Mu in kN·m
print(result.As_required)             # Required steel area [mm²]
print(result.is_ok)                   # True / False
result.export_report('beam_B1.pdf')   # Calculation memo
```

Switch to Eurocode 2 with one line:

```python
from concrekit.codes import EC2
beam.set_code(EC2())
result = beam.design_flexure(Mu=120)
```

---

## 📦 Supported Elements

| Element | Flexure | Shear | Torsion | Axial | Buckling | Punching |
|---------|:-------:|:-----:|:-------:|:-----:|:--------:|:--------:|
| Beam | ✅ | ✅ | ✅ | — | — | — |
| Column | ✅ | ✅ | — | ✅ | ✅ | — |
| Spread Footing | ✅ | — | — | ✅ | — | ✅ |
| Pile Foundation | ✅ | — | — | ✅ | ✅ | — |

## 🌍 Supported Design Codes

| Code | Jurisdiction | Status |
|------|-------------|--------|
| ACI 318-19 | USA | ✅ v0.1 |
| Eurocode 2 (EN 1992-1-1) | EU / Colombia (partial) | ✅ v0.1 |
| AS 3600-2018 | Australia | 🔄 v0.2 |
| NSR-10 | Colombia | 🔄 v0.2 |

---

## 🏛️ Architecture

```
concrekit/
├── core/          ← Pure mechanics, no code-specific logic
│   ├── materials.py
│   ├── sections.py
│   └── elements/
│       ├── beam.py
│       ├── column.py
│       └── foundation.py
├── codes/         ← Strategy pattern: one class per standard
│   ├── base.py    ← Abstract CodeBase interface
│   ├── aci318.py
│   ├── ec2.py
│   ├── as3600.py
│   └── nsr10.py
└── utils/
    ├── units.py
    └── diagrams.py
```

The **cardinal rule**: `core/` never imports from `codes/`. Design codes are injected at runtime.

---

## 🤝 Contributing

Contributions are very welcome! Whether it's:
- 🐛 Bug reports
- 🌍 New design codes (IS 456, NTC, etc.)
- 📐 New elements (walls, slabs, stairs)
- 📚 More examples and documentation

Please read [CONTRIBUTING.md](CONTRIBUTING.md) and open an issue or PR.

---

## 📄 License

MIT License — free for academic, commercial, and personal use.

---

> Made with ❤️ for the structural engineering community.
> `pip install concrekit`
