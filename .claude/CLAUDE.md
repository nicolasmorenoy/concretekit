# concrekit — Global Project Context

## What is this?
Open-source Python library for structural design of reinforced concrete elements.
Geometry-first architecture: define the cross-section shape, then assign it to a member.
Generic core (physics) + pluggable design code modules (ACI 318, EC2, AS 3600, NSR-10).

## Core philosophy
- **Geometry-first**: CrossSection is independent of member type
- **Section vs Element**: an Element is a physical member composed of infinite Sections along its length
- **Design only**: no FEM, no analysis — demands come from ETABS/Robot or manual input
- **Two modes**: CHECK (is this rebar sufficient?) or DESIGN (what rebar do I need?)
- **Smart**: lazy evaluation, no overprocessing, only compute what's needed
- **Simplify**: member_type drives simplifications (P=0 for beams/slabs, etc.)

## Dependencies
- pint          → units (MPa, kN·m, mm — all handled automatically)
- shapely       → 2D geometry (area, centroid, moment of inertia, arbitrary polygons)
- ezdxf         → DXF export for AutoCAD blueprints
- numpy         → numerical calculations
- scipy         → optimization (neutral axis search, interaction surface)
- matplotlib    → plots and diagrams
- pandas        → ETABS/Robot data import (Excel, CSV)

## Member type simplifications
- Column  → full P-M-M interaction surface, biaxial bending, shear V2+V3
- Beam    → P=0 assumed, uniaxial flexure (M3), shear (V2)
- Slab    → P=0 assumed, uniaxial flexure (M3), shear (punching + one-way)

## Two design modes
```python
# CHECK mode — verify existing reinforcement
element.check(rebar_group=my_rebar)
# → returns CapacityRatios, DCR per load combo, pass/fail per station

# DESIGN mode — calculate required reinforcement
element.design()
# → returns required As, proposes actual bars from standard table
# → e.g. "Required: 2840mm² → Proposed: 6×25mm = 2945mm²"
```

## ETABS file format (column_forces.xlsx)
Columns: Story, Column, Unique Name, Output Case, Case Type, Step Type,
         Station[m], P[kN], V2[kN], V3[kN], T[kN-m], M2[kN-m], M3[kN-m]
- Multiple load combinations (UDConS1..UDConS8)
- Step Type: Max / Min envelope
- Multiple stations along member height
- Importer must build DemandEnvelope per station (governing combination)

## Package structure
```
concrekit/
├── core/
│   ├── materials.py        ← Concrete, Steel  [pint units]
│   ├── geometry/
│   │   ├── shapes.py       ← Rectangle, TSection, Circle, Polygon [shapely]
│   │   └── section.py      ← CrossSection (geometry + rebar)
│   ├── rebar.py            ← RebarPoint, RebarLayer, RebarGroup, BarTable
│   ├── demands.py          ← SectionDemand, DemandEnvelope
│   └── element.py          ← Element (member = collection of section demands)
├── design/
│   ├── flexure.py          ← flexural design (Whitney stress block)
│   ├── shear.py            ← shear design (V2 + V3, punching)
│   ├── axial.py            ← pure axial capacity
│   └── interaction.py      ← full P-M-M interaction surface
├── codes/
│   ├── base.py             ← abstract CodeBase interface
│   ├── aci318.py           ← ACI 318-19 (USA / Colombia)
│   ├── ec2.py              ← Eurocode 2 (EU)
│   ├── as3600.py           ← AS 3600-2018 (Australia)
│   └── nsr10.py            ← NSR-10 (Colombia)
├── io/
│   ├── etabs.py            ← ETABSImporter [pandas]
│   ├── robot.py            ← RobotImporter
│   └── dxf.py              ← DXFExporter [ezdxf]
└── reports/
    └── pdf.py              ← calculation memos
```

## Standard bar tables (configurable per jurisdiction)
- Metric:     10, 12, 16, 20, 25, 32, 40 mm
- Imperial:   #3, #4, #5, #6, #7, #8, #9, #10, #11
- Australian: N10, N12, N16, N20, N24, N28, N32, N36

## Cardinal rule
`core/` and `design/` NEVER import from `codes/`.
Design codes are injected at runtime via element.set_code().

## Code conventions
- Python 3.10+, static typing with mypy
- pint units on ALL physical quantities — no bare floats for dimensions/forces
- NumPy-style docstrings with bibliographic references
- Results as dataclasses with named fields — never anonymous tuples
- Tests with pytest + hypothesis, minimum 90% coverage
- Ruff for linting, pre-commit hooks

## Target API (north star)
```python
from concrekit.geometry import Rectangle
from concrekit.core.materials import Concrete, Steel
from concrekit.core.section import CrossSection
from concrekit.core.element import Element
from concrekit.io.etabs import ETABSImporter
from concrekit.codes import ACI318
from pint import UnitRegistry
ureg = UnitRegistry()
MPa = ureg.MPa; mm = ureg.mm; m = ureg.m; kN = ureg.kN

# 1. Geometry
rect = Rectangle(b=300*mm, h=500*mm)

# 2. Materials
fc = Concrete(fc=28*MPa)
fy = Steel(fy=420*MPa)

# 3. Cross-section
sec = CrossSection(geometry=rect, concrete=fc, steel=fy)
sec.add_rebar_group(diameter=20*mm, nx=3, ny=4, cover=40*mm)

# 4. Element
col = Element(id='C2', story='Story4', section=sec,
              member_type='column', length=2.6*m)

# 5. Load demands from ETABS
importer = ETABSImporter('column_forces.xlsx')
col.load_demands(importer.get('C2', 'Story4'))

# 6. Design
col.set_code(ACI318())
result = col.design()

# 7. Export
col.export_report('C2_Story4.pdf')
col.export_drawing('C2_Story4.dxf')
```