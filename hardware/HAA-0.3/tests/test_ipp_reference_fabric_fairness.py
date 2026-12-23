from pathlib import Path
import sys
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "models"))
from ipp_reference_fabric import DescriptorFabric, EventDescriptor, QueueClass


def item(name, generation, queue_class):
    return EventDescriptor(
        descriptor_id=name, generation=generation, epoch=1, owner="sensor",
        source_time_ns=10, expiry_time_ns=10000, payload_ref=f"buffer:{name}",
        queue_class=queue_class,
    )


def test_control_precedence_is_bounded_under_persistent_backlog():
    capacities = {
        QueueClass.CONTROL: 4, QueueClass.CAPTURE: 2, QueueClass.DISPLAY: 2,
        QueueClass.SIGNAL: 2, QueueClass.COMPUTE: 2, QueueClass.PAYLOAD: 2,
        QueueClass.BACKGROUND: 2,
    }
    fabric = DescriptorFabric(capacities, max_control_burst=2)
    for index in range(1, 4):
        assert fabric.publish(item(f"control-{index}", 1, QueueClass.CONTROL), 20)
    assert fabric.publish(item("capture", 1, QueueClass.CAPTURE), 20)

    assert fabric.acquire(21).descriptor_id == "control-1"
    assert fabric.acquire(22).descriptor_id == "control-2"
    # Even with control descriptors pending, capture must now get service.
    assert fabric.acquire(23).descriptor_id == "capture"
    assert fabric.acquire(24).descriptor_id == "control-3"


def test_control_queue_has_reserved_capacity_when_payload_queue_is_full():
    capacities = {
        QueueClass.CONTROL: 1, QueueClass.CAPTURE: 1, QueueClass.DISPLAY: 1,
        QueueClass.SIGNAL: 1, QueueClass.COMPUTE: 1, QueueClass.PAYLOAD: 1,
        QueueClass.BACKGROUND: 1,
    }
    fabric = DescriptorFabric(capacities)
    assert fabric.publish(item("payload", 1, QueueClass.PAYLOAD), 20)
    assert fabric.publish(item("cancel", 1, QueueClass.CONTROL), 20)
    assert fabric.acquire(21).descriptor_id == "cancel"


def test_invalid_control_burst_limit_is_rejected():
    capacities = {QueueClass.CONTROL: 1, QueueClass.CAPTURE: 1}
    with pytest.raises(ValueError, match="max_control_burst"):
        DescriptorFabric(capacities, max_control_burst=0)
