import grpc
import logging
import queue
import threading
import time
from client.codec import build_payload, parse_payload
from gen import nacos_grpc_service_pb2_grpc as grpc_stubs
from gen.common import common_pb2

logger = logging.getLogger(__name__)


class Connection:
    def __init__(self, server_addr: str):
        self.channel = grpc.insecure_channel(server_addr, options=[
            ('grpc.keepalive_time_ms', 60000),
            ('grpc.keepalive_timeout_ms', 20000),
            ('grpc.keepalive_permit_without_calls', 1),
            ('grpc.max_receive_message_length', 100 * 1024 * 1024),
        ])
        self.request_stub = grpc_stubs.RequestStub(self.channel)
        self.bi_stream = None
        self.connection_id = ""
        self._push_handler = None
        self._lock = threading.Lock()
        self._setup_done = threading.Event()

        # Step 1: ServerCheck
        self._server_check()

        # Step 2: Open BiStream
        self._send_queue = queue.Queue()
        bi_stub = grpc_stubs.BiRequestStreamStub(self.channel)
        self.bi_stream = bi_stub.requestBiStream(self._request_iterator())

        # Step 3: Start receiver thread
        self._receiver_thread = threading.Thread(target=self._receive_bi_stream, daemon=True)
        self._receiver_thread.start()

        # Step 4: ConnectionSetup
        self._connection_setup()

        # Step 5: Wait for SetupAck
        if not self._setup_done.wait(timeout=5.0):
            logger.warning("SetupAck handshake timeout, proceeding anyway")
        else:
            logger.info("SetupAck handshake completed")

        time.sleep(0.5)  # Give server time to register connection

    def _request_iterator(self):
        """Yields Payload messages from the send queue."""
        while True:
            payload = self._send_queue.get()
            if payload is None:
                return
            yield payload

    def _server_check(self):
        req = common_pb2.ServerCheckRequest()
        payload = build_payload(req, "ServerCheckRequest")
        resp = self.request_stub.request(payload)
        msg, _ = parse_payload(resp)
        self.connection_id = msg.connectionId
        logger.info(f"ServerCheck OK, connectionId={self.connection_id}")

    def _connection_setup(self):
        req = common_pb2.ConnectionSetupRequest(
            clientVersion="nacos-proto-validation-python/1.0",
            labels={"source": "proto-validation", "module": "naming"},
            abilityTable={},
        )
        payload = build_payload(req, "ConnectionSetupRequest")
        self._send_queue.put(payload)

    def bi_stream_send(self, payload):
        self._send_queue.put(payload)

    def _receive_bi_stream(self):
        try:
            for payload in self.bi_stream:
                try:
                    msg, type_name = parse_payload(payload)
                except ValueError as e:
                    logger.warning(f"BiStream parse error: {e}")
                    type_name = payload.metadata.type
                    if type_name == "SetupAckRequest":
                        self._reply_setup_ack(payload)
                    continue

                if type_name == "SetupAckRequest":
                    logger.info("Received SetupAckRequest, replying SetupAckResponse")
                    self._reply_setup_ack(payload)
                elif type_name == "ClientDetectionRequest":
                    logger.info("Received ClientDetectionRequest, replying")
                    self._reply_client_detection(msg)
                elif type_name == "ConnectResetRequest":
                    logger.info("Received ConnectResetRequest (log only)")
                elif type_name == "HealthCheckRequest":
                    logger.info("Received HealthCheckRequest (ignored)")
                else:
                    with self._lock:
                        handler = self._push_handler
                    if handler:
                        handler(type_name, msg)
                    else:
                        logger.info(f"Received push: {type_name}")
        except grpc.RpcError as e:
            logger.info(f"BiStream ended: {e}")

    def _reply_setup_ack(self, req_payload):
        request_id = self._extract_request_id(req_payload)
        resp = common_pb2.SetupAckResponse(resultCode=200, requestId=request_id)
        payload = build_payload(resp, "SetupAckResponse")
        self._send_queue.put(payload)
        self._setup_done.set()

    def _reply_client_detection(self, msg):
        request_id = getattr(msg, "requestId", "")
        resp = common_pb2.HealthCheckResponse(resultCode=200, requestId=request_id)
        payload = build_payload(resp, "ClientDetectionResponse")
        self._send_queue.put(payload)

    def _extract_request_id(self, payload) -> str:
        try:
            from google.protobuf.json_format import Parse
            msg = common_pb2.HealthCheckRequest()
            Parse(payload.body.value.decode("utf-8"), msg, ignore_unknown_fields=True)
            return msg.requestId
        except Exception:
            return ""

    def set_push_handler(self, handler):
        with self._lock:
            self._push_handler = handler

    def close(self):
        self._send_queue.put(None)  # signal iterator to stop
        self.channel.close()
