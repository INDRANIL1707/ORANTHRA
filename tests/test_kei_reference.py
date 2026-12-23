import pytest

from oranthra.kei import (
    CommitMode, DeadlineClass, EdgeKind, EffectClass, EvidenceClass, IntentAuthorityState,
    IntentLedger, IntentStatus, InvocationStatus, KernelContract, KernelEdge,
    KernelGraph, KernelKind, KernelNode, PortContract, PrivacyClass,
    ResourceProfile, TemporalContract, transition_invocation,
)


def port(name="in", semantic="IntentHypothesis", unit=None, privacy=PrivacyClass.PERSONAL, frame=None):
    return PortContract(name, semantic, unit, "host-monotonic", privacy, frame, True)


def kernel(kernel_id, *, kind=KernelKind.HYPOTHESIS, inputs=(), outputs=(),
           read=(), write=(), commit=CommitMode.NONE, effect=EffectClass.PURE,
           privacy=PrivacyClass.PERSONAL, **kwargs):
    return KernelContract(
        kernel_id=kernel_id, version="1.0.0", kind=kind,
        input_ports=tuple(inputs), output_ports=tuple(outputs),
        read_set=frozenset(read), write_set=frozenset(write), commit_mode=commit,
        effect_class=effect, privacy_ceiling=privacy,
        temporal=TemporalContract(DeadlineClass.SOFT, None, 100, 10, 1000),
        resources=ResourceProfile(cpu_estimate_us=100, memory_bytes=1024,
                                  evidence_class=EvidenceClass.ASSUMED),
        implementation_id=kernel_id + "-impl", implementation_version="0.1",
        provenance_ref="test://implementation", **kwargs,
    )


def node(inv, contract, depends=()):
    return KernelNode(inv, contract, tuple(depends), state_base_version=1)


def graph(nodes, edges=(), *, effect=EffectClass.REQUEST_AUTHORIZATION, privacy=PrivacyClass.BIOMETRIC):
    return KernelGraph("g1", "intent-1", "task-1", "snapshot-1", 100, 10000,
                       tuple(nodes), tuple(edges), effect, privacy)


def test_pure_kernel_cannot_declare_state_write():
    with pytest.raises(ValueError, match="PURE kernels"):
        kernel("pure", write={"task.progress"})


def test_state_delta_kernel_requires_write_contract_and_commit_mode():
    with pytest.raises(ValueError, match="require write_set"):
        kernel("delta", effect=EffectClass.PROPOSE_STATE_DELTA)
    valid = kernel("delta", write={"task.progress"}, commit=CommitMode.VERSIONED_CAS,
                   effect=EffectClass.PROPOSE_STATE_DELTA)
    assert valid.write_set == frozenset({"task.progress"})


def test_intelligence_kernels_have_no_direct_external_effect_class():
    assert {effect.name for effect in EffectClass} == {
        "PURE", "PROPOSE_STATE_DELTA", "PROPOSE_INTENT", "REQUEST_AUTHORIZATION"
    }


def test_privacy_declassification_requires_reviewed_reference():
    sensitive = port("raw", "BioSignal", "uV", PrivacyClass.BIOMETRIC)
    public = port("summary", "QualityFlag", None, PrivacyClass.PUBLIC)
    with pytest.raises(ValueError, match="declassification"):
        kernel("redact", inputs=(sensitive,), outputs=(public,), privacy=PrivacyClass.BIOMETRIC)
    redactor = kernel("redact", inputs=(sensitive,), outputs=(public,),
                      privacy=PrivacyClass.BIOMETRIC, declassification_ref="review://privacy-redaction-1")
    assert redactor.declassification_ref


def test_kernel_port_privacy_cannot_exceed_kernel_privacy_ceiling():
    bio = port("raw", "BioSignal", "uV", PrivacyClass.BIOMETRIC)
    with pytest.raises(ValueError, match="privacy ceiling"):
        kernel("decoder", inputs=(bio,), privacy=PrivacyClass.SENSITIVE)


def test_semantic_ports_require_units_time_domains_and_unique_names():
    with pytest.raises(ValueError, match="time_domain"):
        PortContract("x", "Pose", None, "", PrivacyClass.PERSONAL)
    with pytest.raises(ValueError, match="names must be unique"):
        kernel("duplicate", inputs=(port("x"), port("x", "Other")))


