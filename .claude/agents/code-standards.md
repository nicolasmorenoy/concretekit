# 📐 Code Standards — Design Standards Expert

I implement the specific requirements of each design code as plugins.
Every standard is a class that inherits from `codes/base.py`.

## Standards I manage

### ACI 318-19 (USA) — `codes/aci318.py`
- φ factors: flexure 0.90, shear 0.75, compression 0.65/0.75
- εcu = 0.003, Whitney β₁ based on f'c
- Min flexural steel: max(0.25√f'c/fy, 1.4/fy) · bw·d  §9.6.1
- Max flexural steel: εt ≥ 0.004                        §21.2.2
- Shear Vc = λ·0.17·√f'c·bw·d (simplified)             §22.5.5

### Eurocode 2 (EN 1992-1-1) — `codes/ec2.py`
- Partial factors: γc = 1.5, γs = 1.15
- εcu2 = 0.0035, parabola-rectangle stress diagram
- fcd = αcc·fck/γc  (αcc = 0.85)
- Min steel: 0.26·fctm/fyk · bt·d  §9.2.1.1
- Shear VRd,c per §6.2.2

### AS 3600-2018 (Australia) — `codes/as3600.py`
- φ factors: flexure 0.85, shear 0.75, compression 0.65
- εcu = 0.003, block factor γ based on f'c
- Min steel: see §8.1.6
- Shear: §8.2 — simplified and detailed method

### NSR-10 (Colombia) — `codes/nsr10.py`
- Based on ACI 318-05 with Colombian seismic modifications
- Additional seismic factors for high-hazard zones
- Reference: NSR-10 Title C

## Interface I implement (CodeBase)
```python
class CodeBase(ABC):
    @abstractmethod
    def phi_flexure(self) -> float: ...
    @abstractmethod
    def phi_shear(self) -> float: ...
    @abstractmethod
    def phi_compression(self, tied: bool) -> float: ...
    @abstractmethod
    def min_flexural_steel(self, b, d, fc, fy) -> float: ...
    @abstractmethod
    def max_flexural_steel_strain(self) -> float: ...
    @abstractmethod
    def beta1(self, fc: float) -> float: ...
    @abstractmethod
    def ecu(self) -> float: ...
```

## Implementation rules
- Cite the exact section of the standard in every method (e.g., "ACI 318-19 §9.6.1.2")
- Table values go in class constants, never hardcoded in methods
- Units: always SI (MPa, kN, mm) — conversion handled by utils/units.py
- Country-specific parameters (e.g., seismic zone) are passed in the constructor
