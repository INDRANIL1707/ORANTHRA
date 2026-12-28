"""Authenticated, bounded, versioned IPC for ORANTHRA control-plane messages.

This channel carries commands, task metadata, discovery/control, receipts and
health. Media, raw biometrics, camera frames and tensors belong on the data
plane. The authenticator is mandatory and must validate OS credentials or
transport certificates; socket connectivity is not identity.
"""
from __future__ import annotations
import asyncio
from dataclasses import dataclass
from enum import Enum
import hashlib
import json
import math
import struct
import time
from types import MappingProxyType
from typing import Any, Awaitable, Callable, Mapping

PROTOCOL_VERSION="oranthra.control.v1"


def _text(x: str,name: str) -> None:
    if not isinstance(x,str) or not x.strip():
        raise ValueError(f"{name} must be non-empty")


def _uint(x: int,name: str,*,positive: bool=False) -> None:
    if isinstance(x,bool) or not isinstance(x,int) or x<(1 if positive else 0):
        raise ValueError(f"{name} must be a valid integer")


def _json_value(value: Any) -> Any:
    if isinstance(value,Mapping):
        if any(not isinstance(k,str) for k in value):
            raise ValueError("JSON keys must be strings")
        return {k:_json_value(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):
        return [_json_value(x) for x in value]
    if value is None or isinstance(value,(str,bool,int)):
        return value
    if isinstance(value,float) and math.isfinite(value):
        return value
    raise ValueError("control payload must be finite JSON-compatible data")


def _freeze_json(value: Any) -> Any:
    if isinstance(value, Mapping):
        return MappingProxyType({k:_freeze_json(v) for k,v in value.items()})
    if isinstance(value, (tuple,list)):
        return tuple(_freeze_json(x) for x in value)
    return value

def _reject_bulk_payload_fields(value: Any) -> None:
    forbidden = {
        "raw_bytes", "waveform", "image_bytes", "frame_bytes", "tensor_data",
        "biosignal_samples", "neural_samples", "eeg_samples", "eog_samples",
        "emg_samples", "imu_samples", "camera_frames", "video_frames",
        "video_chunk", "audio_pcm", "point_cloud_data", "raw_sensor_samples",
    }
    if isinstance(value, Mapping):
        found = forbidden.intersection(value)
        if found:
            raise ValueError("bulk sensor/media data must use data plane")
        for child in value.values():
            _reject_bulk_payload_fields(child)
    elif isinstance(value, (tuple, list)):
        for child in value:
            _reject_bulk_payload_fields(child)


class MessageKind(str,Enum):
    REQUEST="request"
    RESPONSE="response"
    EVENT="event"
    CANCEL="cancel"


class ControlStatus(str,Enum):
    ACCEPTED="accepted"
    DUPLICATE="duplicate"
    REPLAY="replay"
    EXPIRED="expired"
    UNAUTHENTICATED="unauthenticated"
    PEER_MISMATCH="peer_mismatch"
    CAPABILITY_DENIED="capability_denied"
    TARGET_MISMATCH="target_mismatch"
    BACKPRESSURE="backpressure"
    INVALID="invalid"
    HANDLER_ERROR="handler_error"
    CANCELLED="cancelled"


class ReplayStatus(str,Enum):
    NEW="new"
    DUPLICATE="duplicate"
    CONFLICT="conflict"
    STALE_SEQUENCE="stale_sequence"


@dataclass(frozen=True)
class ControlMessage:
    kind: MessageKind
    message_id: str
    correlation_id: str
    sender_id: str
    target_id: str
    sequence: int
    created_at_ns: int
    expires_at_ns: int
    operation: str
    required_capability: str
    payload: Mapping[str,Any]
    idempotency_key: str|None=None
    reply_to: str|None=None
    schema_version: str=PROTOCOL_VERSION

    def __post_init__(self):
        for name in ("message_id","correlation_id","sender_id","target_id","operation",
                     "required_capability","schema_version"):
            _text(getattr(self,name),name)
        if not isinstance(self.kind,MessageKind):
            raise ValueError("kind must use MessageKind")
        for name in ("sequence","created_at_ns"):
            _uint(getattr(self,name),name)
        _uint(self.expires_at_ns,"expires_at_ns",positive=True)
        if self.expires_at_ns<=self.created_at_ns:
            raise ValueError("message expiry must follow creation")
        if self.schema_version!=PROTOCOL_VERSION:
            raise ValueError("unsupported protocol version")
        for name in ("idempotency_key","reply_to"):
            value=getattr(self,name)
            if value is not None:
                _text(value,name)
        if not isinstance(self.payload,Mapping):
            raise ValueError("payload must be a mapping")
        payload=_json_value(self.payload)
        _reject_bulk_payload_fields(payload)
        object.__setattr__(self,"payload",_freeze_json(payload))

    def to_dict(self) -> dict[str,Any]:
        return {
            "schema_version":self.schema_version,"kind":self.kind.value,
            "message_id":self.message_id,"correlation_id":self.correlation_id,
            "reply_to":self.reply_to,"sender_id":self.sender_id,"target_id":self.target_id,
            "sequence":self.sequence,"created_at_ns":self.created_at_ns,
            "expires_at_ns":self.expires_at_ns,"operation":self.operation,
            "required_capability":self.required_capability,
            "idempotency_key":self.idempotency_key,"payload":_json_value(self.payload),
        }

    @property
    def fingerprint(self) -> str:
        # Idempotency identifies semantic work, not a particular transmission.
        semantic = {
            "sender_id": self.sender_id,
            "target_id": self.target_id,
            "operation": self.operation,
            "required_capability": self.required_capability,
            "payload": _json_value(self.payload),
        }
        raw=json.dumps(semantic,sort_keys=True,separators=(",",":"),allow_nan=False).encode()
        return hashlib.sha256(raw).hexdigest()

    @classmethod
    def from_dict(cls,value: Mapping[str,Any]) -> "ControlMessage":
        expected={"schema_version","kind","message_id","correlation_id","reply_to",
                  "sender_id","target_id","sequence","created_at_ns","expires_at_ns",
                  "operation","required_capability","idempotency_key","payload"}
        if set(value)!=expected:
            raise ValueError("message does not match control.v1 schema")
        return cls(
            kind=MessageKind(value["kind"]),message_id=value["message_id"],
            correlation_id=value["correlation_id"],reply_to=value["reply_to"],
            sender_id=value["sender_id"],target_id=value["target_id"],
            sequence=value["sequence"],created_at_ns=value["created_at_ns"],
            expires_at_ns=value["expires_at_ns"],operation=value["operation"],
            required_capability=value["required_capability"],payload=value["payload"],
            idempotency_key=value["idempotency_key"],schema_version=value["schema_version"],
        )


class LengthPrefixedJSONCodec:
    def __init__(self,*,max_frame_bytes: int=64*1024):
        _uint(max_frame_bytes,"max_frame_bytes",positive=True)
        self.max_frame_bytes=max_frame_bytes

    def encode(self,message: ControlMessage) -> bytes:
        body=json.dumps(message.to_dict(),sort_keys=True,separators=(",",":"),
                        ensure_ascii=False,allow_nan=False).encode("utf-8")
        if len(body)>self.max_frame_bytes:
            raise ValueError("control frame exceeds size limit")
        return struct.pack("!I",len(body))+body

    def decode_body(self,body: bytes) -> ControlMessage:
        if len(body)>self.max_frame_bytes:
            raise ValueError("control frame exceeds size limit")
        try:
            data=json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError,json.JSONDecodeError) as exc:
            raise ValueError("invalid UTF-8 JSON control frame") from exc
        if not isinstance(data,dict):
            raise ValueError("control frame root must be an object")
        return ControlMessage.from_dict(data)

    async def read(self,reader: asyncio.StreamReader) -> ControlMessage|None:
        try:
            header=await reader.readexactly(4)
        except asyncio.IncompleteReadError as exc:
            if not exc.partial:
                return None
            raise ValueError("truncated frame header") from exc
        size=struct.unpack("!I",header)[0]
        if size<2 or size>self.max_frame_bytes:
            raise ValueError("invalid control frame length")
        try:
            body=await reader.readexactly(size)
        except asyncio.IncompleteReadError as exc:
            raise ValueError("truncated control frame") from exc
        return self.decode_body(body)

    async def write(self,writer: asyncio.StreamWriter,message: ControlMessage) -> None:
        writer.write(self.encode(message))
        await writer.drain()