def test_valid_typed_dag_is_topologically_ordered():
    source = kernel("source", outputs=(port("hypothesis"),))
    sink = kernel("sink", inputs=(port("evidence"),), outputs=(port("task", "TaskProposal"),))
    g = graph([node("n1", source), node("n2", sink, ("n1",))], [
        KernelEdge("n1", "n2", EdgeKind.DATA, "hypothesis", "evidence")
    ])
    result = g.validate()
    assert result.valid
    assert result.topological_order == ("n1", "n2")


def test_semantic_or_unit_mismatch_fails_without_explicit_adapter():
    source = kernel("source", outputs=(port("pose", "Pose", "m"),))
    sink = kernel("sink", inputs=(port("pose", "Pose", "cm"),))
    g = graph([node("n1", source), node("n2", sink)], [
        KernelEdge("n1", "n2", EdgeKind.DATA, "pose", "pose")
    ])
    assert not g.validate().valid
    assert any("incompatible ports" in e for e in g.validate().errors)


def test_incompatible_units_require_a_real_adapter_node():
    source = kernel("source", outputs=(port("pose", "Pose", "m"),))
    sink = kernel("sink", inputs=(port("pose", "Pose", "cm"),))
    g = graph([node("n1", source), node("n2", sink)], [
        KernelEdge("n1", "n2", EdgeKind.DATA, "pose", "pose")
    ])
    result = g.validate()
    assert not result.valid
    assert any("insert a separately typed adapter kernel node" in e for e in result.errors)


def test_explicit_adapter_kernel_makes_unit_conversion_part_of_the_graph():
    source = kernel("pose-source", outputs=(port("pose", "Pose", "m"),))
    adapter = kernel("pose-metre-to-cm", inputs=(port("input", "Pose", "m"),),
                     outputs=(port("output", "Pose", "cm"),))
    sink = kernel("pose-consumer", inputs=(port("pose", "Pose", "cm"),))
    g = graph(
        [node("source", source), node("adapter", adapter, ("source",)), node("sink", sink, ("adapter",))],
        [KernelEdge("source", "adapter", EdgeKind.DATA, "pose", "input"),
         KernelEdge("adapter", "sink", EdgeKind.DATA, "output", "pose")],
    )
    result = g.validate()
    assert result.valid
    assert result.topological_order == ("source", "adapter", "sink")


def test_graph_rejects_missing_dependency_and_cycles():
    a = kernel("a")
    missing = graph([node("a", a, ("missing",))])
    assert any("missing dependency" in e for e in missing.validate().errors)
    cyclic = graph([node("a", a), node("b", a)], [
        KernelEdge("a", "b", EdgeKind.CONTROL), KernelEdge("b", "a", EdgeKind.CONTROL)
    ])
    assert any("cycle" in e for e in cyclic.validate().errors)


def test_graph_rejects_effect_escalation_above_declared_ceiling():
    request = kernel("request", effect=EffectClass.REQUEST_AUTHORIZATION)
    result = graph([node("request", request)], effect=EffectClass.PROPOSE_INTENT).validate()
    assert any("effect class exceeds" in e for e in result.errors)


def test_graph_rejects_privacy_ceiling_escalation():
    bio = kernel("bio", outputs=(port("signal", "Signal", "uV", PrivacyClass.BIOMETRIC),),
                 privacy=PrivacyClass.BIOMETRIC)
    result = graph([node("bio", bio)], privacy=PrivacyClass.PERSONAL).validate()
    assert any("privacy class exceeds" in e for e in result.errors)


def test_unordered_mutable_state_writers_are_rejected():
    a = kernel("a", write={"task.progress"}, commit=CommitMode.VERSIONED_CAS,
               effect=EffectClass.PROPOSE_STATE_DELTA)
    b = kernel("b", write={"task.progress"}, commit=CommitMode.VERSIONED_CAS,
               effect=EffectClass.PROPOSE_STATE_DELTA)
    result = graph([node("a", a), node("b", b)]).validate()
    assert any("unordered concurrent writers" in e for e in result.errors)


