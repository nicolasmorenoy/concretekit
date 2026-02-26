import subprocess, sys, os

root = r"C:/Users/ntban/OneDrive/Programación/personal_libraries/concretekit"
os.chdir(root)

print("=" * 60)
print("COMMAND 1: python -m pytest tests/ --tb=short -q")
print("=" * 60)
r1 = subprocess.run(
    [sys.executable, "-m", "pytest", "tests/", "--tb=short", "-q"],
    capture_output=True, text=True, cwd=root
)
print("STDOUT:")
print(r1.stdout)
print("STDERR:")
print(r1.stderr)
print("Return code:", r1.returncode)

print()
print("=" * 60)
import_cmd = (
    "from concretekit._units import ureg; "
    "from concretekit.core.rebar import RebarGroup, BarTable; "
    "from concretekit.core.demands import SectionDemand, DemandEnvelope; "
    "from concretekit.core.geometry.section import CrossSection; "
    "from concretekit.core.element import Element; "
    "from concretekit.codes.base import CodeBase; "
    "print('all imports OK')"
)
print("COMMAND 2: python -c \"<import chain>\"")
print("=" * 60)
r2 = subprocess.run(
    [sys.executable, "-c", import_cmd],
    capture_output=True, text=True, cwd=root
)
print("STDOUT:")
print(r2.stdout)
print("STDERR:")
print(r2.stderr)
print("Return code:", r2.returncode)
