from __future__ import annotations
from oranthra.interaction_activation import *

def candidate(risk=ConsequenceTier.LOW,target=True):
    operation={
        ConsequenceTier.LOW:"open.workspace",
        ConsequenceTier.MEDIUM:"commit.task",
        ConsequenceTier.HIGH:"transfer.ownership",
    }[risk]
    return InteractionCandidate("candidate","intent","user",operation,risk,100,10000,
                                "target:panel" if target else None)

def gate(policy=None):
    risks=OperationRiskPolicy({
        "open.workspace":ConsequenceTier.LOW,
        "commit.task":ConsequenceTier.MEDIUM,
        "transfer.ownership":ConsequenceTier.HIGH,
    })
    return InteractionActivationGate(policy,risks)
def target():
    return TargetEvidence("target:panel","intent",900,1,20000,"world","cal:1",0.01,"gaze:1")
def activation(channel,**kwargs):
    data=dict(activation_id="act-1",intent_id="intent",principal_id="user",
              channel=channel,event_time_ns=910,timestamp_uncertainty_ns=1,
              valid_until_ns=20000,direct_user_input=True,provenance_ref="activation:1")
    data.update(kwargs)
    return ActivationEvidence(**data)

def test_gaze_can_target_but_cannot_activate():
    result=gate().evaluate(candidate(),(activation(ActivationChannel.GAZE),),
                                                 now_ns=920,target=target())
    assert result.status is ActivationStatus.NON_ACTIVATING_CHANNEL

def test_generic_neural_decoder_cannot_activate_even_when_neural_low_risk_enabled():
    gate=gate(ActivationPolicy(allow_neural_low_risk=True))
    neural=activation(ActivationChannel.NEURAL_EXPLICIT,neural_explicit_trigger=False)
    assert gate.evaluate(candidate(target=False),(neural,),now_ns=920).status is ActivationStatus.NON_ACTIVATING_CHANNEL

def test_explicit_calibrated_consented_neural_low_risk_trigger():
    gate=InteractionActivationGate(ActivationPolicy(allow_neural_low_risk=True))
    neural=activation(ActivationChannel.NEURAL_EXPLICIT,neural_explicit_trigger=True,
       neural_calibrated=True,neural_false_activation_upper_per_hour=0.01,
       neural_calibration_ref="cal:user",neural_consent_ref="consent:user")
    assert gate.evaluate(candidate(target=False),(neural,),now_ns=920).status is ActivationStatus.READY_FOR_CFR

def test_medium_risk_neural_only_requires_physical_channel():
    gate=InteractionActivationGate(ActivationPolicy(allow_neural_low_risk=True))
    neural=activation(ActivationChannel.NEURAL_EXPLICIT,neural_explicit_trigger=True,
       neural_calibrated=True,neural_false_activation_upper_per_hour=0.01,
       neural_calibration_ref="cal:user",neural_consent_ref="consent:user")
    assert gate.evaluate(candidate(ConsequenceTier.MEDIUM,False),(neural,),now_ns=920).status is ActivationStatus.SECOND_CHANNEL_REQUIRED

def test_high_risk_requires_two_distinct_physical_channels_and_cfr():
    result=InteractionActivationGate().evaluate(
       candidate(ConsequenceTier.HIGH,False),
       (activation(ActivationChannel.GESTURE),activation(ActivationChannel.VOICE_CONFIRMATION,activation_id="act-2")),
       now_ns=920)
    assert result.status is ActivationStatus.READY_FOR_CFR and result.requires_cfr_confirmation

def test_stale_target_and_bad_target_uncertainty_are_rejected():
    bad=TargetEvidence("target:panel","intent",800,1,930,"world","cal:1",0.2,"gaze:1")
    result=InteractionActivationGate().evaluate(candidate(),(activation(ActivationChannel.GESTURE),),
                                                 now_ns=920,target=bad)
    assert result.status is ActivationStatus.TARGET_INVALID

def test_unknown_operation_defaults_to_high_consequence():
    unknown=InteractionCandidate("unknown","intent","user","unregistered.operation",
                                 ConsequenceTier.LOW,100,10000)
    result=InteractionActivationGate().evaluate(
        unknown,(activation(ActivationChannel.GESTURE),),now_ns=920)
    assert result.status is ActivationStatus.OPERATION_RISK_MISMATCH