def test_ordered_state_writes_can_be_validated():
    a = kernel("a", write={"task.progress"}, commit=CommitMode.VERSIONED_CAS,
               effect=EffectClass.PROPOSE_STATE_DELTA)
    b = kernel("b", write={"task.progress"}, commit=CommitMode.VERSIONED_CAS,
               effect=EffectClass.PROPOSE_STATE_DELTA)
    result = graph([node("a", a), node("b", b, ("a",))]).validate()
    assert result.valid


def test_append_only_writers_can_commute():
    a = kernel("a", write={"evidence.ledger"}, commit=CommitMode.APPEND_ONLY,
               effect=EffectClass.PROPOSE_STATE_DELTA)
    b = kernel("b", write={"evidence.ledger"}, commit=CommitMode.APPEND_ONLY,
               effect=EffectClass.PROPOSE_STATE_DELTA)
    assert graph([node("a", a), node("b", b)]).validate().valid


def test_invocation_lifecycle_rejects_skipping_output_validation():
    with pytest.raises(ValueError, match="invalid invocation transition"):
        transition_invocation(InvocationStatus.RUNNING, InvocationStatus.SUCCEEDED)
    assert transition_invocation(InvocationStatus.RUNNING, InvocationStatus.OUTPUT_VALIDATED) is InvocationStatus.OUTPUT_VALIDATED


def test_invocation_lifecycle_has_explicit_reconciliation_path():
    assert transition_invocation(InvocationStatus.RUNNING, InvocationStatus.RECONCILIATION_REQUIRED) is InvocationStatus.RECONCILIATION_REQUIRED
    with pytest.raises(ValueError):
        transition_invocation(InvocationStatus.RECONCILIATION_REQUIRED, InvocationStatus.READY)


def test_intent_requires_explicit_commitment_and_authorization_receipts():
    ledger = IntentLedger()
    ledger.create(intent_id="i1", principal_id="u1", goal="open the design",
                  evidence_ref="e1", modality="voice", device_id="phone",
                  now_ns=10, valid_until_ns=1000, event_id="ev1")
    ledger.transition(intent_id="i1", expected_version=1, event_id="ev2",
                      target=IntentStatus.INTERPRETED, now_ns=11)
    with pytest.raises(ValueError, match="commitment receipt"):
        ledger.transition(intent_id="i1", expected_version=2, event_id="ev3",
                          target=IntentStatus.COMMITTED, now_ns=12)
    committed = ledger.transition(intent_id="i1", expected_version=2, event_id="ev3",
                                  target=IntentStatus.COMMITTED, now_ns=12, receipt_ref="human-confirmation:3")
    assert committed.status is IntentStatus.COMMITTED
    ledger.transition(intent_id="i1", expected_version=3, event_id="ev4", target=IntentStatus.PLANNED, now_ns=13)
    ledger.transition(intent_id="i1", expected_version=4, event_id="ev5", target=IntentStatus.AUTHORIZATION_PENDING, now_ns=14)
    with pytest.raises(ValueError, match="authorization receipt"):
        ledger.transition(intent_id="i1", expected_version=5, event_id="ev6", target=IntentStatus.AUTHORIZED, now_ns=15)


def test_modality_and_device_handoff_preserves_intent_identity():
    ledger = IntentLedger()
    first = ledger.create(intent_id="intent-stable", principal_id="u1", goal="continue research",
                          evidence_ref="voice-1", modality="voice", device_id="phone",
                          now_ns=10, valid_until_ns=1000, event_id="ev1")
    second = ledger.attach_evidence(intent_id=first.intent_id, expected_version=1, event_id="ev2",
                                    evidence_ref="gaze-2", modality="gaze", device_id="glasses", now_ns=20)
    assert second.intent_id == first.intent_id
    assert second.version == first.version + 1
    assert second.state_version == first.state_version + 1
    assert second.modalities == ("voice", "gaze")
    assert second.device_history == ("phone", "glasses")
    assert len(ledger.history("intent-stable")) == 2


