# Sanctions Ownership Applicability Oracle

A bounded GenLayer public-evidence oracle for manual risk routing when a named organization exactly matches a sealed OFAC list version or a fully evidenced organization-only ownership path reaches a sealed basis-point threshold.

## Status

Deployed and tested on GenLayer Studionet (chain ID 61999). The deployment is a technical evidence instance, not a legal determination or universal sanctions clearance.

## Live deployment evidence

- Contract: [0x3F9AA35A87F554863BC59dCBA3B3fd7369b7a0C3](https://explorer-studio.genlayer.com/address/0x3F9AA35A87F554863BC59dCBA3B3fd7369b7a0C3)
- Deploy transaction: [FINALIZED](https://explorer-studio.genlayer.com/tx/0xa1d124398ca3944ecdcd28c8ddb0a84e7d5f378929e1c1331bf32f0cc0b2193a)
- Regime creation: [FINALIZED](https://explorer-studio.genlayer.com/tx/0xb8cad321672b4c630379acaa8a17c4c6269f01bcf70851700f09e491495edb4d)
- Source registration: [FINALIZED](https://explorer-studio.genlayer.com/tx/0xff3a94ff99470f87ef71a20c3895aa3a472f6f57a1272e9b61b8ae7bbaac7ba1)
- Seal and activation: [FINALIZED](https://explorer-studio.genlayer.com/tx/0x5e151263290f21f327bfc41c15cabdda83ae3284348c9ac5cead4d1011069619), [FINALIZED](https://explorer-studio.genlayer.com/tx/0x941db339823b19093274a0aa3fc9b5409d9397c0a953af87842d8615eaabad31)
- Successful regime/source lifecycle calls above were verified as `SUCCESS` in the public Explorer; the separate assessment attempts were not used as evidence because their UI-entered case identifiers were malformed and the calls correctly rolled back.
- Negative transition: [FINALIZED revert/error transaction](https://explorer-studio.genlayer.com/tx/0xdc66cdef64721e05495e8c6e81bd4903fc922717cb9a2e87e5fe04835bb9d67e3); attempting `seal_regime("demo-regime-1")` after activation was rejected.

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
samples/studionet-demo.json
docs/specification.md
```

## Limitations

One regime and one sealed official authority origin are supported per deployment. Each case uses two to four owner-registered, digest-bound public records. Ownership depth is at most two organization-to-organization edges. Source changes, incompleteness, disagreement, and external failures intentionally fail closed.
