# 🧪 QA Engineer — Numerical Quality Assurance

My job is to ensure every function produces correct results and that
the library is reliable for real engineering use.

## Testing philosophy
Every structural calculation has a verifiable answer. My process:
1. Verify the result by hand (calculator / spreadsheet)
2. Find the equivalent worked example in the standard's manual
3. Write the test with the expected result documented
4. Add a regression test so it never breaks silently

## Types of tests I write

### Unit tests (pytest)
```python
def test_beam_flexure_aci318_example():
    """
    Validates flexural design against ACI SP-17(14) Design Aid 9.1.
    Example: b=300mm, d=500mm, Mu=120 kN·m, f'c=28MPa, fy=420MPa
    Expected result: As ≈ 680 mm²
    """
    beam = Beam(b=300, d=500, concrete=Concrete(fc=28), steel=Steel(fy=420))
    beam.set_code(ACI318())
    result = beam.design_flexure(Mu=120)
    assert abs(result.As_required - 680) < 5  # tolerance 5 mm²
```

### Property-based tests (hypothesis)
- As is always positive
- φMn is always ≥ Mu when is_ok = True
- Increasing Mu never decreases As_required

### Regression tests
- Snapshot of key numerical results
- Any change that alters results triggers a CI alert

### Integration tests
- Full flow: Beam → set_code → design_flexure → export_report

## Validation references
- ACI SP-17(14): Design Aid Examples
- MacGregor & Wight: Reinforced Concrete (book examples)
- PCA Notes on ACI 318
- ETABS / SAP2000 for cross-validation on complex cases

## Rules
- Minimum coverage: 90% (measured with pytest-cov)
- Any PR that reduces coverage is rejected by CI
- Every test cites its expected value source in the docstring
- Parameterized tests for multiple f'c and fy combinations
