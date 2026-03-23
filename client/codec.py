import json
import socket
from google.protobuf.json_format import MessageToJson, Parse
from google.protobuf import any_pb2
from gen import nacos_grpc_service_pb2 as pb
from gen.common import common_pb2
from gen.config import config_request_pb2, config_response_pb2
from gen.naming import naming_request_pb2, naming_response_pb2, instance_pb2


# type name -> protobuf message class
TYPE_REGISTRY = {
    # Common
    "ServerCheckResponse": common_pb2.ServerCheckResponse,
    "SetupAckRequest": common_pb2.SetupAckRequest,
    "HealthCheckRequest": common_pb2.HealthCheckRequest,
    "ConnectResetRequest": common_pb2.ConnectResetRequest,
    "ErrorResponse": common_pb2.ErrorResponse,
    "ClientDetectionRequest": common_pb2.HealthCheckRequest,  # empty body, reuse
    # Config
    "ConfigQueryResponse": config_response_pb2.ConfigQueryResponse,
    "ConfigPublishResponse": config_response_pb2.ConfigPublishResponse,
    "ConfigRemoveResponse": config_response_pb2.ConfigRemoveResponse,
    "ConfigChangeBatchListenResponse": config_response_pb2.ConfigChangeBatchListenResponse,
    "ConfigChangeNotifyRequest": config_request_pb2.ConfigChangeNotifyRequest,
    # Naming
    "InstanceResponse": naming_response_pb2.InstanceResponse,
    "SubscribeServiceResponse": naming_response_pb2.SubscribeServiceResponse,
    "QueryServiceResponse": naming_response_pb2.QueryServiceResponse,
}


def build_payload(msg, type_name: str) -> pb.Payload:
    """Serialize a protobuf message into a Nacos Payload."""
    json_str = MessageToJson(
        msg,
        always_print_fields_with_no_presence=True,
        preserving_proto_field_name=True,
    )
    return pb.Payload(
        metadata=pb.Metadata(type=type_name, clientIp=_local_ip(), headers={}),
        body=any_pb2.Any(value=json_str.encode("utf-8")),
    )


def parse_payload(payload: pb.Payload):
    """Deserialize a Nacos Payload into a protobuf message."""
    type_name = payload.metadata.type
    cls = TYPE_REGISTRY.get(type_name)
    if cls is None:
        raise ValueError(f"Unknown type: {type_name}")
    msg = cls()
    Parse(payload.body.value.decode("utf-8"), msg, ignore_unknown_fields=True)
    return msg, type_name


def _local_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"