@dataclass(frozen=True)
class AuthenticatedPeer:
    peer_id: str
    capabilities: frozenset[str]
    identity_ref: str
    valid_until_ns: int
    transport_security: str

    def __post_init__(self):
        for name in ("peer_id","identity_ref","transport_security"):
            _text(getattr(self,name),name)
        _uint(self.valid_until_ns,"valid_until_ns",positive=True)
        caps=frozenset(self.capabilities)
        if any(not isinstance(x,str) or not x.strip() for x in caps):
            raise ValueError("peer capabilities must be non-empty strings")
        object.__setattr__(self,"capabilities",caps)


@dataclass(frozen=True)
class ReplayDecision:
    status: ReplayStatus
    cached_response: ControlMessage|None=None


class ReplayGuard:
    """Monotonic sequence plus idempotency ledger. Persist it in deployment."""
    def __init__(self,*,max_entries: int=100_000):
        _uint(max_entries,"max_entries",positive=True)
        self.max_entries=max_entries
        self._sequences: dict[tuple[str,str],int]={}
        self._requests: dict[tuple[str,str],tuple[str,ControlMessage|None]]={}
        self._lock=asyncio.Lock()

    async def check(self,peer_id: str,message: ControlMessage) -> ReplayDecision:
        sequence_key=(peer_id,message.sender_id)
        async with self._lock:
            if message.idempotency_key is not None:
                key=(peer_id,message.idempotency_key)
                previous=self._requests.get(key)
                if previous is not None:
                    if previous[0]!=message.fingerprint:
                        return ReplayDecision(ReplayStatus.CONFLICT)
                    # A semantically identical retry consumes its sequence number.
                    self._sequences[sequence_key] = max(
                        self._sequences.get(sequence_key, -1), message.sequence
                    )
                    return ReplayDecision(ReplayStatus.DUPLICATE,previous[1])
            previous_sequence=self._sequences.get(sequence_key,-1)
            if message.sequence<=previous_sequence:
                return ReplayDecision(ReplayStatus.STALE_SEQUENCE)
            if message.idempotency_key is not None and len(self._requests)>=self.max_entries:
                raise OverflowError("idempotency ledger is full")
            self._sequences[sequence_key]=message.sequence
            if message.idempotency_key is not None:
                self._requests[(peer_id,message.idempotency_key)]=(message.fingerprint,None)
            return ReplayDecision(ReplayStatus.NEW)

    async def cache_response(self,peer_id: str,key: str,response: ControlMessage) -> None:
        async with self._lock:
            prior=self._requests.get((peer_id,key))
            if prior is None:
                raise KeyError("idempotency key has not been registered")
            self._requests[(peer_id,key)]=(prior[0],response)


