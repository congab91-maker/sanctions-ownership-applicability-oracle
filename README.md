# Sanctions Ownership Applicability Oracle

A bounded GenLayer public-evidence oracle that turns a sealed sanctions list, rule snapshot, and organization-registry evidence into a versioned manual-review signal.

## Live deployment

- Network: GenLayer Studionet (chain ID `61999`)
- Contract: [`0xC101b7294b722367b6359F97f4539fa0341d074B`](https://explorer-studio.genlayer.com/address/0xC101b7294b722367b6359F97f4539fa0341d074B)
- Deployer: `0xeF5D2119416A2f5afa35dCFA209766EFC1BE5902`
- Deploy transaction: [`0xdc0b226279b54b14ecd64b5a6625237b804f80187119c8afa53048fb7b9ad7b3`](https://explorer-studio.genlayer.com/tx/0xdc0b226279b54b14ecd64b5a6625237b804f80187119c8afa53048fb7b9ad7b3) — `FINALIZED`, `SUCCESS`, 3 agree / 2 idle, consensus `Accepted`
- Deployed-code SHA-256: `B561ECBDBB351FCD6E810AA8DEC98DCB74F18D943818DD9FB855C50DACFA165B`

The exact demo inputs are committed in [`samples/studionet-demo.json`](samples/studionet-demo.json).

| Scenario | Public evidence | Validator agreement | Verified execution/result |
| --- | --- | --- | --- |
| Create `demo-regime-3` | [`0x809d…c9f0`](https://explorer-studio.genlayer.com/tx/0x809d2e07cdd9a087ad0937da9e2942f4308eeb7204aa09f60fe3b61d9acfc9f0) | 4 agree / 1 idle; Accepted | `FINALIZED`, `SUCCESS` |
| Register LIST source | [`0xd3c8…56e9`](https://explorer-studio.genlayer.com/tx/0xd3c8837fe27b6d1ee4b461f0dc90a906b02fd60e14a433d16a4a687f279756e9) | 3 agree / 2 idle; Accepted | `FINALIZED`, `SUCCESS` |
| Register RULE source | [`0xa2a4…7e02`](https://explorer-studio.genlayer.com/tx/0xa2a40ee53343c5635e8e4eafa5e92eee36d1821392bd559a19939686d2947e02) | 3 agree / 2 idle; Accepted | `FINALIZED`, `SUCCESS` |
| Register REGISTRY source | [`0xbff4…fd6`](https://explorer-studio.genlayer.com/tx/0xbff487a45102e336289d98495ebfe37cfbb2bc408428d09be058c94b07a41fd6) | 3 agree / 2 idle; Accepted | `FINALIZED`, `SUCCESS` |
| Seal regime | [`0xd1b8…c227`](https://explorer-studio.genlayer.com/tx/0xd1b895dcf19ca1ad4d607db2f296b3da284fc8f685e532a2c4c47df6ef82c227) | 3 agree / 2 idle; Accepted | `FINALIZED`, `SUCCESS` |
| Activate regime | [`0xdfe8…94d7`](https://explorer-studio.genlayer.com/tx/0xdfe8c95ad696e462987b7f142f943ebf1c5540e6135674ba62343d79a0f094d7) | 3 agree / 2 idle; Accepted | `FINALIZED`, `SUCCESS` |
| Open `case-demo-3` | [`0xac07…e024`](https://explorer-studio.genlayer.com/tx/0xac07df741818fc103e5f349fc88949f02ab6792ff702e1f238b2d24a0644e024) | 3 agree / 2 idle; Accepted | `FINALIZED`, `SUCCESS` |
| Assess with public-source retrieval and LLM extraction | [`0x5de5…1bd1`](https://explorer-studio.genlayer.com/tx/0x5de5e2b52b2462860f269987de93f585c530e0007c688a7a2bd55876cd551bd1) | 3 agree / 2 idle; Accepted | `FINALIZED`, `SUCCESS`; fail-closed result `UNRESOLVED` |
| Counterexample: seal the active regime again | [`0x64d2…6304`](https://explorer-studio.genlayer.com/tx/0x64d281e8bef5d6098c273ed1f5a3a3219eb66a507e8d74bf0cb80c1f3b166304) | Deterministic lifecycle guard | `FINALIZED`, rollback `REGIME_NOT_DRAFT`; no state mutation |

The public assessment receipt and contract code deterministically imply this integration view for revision 1:

```json
{"identity_status":"UNRESOLVED","ownership_bps":0,"regime_version":"2026-08-21","result":"UNRESOLVED","revision":1}
```

This JSON is a reproduction record, not a separate public receipt: read-only SDK calls do not create Explorer transactions. The public proof is the linked assessment receipt, including its consensus-bound equivalence output, together with the exact public contract code that derives the view.

Only the hashes above are release evidence. Earlier operator-input rollback attempts visible in the contract history did not mutate state.

## Problem and GenLayer fit

Sanctions ownership review combines exact entity identity, a versioned list, an applicability rule, and public corporate records. The useful output is not a legal verdict: it is a bounded signal that tells a downstream workflow whether the sealed evidence shows a direct list match, a threshold ownership path, no public match within scope, missing evidence, or an unresolved extraction.

GenLayer is useful here because validators can independently retrieve the same digest-bound public records and verify every field that can affect stored state. Do not use GenLayer when a signed authoritative API already supplies the exact answer, when evidence is private, or when a deterministic backend can perform the whole calculation without interpretive extraction.

## How it works

1. The owner creates a versioned regime with list/rule digests, an integer basis-point threshold, and one allowed HTTPS authority origin.
2. While the regime is `DRAFT`, the owner registers two to four public sources with exact raw-body SHA-256 digests.
3. The owner seals and activates the immutable regime. A caller then opens a case bound to a target registry ID, identity digest, regime version, and sorted source manifest.
4. During assessment, the leader refetches each registered URL, rejects redirects/origin drift/digest drift, and asks the LLM for a narrow extraction schema. Validators independently rerun that process and compare all consequential fields.
5. The contract derives the closed result, aggregate ownership bps, and path mask with integer-only logic, then exposes a compact oracle view.

Malformed content returned successfully by the LLM is canonicalized to `UNRESOLVED` and still requires validator agreement. Web, LLM transport, VM, or consensus failures roll back and leave the case open for retry.

## State model and invariants

```text
Regime: DRAFT -> SEALED -> ACTIVE -> SUPERSEDED
Case:   OPEN -> ASSESSED -> CHALLENGED -> ASSESSED
```

- A sealed regime and its source manifest cannot be edited.
- One deployment has at most one active regime.
- Case source IDs must be unique, sorted, registered, and version-bound.
- Ownership paths contain at most two organization-to-organization edges.
- `DIRECT_MATCH` has precedence; otherwise the configured threshold is applied to exact integer bps.
- Failed assessment or challenge resolution does not advance status or revision.

## Public API

The integration surface is `read_risk_signal(case_id)`, which returns canonical JSON containing `result`, `identity_status`, `ownership_bps`, `regime_version`, and `revision`.

Writes create, populate, seal, activate, and supersede a regime; open and assess a case; and challenge or resolve one newer revision. Audit views are `get_regime`, `get_case`, and `get_assessment`. The complete signatures are in [`docs/specification.md`](docs/specification.md).

## Consensus design and failure behavior

The prompt treats source documents as hostile data, forbids fuzzy identity matching and legal conclusions, and requests only a closed JSON extraction. Before consensus, the contract enforces URL origin, redirect, size, digest, schema, identity, integer, edge-count, and cross-field constraints. The custom validator reruns retrieval/extraction and compares every consequential semantic field; the stored risk result is then derived deterministically.

### Consensus Binding Matrix

| Field | Source | Stored? | Downstream effect | Validator check | Binding mode | Differential test |
| --- | --- | --- | --- | --- | --- | --- |
| Regime/version and list/rule/source digests | Owner-sealed configuration and fetched raw bodies | Yes | Selects the evidence snapshot | Refetch plus exact SHA-256 and version checks | Exact deterministic | Source-drift and wrong-version tests |
| Case ID, target registry ID, identity digest | Stored case snapshot | Yes | Binds the assessed entity | Schema validation on leader and validator rerun | Exact semantic | Wrong case/registry/identity mutations |
| `direct_match` and listed-owner ID | LLM extraction | In canonical assessment digest; affects derived result | Direct-match precedence | Exact rerun comparison plus listed-owner invariant | Exact semantic | Direct flag and listed-owner mutations |
| Ordered ownership edges and each bps share | LLM extraction from registry records | Digest plus derived bps/path mask | Threshold and path selection | Exact edge-array comparison and integer bounds | Exact semantic | Edge ID/order/share/path mutations, 4,999/5,000 boundary |
| `evidence_complete` | LLM extraction | In canonical assessment digest | Distinguishes no-match from missing evidence | Exact rerun comparison and cross-field checks | Exact semantic | Completeness mutation |
| `identity_status` | LLM extraction | Yes | Consumer-visible routing context | Exact rerun comparison and enum/invariant checks | Exact semantic | Identity-status mutation |
| Result, ownership bps, path mask | Validated extraction plus sealed threshold | Yes | Oracle output and challenge history | Re-derived by contract; never selected by LLM | Deterministic derivation | Result/bps/path differential cases |
| Revision | Case lifecycle | Yes | Replay/stale-challenge protection | Immediate-prior revision and transition checks | Deterministic transition | Replay and stale-revision tests |

## Security boundary and edge cases

This contract is not legal advice, KYC, sanctions screening, universal clearance, or a basis for automatic blocking, seizure, transfer, or denial of service. It excludes natural-person ownership, influence-based control, opaque beneficial ownership, name-only matching, arbitrary origins, private sources, and paths deeper than two edges. `NO_PUBLIC_MATCH` means only that the sealed bounded evidence contains no match; every non-clear result must go to human review.

Inputs have explicit length/count limits. URLs must remain on the sealed HTTPS origin without redirects. Raw bodies are size-capped and digest-bound. Prompt injection in fetched text cannot change the output schema or evidence boundary. Unsupported or incomplete facts fail closed.

## Tests

Pinned dependencies and Direct Mode checks:

```powershell
$env:PYTHONUTF8='1'
$env:GENVM_VERSION='v0.3.0-rc7'
.\.venv\Scripts\genvm-lint.exe check contracts\sanctions_ownership_applicability_oracle.py
.\.venv\Scripts\genvm-lint.exe schema contracts\sanctions_ownership_applicability_oracle.py
.\.venv\Scripts\python.exe -m pytest -p no:cacheprovider -q tests\test_sanctions_ownership_applicability_oracle.py
```

The current suite has 15 tests covering authorization and lifecycle guards, source/origin/digest failures, malformed-output fail-closed behavior, transport rollback, exact identity, one/two-edge ownership, 4,999/5,000 bps, challenge/replay behavior, and differential validator mutations. Studionet evidence above separately verifies deployment, lifecycle, Full Consensus execution, the consensus-bound assessment output, and the negative transition.

## Consensus engineering lessons

- A `FINALIZED` receipt is not enough; every positive hash above was separately checked for GenVM `SUCCESS`.
- Validators must bind semantic decision fields, not merely JSON shape or a coarse result enum.
- The LLM extracts bounded facts; result precedence, bps aggregation, and thresholds stay deterministic and integer-only.
- Digest-bound source snapshots make public evidence reproducible while redirects and mutable bodies fail before state writes.
- Malformed returned content can become a consensus-checked `UNRESOLVED`, while transport failures must preserve retryable state.
- Downstream consumers should read finalized state and treat every non-clear signal as manual-review input.

## Reusable integrations

- A procurement workflow can pause onboarding when `read_risk_signal` is not `NO_PUBLIC_MATCH`.
- A treasury policy contract can require a human attestation keyed to the case revision before proceeding.
- A compliance queue can monitor challenged revisions without parsing full evidence records.

## Limitations

One regime and one sealed authority origin are supported per deployment. Each case uses two to four owner-registered public records. Ownership depth is capped at two organization-only edges. The demo URLs are stable test fixtures for execution evidence, not production sanctions data. Real deployments must register authoritative records and their exact digests.

## Repository structure

```text
contracts/sanctions_ownership_applicability_oracle.py
tests/test_sanctions_ownership_applicability_oracle.py
samples/direct-match.json
samples/similar-name-no-identity-match.json
samples/studionet-demo.json
docs/specification.md
gltest.config.yaml
requirements.txt
LICENSE
```

## License

MIT — see [`LICENSE`](LICENSE).