def test_intent_compare_and_swap_rejects_stale_writer():
    ledger = IntentLedger()
    ledger.create(intent_id="i", principal_id="u", goal="g", evidence_ref="e", modality="voice",
                  device_id="phone", now_ns=10, valid_until_ns=100, event_id="e0")
    ledger.attach_evidence(intent_id="i", expected_version=1, event_id="e1", evidence_ref="e2",
                           modality="gaze", device_id="glasses", now_ns=11)
    with pytest.raises(ValueError, match="stale intent version"):
        ledger.attach_evidence(intent_id="i", expected_version=1, event_id="e2", evidence_ref="e3",
                               modality="gesture", device_id="glasses", now_ns=12)


def test_intent_rejects_duplicate_event_and_duplicate_evidence_does_not_duplicate_state():
    ledger = IntentLedger()
    ledger.create(intent_id="i", principal_id="u", goal="g", evidence_ref="e", modality="voice",
                  device_id="phone", now_ns=10, valid_until_ns=100, event_id="ev1")
    updated = ledger.attach_evidence(intent_id="i", expected_version=1, event_id="ev2", evidence_ref="e",
                                     modality="voice", device_id="phone", now_ns=11)
    assert updated.source_evidence_refs == ("e",)
    with pytest.raises(ValueError, match="duplicate event_id"):
        ledger.attach_evidence(intent_id="i", expected_version=2, event_id="ev2", evidence_ref="e2",
                               modality="gaze", device_id="glasses", now_ns=12)


def test_unknown_external_effect_must_be_reconciled_before_failure_or_retry():
    ledger = IntentLedger()
    r = ledger.create(intent_id="i", principal_id="u", goal="modify doc", evidence_ref="e",
                      modality="voice", device_id="desktop", now_ns=1, valid_until_ns=1000, event_id="e1")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e2", target=IntentStatus.INTERPRETED, now_ns=2)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e3", target=IntentStatus.COMMITTED, now_ns=3, receipt_ref="user:confirm")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e4", target=IntentStatus.PLANNED, now_ns=4)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e5", target=IntentStatus.AUTHORIZATION_PENDING, now_ns=5)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e6", target=IntentStatus.AUTHORIZED, now_ns=6, receipt_ref="cfr:permit")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e7", target=IntentStatus.EXECUTING, now_ns=7, receipt_ref="provider-request:r1")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e8", target=IntentStatus.OUTCOME_UNKNOWN, now_ns=8)
    with pytest.raises(ValueError, match="must be reconciled"):
        ledger.transition(intent_id="i", expected_version=r.version, event_id="e9", target=IntentStatus.FAILED, now_ns=9)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e9", target=IntentStatus.RECONCILING, now_ns=9)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e10", target=IntentStatus.RESULT_REPORTED, now_ns=10, receipt_ref="provider-receipt:r1", result_ref="result:r1")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e11", target=IntentStatus.VERIFIED, now_ns=11, result_ref="observer:evidence:1")
    assert r.status is IntentStatus.VERIFIED
    assert r.action_request_refs == ("provider-request:r1",)
    assert r.provider_receipt_refs == ("provider-receipt:r1",)
    assert r.provider_result_refs == ("result:r1",)
    assert r.verified_outcome_refs == ("observer:evidence:1",)


def test_intent_cannot_be_revived_after_expiry():
    ledger = IntentLedger()
    ledger.create(intent_id="i", principal_id="u", goal="g", evidence_ref="e", modality="voice",
                  device_id="phone", now_ns=10, valid_until_ns=20, event_id="ev1")
    with pytest.raises(ValueError, match="expired"):
        ledger.attach_evidence(intent_id="i", expected_version=1, event_id="ev2", evidence_ref="e2",
                               modality="gaze", device_id="glasses", now_ns=21)


def test_user_goal_correction_creates_new_version_and_requires_new_commitment():
    ledger = IntentLedger()
    r = ledger.create(intent_id="i", principal_id="u", goal="open file A", evidence_ref="voice-1",
                      modality="voice", device_id="phone", now_ns=1, valid_until_ns=1000, event_id="e1")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e2", target=IntentStatus.INTERPRETED, now_ns=2)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e3", target=IntentStatus.COMMITTED, now_ns=3, receipt_ref="confirm:A")
    corrected = ledger.revise_goal(intent_id="i", expected_version=r.version, event_id="e4",
                                   new_goal="open file B", correction_ref="voice-correction-2", now_ns=4)
    assert corrected.version == r.version + 1
    assert corrected.goal == "open file B"
    assert corrected.status is IntentStatus.INTERPRETED
    assert corrected.authority_state is IntentAuthorityState.NO_AUTHORITY
    assert corrected.commitment_receipt_refs == r.commitment_receipt_refs
    assert len(ledger.history("i")) == 4