PeerAuthenticator=Callable[[asyncio.StreamReader,asyncio.StreamWriter],Awaitable[AuthenticatedPeer]]
ControlHandler=Callable[[AuthenticatedPeer,ControlMessage],Awaitable[Mapping[str,Any]]]


class AsyncControlServer:
    """Concurrent, bounded server; peer identity is injected by the platform."""
    def __init__(self,*,node_id: str,authenticator: PeerAuthenticator,handler: ControlHandler,
                 host: str|None=None,port: int|None=None,unix_path: str|None=None,
                 ssl_context=None,max_frame_bytes: int=64*1024,max_in_flight: int=64,
                 response_ttl_ns: int=2_000_000_000,clock_ns: Callable[[],int]=time.monotonic_ns,
                 replay_guard: ReplayGuard|None=None):
        _text(node_id,"node_id")
        if not callable(authenticator) or not callable(handler):
            raise ValueError("authenticator and handler are mandatory")
        if (unix_path is None)==(host is None or port is None):
            raise ValueError("configure exactly one of unix_path or host+port")
        if unix_path is not None and ssl_context is not None:
            raise ValueError("Unix sockets use host OS peer credentials")
        _uint(max_in_flight,"max_in_flight",positive=True)
        _uint(response_ttl_ns,"response_ttl_ns",positive=True)
        self.node_id=node_id
        self.authenticator=authenticator
        self.handler=handler
        self.host,self.port,self.unix_path=host,port,unix_path
        self.ssl_context=ssl_context
        self.codec=LengthPrefixedJSONCodec(max_frame_bytes=max_frame_bytes)
        self.max_in_flight=max_in_flight
        self.response_ttl_ns=response_ttl_ns
        self.clock_ns=clock_ns
        self.replay=replay_guard or ReplayGuard()
        self._server: asyncio.AbstractServer|None=None
        self._semaphore=asyncio.Semaphore(max_in_flight)
        self._tasks: dict[tuple[str,str],asyncio.Task]={}

    async def start(self) -> None:
        if self._server is not None:
            raise RuntimeError("server already started")
        if self.unix_path is not None:
            self._server=await asyncio.start_unix_server(self._handle,self.unix_path)
        else:
            self._server=await asyncio.start_server(self._handle,self.host,self.port,ssl=self.ssl_context)

    async def close(self) -> None:
        if self._server is not None:
            self._server.close()
            await self._server.wait_closed()
            self._server=None
        tasks=tuple(self._tasks.values())
        for task in tasks:
            task.cancel()
        if tasks:
            await asyncio.gather(*tasks,return_exceptions=True)

    async def serve_forever(self) -> None:
        if self._server is None:
            raise RuntimeError("start server first")
        async with self._server:
            await self._server.serve_forever()

    def _response(self,peer: AuthenticatedPeer,request: ControlMessage,
                  status: ControlStatus,payload: Mapping[str,Any]) -> ControlMessage:
        now=self.clock_ns()
        return ControlMessage(
            kind=MessageKind.RESPONSE,message_id="response:"+request.message_id,
            correlation_id=request.correlation_id,reply_to=request.message_id,
            sender_id=self.node_id,target_id=peer.peer_id,sequence=request.sequence,
            created_at_ns=now,expires_at_ns=now+self.response_ttl_ns,
            operation=request.operation,required_capability="control.receive.response",
            idempotency_key=request.idempotency_key,payload={"status":status.value,**dict(payload)},
        )

    async def _write(self,writer,lock,response):
        async with lock:
            await self.codec.write(writer,response)

    async def _execute(self,peer,request,writer,write_lock):
        key=(peer.peer_id,request.correlation_id)
        try:
            async with self._semaphore:
                result=await self.handler(peer,request)
                if not isinstance(result,Mapping):
                    raise TypeError("handler must return a mapping")
                response=self._response(peer,request,ControlStatus.ACCEPTED,result)
        except asyncio.CancelledError:
            response=self._response(peer,request,ControlStatus.CANCELLED,{"reason":"operation cancelled"})
            if request.idempotency_key:
                await self.replay.cache_response(peer.peer_id,request.idempotency_key,response)
            await self._write(writer,write_lock,response)
            raise
        except Exception as exc:
            response=self._response(peer,request,ControlStatus.HANDLER_ERROR,{"error_type":type(exc).__name__})
            if request.idempotency_key:
                await self.replay.cache_response(peer.peer_id,request.idempotency_key,response)
            await self._write(writer,write_lock,response)
        else:
            if request.idempotency_key:
                await self.replay.cache_response(peer.peer_id,request.idempotency_key,response)
            await self._write(writer,write_lock,response)
        finally:
            self._tasks.pop(key,None)

    async def _handle(self,reader: asyncio.StreamReader,writer: asyncio.StreamWriter) -> None:
        peer=None
        write_lock=asyncio.Lock()
        owned_tasks=set()
        try:
            peer=await self.authenticator(reader,writer)
            if not isinstance(peer,AuthenticatedPeer):
                raise PermissionError("peer authenticator returned invalid result")
            while True:
                message=await self.codec.read(reader)
                if message is None:
                    break
                now=self.clock_ns()
                if now>=peer.valid_until_ns:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.UNAUTHENTICATED,{}))
                    break
                if message.sender_id!=peer.peer_id:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.PEER_MISMATCH,{}))
                    continue
                if message.target_id not in {self.node_id,"broadcast.control"}:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.TARGET_MISMATCH,{}))
                    continue
                if now<message.created_at_ns or now>=message.expires_at_ns:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.EXPIRED,{}))
                    continue
                if message.kind not in {MessageKind.REQUEST,MessageKind.EVENT,MessageKind.CANCEL}:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.INVALID,{}))
                    continue
                if message.required_capability not in peer.capabilities:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.CAPABILITY_DENIED,{}))
                    continue
                try:
                    replay=await self.replay.check(peer.peer_id,message)
                except OverflowError:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.BACKPRESSURE,{}))
                    continue
                if replay.status is ReplayStatus.CONFLICT:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.INVALID,{"reason":"idempotency key content conflict"}))
                    continue
                if replay.status is ReplayStatus.STALE_SEQUENCE:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.REPLAY,{}))
                    continue
                if replay.status is ReplayStatus.DUPLICATE:
                    if replay.cached_response is not None:
                        response=self._response(peer,message,ControlStatus.ACCEPTED,
                                                dict(replay.cached_response.payload))
                    else:
                        response=self._response(peer,message,ControlStatus.DUPLICATE,{"reason":"request in progress"})
                    await self._write(writer,write_lock,response)
                    continue
                if message.kind is MessageKind.CANCEL:
                    task=self._tasks.get((peer.peer_id,message.correlation_id))
                    cancelled=bool(task and not task.done())
                    if task and cancelled:
                        task.cancel()
                    await self._write(writer,write_lock,self._response(
                        peer,message,ControlStatus.ACCEPTED,
                        {"cancelled":cancelled},
                    ))
                    continue
                task_key=(peer.peer_id,message.correlation_id)
                if task_key in self._tasks:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.INVALID,{"reason":"correlation_id already active for peer"}))
                    continue
                if len(self._tasks)>=self.max_in_flight:
                    await self._write(writer,write_lock,self._response(peer,message,ControlStatus.BACKPRESSURE,{}))
                    continue
                task=asyncio.create_task(self._execute(peer,message,writer,write_lock))
                self._tasks[task_key]=task
                owned_tasks.add(task)
        except (PermissionError,ValueError,ConnectionError,asyncio.IncompleteReadError):
            pass
        finally:
            for task in owned_tasks:
                if not task.done():
                    task.cancel()
            if owned_tasks:
                await asyncio.gather(*owned_tasks,return_exceptions=True)
            writer.close()
            try:
                await writer.wait_closed()
            except (ConnectionError,RuntimeError):
                pass


__all__=["PROTOCOL_VERSION","MessageKind","ControlStatus","ReplayStatus",
         "ControlMessage","LengthPrefixedJSONCodec","AuthenticatedPeer",
         "ReplayDecision","ReplayGuard","AsyncControlServer"]
