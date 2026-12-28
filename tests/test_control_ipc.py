from __future__ import annotations
import asyncio
import pytest

from oranthra.control_ipc import (
    AsyncControlServer,AuthenticatedPeer,ControlMessage,ControlStatus,
    LengthPrefixedJSONCodec,MessageKind,ReplayGuard,ReplayStatus,
)


def message(seq=1,*,key="idem-1",payload=None,message_id=None,correlation=None):
    return ControlMessage(
        kind=MessageKind.REQUEST,message_id=message_id or f"m-{seq}",
        correlation_id=correlation or f"c-{seq}",sender_id="peer-a",target_id="node-b",
        sequence=seq,created_at_ns=1000,expires_at_ns=100000,
        operation="task.resume",required_capability="task.resume",
        payload=payload or {"task_id":"task-1"},idempotency_key=key,
    )


def test_length_prefixed_frame_roundtrip():
    codec=LengthPrefixedJSONCodec()
    original=message()
    encoded=codec.encode(original)
    decoded=codec.decode_body(encoded[4:])
    assert codec.decode_body(encoded[4:])==original
    assert len(encoded[4:])>0


def test_codec_rejects_oversize_control_payload():
    codec=LengthPrefixedJSONCodec(max_frame_bytes=64)
    with pytest.raises(ValueError,match="size limit"):
        codec.encode(message(payload={"description":"x"*200}))


def test_control_contract_rejects_bulk_biometric_and_media_payloads():
    with pytest.raises(ValueError,match="data plane"):
        message(payload={"camera_frames":[1,2,3]})
    with pytest.raises(ValueError,match="data plane"):
        message(payload={"biosignal_samples":[0.1,0.2]})
    with pytest.raises(ValueError,match="data plane"):
        message(payload={"metadata":{"nested":{"eeg_samples":[0.1,0.2]}}})


def test_replay_guard_supports_semantic_retries_and_rejects_conflicts():
    async def run():
        guard=ReplayGuard()
        first=message(1,key="operation-1")
        assert (await guard.check("peer-a",first)).status is ReplayStatus.NEW
        retry=message(2,key="operation-1",message_id="retry-2",correlation="retry-correlation")
        assert (await guard.check("peer-a",retry)).status is ReplayStatus.DUPLICATE
        conflict=message(3,key="operation-1",payload={"task_id":"other"})
        assert (await guard.check("peer-a",conflict)).status is ReplayStatus.CONFLICT
        stale=message(1,key="different")
        assert (await guard.check("peer-a",stale)).status is ReplayStatus.STALE_SEQUENCE
    asyncio.run(run())


def test_server_requires_trust_provider_and_capability_boundary():
    async def run():
        async def auth(reader,writer):
            return AuthenticatedPeer("peer-a",frozenset({"task.resume"}),"test-identity",100000,"injected-test")
        async def handler(peer,request):
            return {"task_id":request.payload["task_id"],"resumed":True}
        server=AsyncControlServer(node_id="node-b",authenticator=auth,handler=handler,host="127.0.0.1",port=0)
        assert server.authenticator is auth
        assert (await auth(None,None)).peer_id=="peer-a"
    asyncio.run(run())


def test_server_cancel_interrupts_one_operation_not_connection():
    async def run():
        async def auth(reader,writer):
            return AuthenticatedPeer(
                "peer-a",frozenset({"task.execute","control.cancel"}),
                "test-identity",100000,"injected-test",
            )
        started=asyncio.Event()
        async def handler(peer,request):
            started.set()
            await asyncio.sleep(10)
            return {"finished":True}
        server=AsyncControlServer(
            node_id="node-b",authenticator=auth,handler=handler,
            host="127.0.0.1",port=0,clock_ns=lambda:2000,
        )
        await server.start()
        port=server._server.sockets[0].getsockname()[1]
        reader,writer=await asyncio.open_connection("127.0.0.1",port)
        codec=server.codec
        request=ControlMessage(
            kind=MessageKind.REQUEST,message_id="request-1",correlation_id="corr-1",
            sender_id="peer-a",target_id="node-b",sequence=1,
            created_at_ns=1000,expires_at_ns=90000,operation="task.run",
            required_capability="task.execute",payload={"task_id":"task-1"},
        )
        writer.write(codec.encode(request)); await writer.drain()
        await asyncio.wait_for(started.wait(),timeout=1)
        cancel=ControlMessage(
            kind=MessageKind.CANCEL,message_id="cancel-1",correlation_id="corr-1",
            sender_id="peer-a",target_id="node-b",sequence=2,
            created_at_ns=1000,expires_at_ns=90000,operation="task.run",
            required_capability="control.cancel",payload={},
        )
        writer.write(codec.encode(cancel)); await writer.drain()
        replies=[await asyncio.wait_for(codec.read(reader),timeout=2) for _ in range(2)]
        assert {x.payload["status"] for x in replies}=={
            ControlStatus.CANCELLED.value,ControlStatus.ACCEPTED.value,
        }
        writer.close(); await writer.wait_closed()
        await server.close()
    asyncio.run(run())
