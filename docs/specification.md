# Sanctions Ownership Applicability Oracle — Specification v1

## Safe scope

This standalone Intelligent Contract is a public-evidence risk-routing primitive.  For one sealed U.S. OFAC SDN-list and 50 Percent Rule version, it records whether an **organization-only** target has an exact direct list identity or a fully evidenced, bounded ownership path whose aggregate ownership reaches the configured threshold.  It is not legal advice, a sanctions determination, KYC, or a basis for automatic blocking, seizure, transfer, or denial of service.

The MVP deliberately excludes natural-person ownership, control-by-influence, opaque beneficial ownership, name-only matching, arbitrary URLs, redirects, private sources, and ownership paths deeper than two edges.  A missing or unsupported fact yields `MORE_EVIDENCE_REQUIRED` or `UNRESOLVED`, never clearance.

## Regime and evidence boundary

The deployment supports one active regime at a time. The owner creates it with exact, lowercase SHA-256 hashes for the official list and rule versions and a threshold in `1..10000` basis points. While it is `DRAFT`, the owner pre-registers public HTTPS sources using a strict authority-origin allowlist and a raw-body digest. A source can represent a list/designation record, the rule snapshot, or an organization-registry record. The owner cannot change a sealed regime; it can only supersede it.

An entity case has a case ID, regime ID/version, target registry identifier, target identity digest, and a sorted manifest of two to four pre-registered source IDs. The caller supplies no URL or free-form factual claim. On assessment, every source is fetched again and must exactly match its stored digest. This deliberately avoids fetching a whole mutable sanctions list inside the contract; a case instead binds the small, official records that establish its exact public-evidence path.

## Lifecycle

```text
Regime: DRAFT -> SEALED -> ACTIVE -> SUPERSEDED
Case:   OPEN -> ASSESSED -> CHALLENGED -> ASSESSED
```

`CHALLENGED` retains the earlier immutable assessment. A challenge must name the immediately prior revision and carries a new canonical source-ID manifest; the resulting assessment stores its own canonical assessment digest. An unsuccessful assessment or resolution never changes case state or counters.

## Closed results

- `DIRECT_MATCH`: exact official-list identifier matches the target.
- `OWNERSHIP_RULE_MATCH`: every retained edge is exact-bound and aggregate bps is at least the sealed threshold.
- `NO_PUBLIC_MATCH`: sealed evidence is complete for the bounded organization-only scope and no direct/ownership match exists.
- `MORE_EVIDENCE_REQUIRED`: an expected public edge/identifier is missing, conflicting, or outside the allowed organization-only boundary.
- `UNRESOLVED`: the LLM transport returned content that could not satisfy the closed extraction schema, so the leader emits a canonical fail-closed assessment that validators must independently reproduce. Web, LLM transport, VM, or consensus exceptions roll back and leave the case retryable.

## Consensus payload and binding

The leader and every validator independently fetch the sealed public sources, reduce them to a bounded projection, and ask the LLM for a strict JSON extraction. The prompt treats every fetched document as hostile, prohibits legal conclusions and fuzzy matching, and only permits the closed schema. After a successful LLM transport, malformed returned content is normalized to one canonical `UNRESOLVED` extraction. The validator rejects non-`Return`, transport/VM failures, wrong IDs, non-integer/bool bps, unknown fields, extra edges, mismatched source digests, invariant violations, or any consequential-field difference between leader and rerun.

Every consequential payload field is exact-compared by a custom `gl.vm.run_nondet` leader/validator pair:

| Field | Downstream effect | Binding |
| --- | --- | --- |
| regime/version and list/rule digests | evidence version | exact |
| target registry ID and identity digest | exact entity identity | exact |
| direct-match flag | result precedence | exact |
| edge IDs, order, path mask and each bps share | ownership proof | exact |
| aggregate ownership bps | threshold comparison | exact integer |
| evidence-completeness boolean | fail-closed result | exact |
| result | risk routing | deterministically derived and cross-checked |

Result derivation is deterministic: direct match wins; otherwise complete exact evidence plus aggregate `>= threshold` gives ownership match; complete no-match evidence gives no public match; an incomplete expected edge gives more evidence required; all remaining valid failures are unresolved. No LLM-selected confidence or legal text is stored. Assessment records retain the result, identity status, integer ownership bps, path mask, and canonical assessment digest; they do not store a separate evidence-completeness mask.

## Public API

Writes:

```text
create_regime(regime_id, version, list_version_digest, rule_version_digest, threshold_bps, authority_origin)
add_regime_source(regime_id, source_id, source_kind, source_url, source_digest)
seal_regime(regime_id)
activate_regime(regime_id)
supersede_regime(regime_id, new_regime_id)
open_entity_case(case_id, regime_id, regime_version, target_registry_id, target_identity_digest, source_ids_json)
assess_entity(case_id)
challenge_entity(case_id, prior_revision, source_ids_json)
resolve_challenge(case_id)
```

Views:

```text
read_risk_signal(case_id) -> canonical JSON
get_regime(regime_id) -> canonical JSON
get_case(case_id) -> canonical JSON
get_assessment(case_id, revision) -> canonical JSON
```

Only the owner configures or transitions regimes.  Anyone may assess an open case; only its submitter or the owner may challenge it.

## Required checks

- owner authorization, IDs, lowercase digests, strict HTTPS origins, bps bounds, invalid transitions, replay, stale revision, and duplicate case rejection;
- direct exact-ID vs alias/similar-name/different-ID; one/two-edge paths; 4999/5000 bps boundary; different parent/path; missing/conflicting edge;
- source/LLM malformed JSON, prompt injection, unexpected redirect/private host, timeout, source drift, validator disagreement, and no-write failure paths;
- Direct Mode strict web/LLM mocks plus differential mutation of every consequential consensus field; Studio Mode remains a separate later gate.
