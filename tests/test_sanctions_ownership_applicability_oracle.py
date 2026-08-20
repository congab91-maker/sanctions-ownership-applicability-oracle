import hashlib
import json
import re
from pathlib import Path

import pytest


CONTRACT = Path(__file__).parents[1] / "contracts" / "sanctions_ownership_applicability_oracle.py"
ORIGIN = "https://ofac.example.gov"
REGIME_ID = "ofac-sdn-50-v1"
VERSION = "2026-08-18"
TARGET = "ORG-1001"
IDENTITY = "a" * 64
SOURCE_IDS = ["list-record", "registry-record", "rule-record"]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def source_body(source_id):
    return canonical({"source_id": source_id, "official": True, "version": VERSION})


def source_url(source_id):
    return ORIGIN + "/public/" + source_id + ".json"


def source_digest(source_id):
    return hashlib.sha256(source_body(source_id).encode()).hexdigest()


def mock_source(vm, source_id, body=None, status=200):
    vm.mock_web(
        "^" + re.escape(source_url(source_id)) + "$",
        {"status": status, "body": source_body(source_id) if body is None else body},
    )


def register_source(contract, vm, source_id, kind):
    mock_source(vm, source_id)
    contract.add_regime_source(REGIME_ID, source_id, kind, source_url(source_id), source_digest(source_id))
    assert vm.run_validator() is True
    vm.clear_mocks()
    vm.clear_validators()


def seeded(direct_deploy, direct_vm):
    contract = direct_deploy(CONTRACT)
    direct_vm.strict_mocks = True
    direct_vm.check_pickling = True
    contract.create_regime(
        REGIME_ID, VERSION, source_digest("list-record"), source_digest("rule-record"), 5000, ORIGIN
    )
    register_source(contract, direct_vm, "list-record", "LIST")
    register_source(contract, direct_vm, "registry-record", "REGISTRY")
    register_source(contract, direct_vm, "rule-record", "RULE")
    contract.seal_regime(REGIME_ID)
    contract.activate_regime(REGIME_ID)
    contract.open_entity_case("case-1", REGIME_ID, VERSION, TARGET, IDENTITY, canonical(SOURCE_IDS))
    return contract


def assessment(
    *,
    identity_status="EXACT",
    direct_match=False,
    owner="",
    edges=None,
    evidence_complete=True,
):
    return {
        "schema": "SOAO_ASSESSMENT_V1",
        "case_id": "case-1",
        "target_registry_id": TARGET,
        "target_identity_digest": IDENTITY,
        "identity_status": identity_status,
        "direct_match": direct_match,
        "listed_owner_registry_id": owner,
        "edges": [] if edges is None else edges,
        "evidence_complete": evidence_complete,
    }


def mock_assessment(vm, payload):
    for source_id in SOURCE_IDS:
        mock_source(vm, source_id)
    vm.mock_llm("SOAO_ASSESSMENT_V1", canonical(payload))


def run_assessment(contract, vm, payload, method="assess_entity"):
    mock_assessment(vm, payload)
    getattr(contract, method)("case-1")
    assert vm.run_validator() is True
    vm.clear_mocks()
    vm.clear_validators()


def read_signal(contract):
    return json.loads(contract.read_risk_signal("case-1"))


