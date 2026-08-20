# Sanctions Ownership Applicability Oracle

A bounded GenLayer public-evidence oracle for manual risk routing when a named organization exactly matches a sealed OFAC list version or a fully evidenced organization-only ownership path reaches a sealed basis-point threshold.

## Status

Implementation in progress. No contract is deployed yet; this repository contains no on-chain evidence or legal determination.

## Safety boundary

This contract is not legal advice, KYC, sanctions screening, or universal clearance. It does not infer fuzzy matches, control by influence, hidden beneficial ownership, or natural-person ownership. Downstream systems must route `DIRECT_MATCH` and `OWNERSHIP_RULE_MATCH` to human review, and must not seize funds or automatically deny service from this signal alone.

## Why GenLayer

The decision depends on public sanctions-list, rule, and corporate-record evidence that may require structured extraction. Validators independently retrieve and validate the same bounded evidence before a versioned, consequential risk signal is stored. A deterministic backend is preferable when a signed authoritative API already supplies the exact answer.

## Results

`DIRECT_MATCH`, `OWNERSHIP_RULE_MATCH`, `NO_PUBLIC_MATCH`, `MORE_EVIDENCE_REQUIRED`, and `UNRESOLVED` are closed results. `NO_PUBLIC_MATCH` is limited to the sealed public sources and is never a statement of universal clearance.

## Contract interface

The primary integration view is `read_risk_signal(case_id)`. A procurement workflow, compliance queue, or another contract can read the result, regime version, aggregate bps, identity status, and revision, then require human review for every non-clear result.

The complete state model, consensus payload, validation requirements, and test matrix are in [docs/specification.md](docs/specification.md).

Writes create/seal/activate/supersede a regime, register a digest-bound source, open and assess a case, and challenge/resolve one newer revision. `get_regime`, `get_case`, and `get_assessment` provide audit views alongside `read_risk_signal`.

## Consensus binding

The leader and each validator refetch the identical registered source set. The validator exact-compares the closed assessment payload: case and target identity, direct-match flag, listed-owner ID, every ordered ownership edge/share, completeness flag, and schema. The stored result and threshold comparison are deterministic integer-only derivations; no confidence score or legal explanation is stored.

| Consequential field | Binding | Differential coverage |
| --- | --- | --- |
| List/rule/source versions | SHA-256 exact match before assessment | source drift |
| Target identity and direct match | exact payload values | similar-name/different-identity |
| Ownership path and bps | exact ordered edges; integer derivation | 4,999/5,000 bps and two-edge path |
| Completeness and result | exact payload; fail-closed derivation | incomplete/unresolved cases |
| Case revision | deterministic transition | stale challenge and replay checks |

## Tests

```powershell
$env:PYTHONUTF8='1'
$env:GENVM_VERSION='v0.3.0-rc7'
.\.venv\Scripts\genvm-lint.exe check contracts\sanctions_ownership_applicability_oracle.py
.\.venv\Scripts\genvm-lint.exe schema contracts\sanctions_ownership_applicability_oracle.py
.\.venv\Scripts\genvm-lint.exe typecheck contracts\sanctions_ownership_applicability_oracle.py
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests\test_sanctions_ownership_applicability_oracle.py
```

## Repository layout

```text
contracts/sanctions_ownership_applicability_oracle.py
tests/test_sanctions_ownership_applicability_oracle.py
samples/direct-match.json
samples/similar-name-no-identity-match.json
docs/specification.md
```

## Limitations

One regime and one sealed official authority origin are supported per deployment. Each case uses two to four owner-registered, digest-bound public records. Ownership depth is at most two organization-to-organization edges. Source changes, incompleteness, disagreement, and external failures intentionally fail closed.