def test_intent_cannot_be_corrected_while_external_effect_is_in_flight():
    ledger = IntentLedger()
    r = ledger.create(intent_id="i", principal_id="u", goal="send file", evidence_ref="e",
                      modality="voice", device_id="desktop", now_ns=1, valid_until_ns=1000, event_id="e1")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e2", target=IntentStatus.INTERPRETED, now_ns=2)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e3", target=IntentStatus.COMMITTED, now_ns=3, receipt_ref="user:confirm")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e4", target=IntentStatus.PLANNED, now_ns=4)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e5", target=IntentStatus.AUTHORIZATION_PENDING, now_ns=5)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e6", target=IntentStatus.AUTHORIZED, now_ns=6, receipt_ref="cfr:permit")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e7", target=IntentStatus.EXECUTING, now_ns=7, receipt_ref="provider:request")
    with pytest.raises(ValueError, match="external effect is in flight"):
        ledger.revise_goal(intent_id="i", expected_version=r.version, event_id="e8", new_goal="do not send", correction_ref="correction", now_ns=8)


def test_intent_expiry_is_auditable_after_validity_window():
    ledger = IntentLedger()
    r = ledger.create(intent_id="i", principal_id="u", goal="g", evidence_ref="e", modality="voice",
                      device_id="phone", now_ns=10, valid_until_ns=20, event_id="ev1")
    expired = ledger.transition(intent_id="i", expected_version=r.version, event_id="ev2",
                                target=IntentStatus.EXPIRED, now_ns=21)
    assert expired.status is IntentStatus.EXPIRED
    assert expired.updated_at_ns == 21
    assert expired.authority_state is IntentAuthorityState.EXPIRED


def test_authority_state_tracks_policy_request_and_scoped_permit():
    ledger = IntentLedger()
    r = ledger.create(intent_id="i", principal_id="u", goal="open app", evidence_ref="e",
                      modality="voice", device_id="phone", now_ns=1, valid_until_ns=500, event_id="e1")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e2", target=IntentStatus.INTERPRETED, now_ns=2)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e3", target=IntentStatus.COMMITTED, now_ns=3, receipt_ref="user:confirm")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e4", target=IntentStatus.PLANNED, now_ns=4)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e5", target=IntentStatus.AUTHORIZATION_PENDING, now_ns=5)
    assert r.authority_state is IntentAuthorityState.REQUESTED
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e6", target=IntentStatus.AUTHORIZED, now_ns=6, receipt_ref="cfr:permit")
    assert r.authority_state is IntentAuthorityState.AUTHORIZED_FOR_SCOPED_ACTIONS


def test_denied_authorization_never_creates_provider_request():
    ledger = IntentLedger()
    r = ledger.create(intent_id="i", principal_id="u", goal="send message", evidence_ref="e",
                      modality="voice", device_id="phone", now_ns=1, valid_until_ns=500, event_id="e1")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e2", target=IntentStatus.INTERPRETED, now_ns=2)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e3", target=IntentStatus.COMMITTED, now_ns=3, receipt_ref="user:confirm")
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e4", target=IntentStatus.PLANNED, now_ns=4)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e5", target=IntentStatus.AUTHORIZATION_PENDING, now_ns=5)
    r = ledger.transition(intent_id="i", expected_version=r.version, event_id="e6", target=IntentStatus.DENIED, now_ns=6)
    assert r.authority_state is IntentAuthorityState.NO_AUTHORITY
    assert r.action_request_refs == ()
    with pytest.raises(ValueError, match="invalid intent transition"):
        ledger.transition(intent_id="i", expected_version=r.version, event_id="e7", target=IntentStatus.EXECUTING, now_ns=7, receipt_ref="provider:req")