def test_direct_match_is_exact_bound_and_consumable(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    run_assessment(contract, direct_vm, assessment(direct_match=True))
    assert read_signal(contract) == {
        "identity_status": "EXACT",
        "ownership_bps": 0,
        "regime_version": VERSION,
        "result": "DIRECT_MATCH",
        "revision": 1,
    }


@pytest.mark.parametrize(
    ("share_bps", "result"), [(4999, "NO_PUBLIC_MATCH"), (5000, "OWNERSHIP_RULE_MATCH")]
)
def test_ownership_threshold_uses_integer_bps(direct_deploy, direct_vm, share_bps, result):
    contract = seeded(direct_deploy, direct_vm)
    run_assessment(
        contract,
        direct_vm,
        assessment(
            owner="LISTED-OWNER",
            edges=[{"child_registry_id": TARGET, "parent_registry_id": "LISTED-OWNER", "share_bps": share_bps}],
        ),
    )
    signal = read_signal(contract)
    assert signal["result"] == result
    assert signal["ownership_bps"] == share_bps


def test_two_edge_path_multiplies_without_float(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    run_assessment(
        contract,
        direct_vm,
        assessment(
            owner="LISTED-TOP",
            edges=[
                {"child_registry_id": TARGET, "parent_registry_id": "PARENT-1", "share_bps": 10000},
                {"child_registry_id": "PARENT-1", "parent_registry_id": "LISTED-TOP", "share_bps": 5000},
            ],
        ),
    )
    assert read_signal(contract)["result"] == "OWNERSHIP_RULE_MATCH"
    assert read_signal(contract)["ownership_bps"] == 5000


def test_incomplete_and_unresolved_evidence_fail_closed(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    run_assessment(contract, direct_vm, assessment(evidence_complete=False))
    assert read_signal(contract)["result"] == "MORE_EVIDENCE_REQUIRED"

    contract.challenge_entity("case-1", 1, canonical(SOURCE_IDS))
    run_assessment(contract, direct_vm, assessment(identity_status="UNRESOLVED"), "resolve_challenge")
    assert read_signal(contract)["result"] == "UNRESOLVED"
    assert read_signal(contract)["revision"] == 2


def test_similar_name_without_exact_identity_cannot_be_direct_match(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    run_assessment(contract, direct_vm, assessment(identity_status="DIFFERENT"))
    assert read_signal(contract)["result"] == "MORE_EVIDENCE_REQUIRED"


def test_stale_challenge_and_unauthorized_regime_change_revert(direct_deploy, direct_vm, direct_alice):
    contract = seeded(direct_deploy, direct_vm)
    run_assessment(contract, direct_vm, assessment())
    with direct_vm.expect_revert("STALE_OR_INVALID_CHALLENGE"):
        contract.challenge_entity("case-1", 2, canonical(SOURCE_IDS))
    with direct_vm.prank(direct_alice):
        with direct_vm.expect_revert("OWNER_ONLY"):
            contract.seal_regime(REGIME_ID)


def test_source_drift_leaves_case_open(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    mock_source(direct_vm, "list-record")
    mock_source(
        direct_vm,
        "registry-record",
        canonical({"source_id": "registry-record", "official": True, "version": "mutated"}),
    )
    with direct_vm.expect_revert("SOURCE_CHANGED"):
        contract.assess_entity("case-1")
    assert json.loads(contract.get_case("case-1"))["status"] == "OPEN"


def test_llm_transport_failure_leaves_case_open(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    for source_id in SOURCE_IDS:
        mock_source(direct_vm, source_id)
    with pytest.raises(Exception):
        contract.assess_entity("case-1")
    assert json.loads(contract.get_case("case-1"))["status"] == "OPEN"


def test_source_redirect_is_rejected(direct_deploy, direct_vm):
    contract = direct_deploy(CONTRACT)
    direct_vm.mock_web(
        "^" + re.escape(ORIGIN + "/redirect.json") + "$",
        {"status": 302, "body": b"redirect"},
    )
    contract.create_regime(
        REGIME_ID, VERSION, source_digest("list-record"), source_digest("rule-record"), 5000, ORIGIN
    )
    with direct_vm.expect_revert("SOURCE_REDIRECT_DISALLOWED"):
        contract.add_regime_source(
            REGIME_ID,
            "redirect-record",
            "REGISTRY",
            ORIGIN + "/redirect.json",
            hashlib.sha256(b"redirect").hexdigest(),
        )


def test_validator_rejects_consequential_payload_mutation(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    leader = assessment(direct_match=True)
    mock_assessment(direct_vm, leader)
    contract.assess_entity("case-1")
    direct_vm.clear_mocks()
    changed = assessment(
        owner="LISTED-OWNER",
        edges=[{"child_registry_id": TARGET, "parent_registry_id": "LISTED-OWNER", "share_bps": 5000}],
    )
    mock_assessment(direct_vm, changed)
    assert direct_vm.run_validator() is False


@pytest.mark.parametrize(
    "changed",
    [
        {"evidence_complete": False},
        {
            "listed_owner_registry_id": "OTHER-LISTED-OWNER",
            "edges": [{"child_registry_id": TARGET, "parent_registry_id": "OTHER-LISTED-OWNER", "share_bps": 5000}],
        },
        {"edges": [{"child_registry_id": TARGET, "parent_registry_id": "LISTED-OWNER", "share_bps": 4999}]},
    ],
)
def test_validator_binds_each_valid_ownership_consequence(direct_deploy, direct_vm, changed):
    contract = seeded(direct_deploy, direct_vm)
    leader = assessment(
        owner="LISTED-OWNER",
        edges=[{"child_registry_id": TARGET, "parent_registry_id": "LISTED-OWNER", "share_bps": 5000}],
    )
    mock_assessment(direct_vm, leader)
    contract.assess_entity("case-1")
    direct_vm.clear_mocks()
    validator_payload = dict(leader)
    validator_payload.update(changed)
    mock_assessment(direct_vm, validator_payload)
    assert direct_vm.run_validator() is False


def test_malformed_llm_assessment_fails_closed_and_rejects_bad_source_manifest(direct_deploy, direct_vm):
    contract = seeded(direct_deploy, direct_vm)
    malformed = assessment()
    del malformed["evidence_complete"]
    mock_assessment(direct_vm, malformed)
    contract.assess_entity("case-1")
    assert direct_vm.run_validator() is True
    assert read_signal(contract)["result"] == "UNRESOLVED"
    direct_vm.clear_mocks()
    direct_vm.clear_validators()

    contract.challenge_entity("case-1", 1, canonical(SOURCE_IDS))
    run_assessment(contract, direct_vm, assessment(), "resolve_challenge")
    with direct_vm.expect_revert("SOURCE_IDS_NOT_UNIQUE_SORTED"):
        contract.challenge_entity("case-1", 2, canonical(["rule-record", "rule-record"]))
