import json
from google.protobuf.json_format import MessageToJson
from gen.config import config_request_pb2 as config_req
from gen.naming import naming_request_pb2 as naming_req
from gen.naming import instance_pb2


def test_boolean_false_emitted():
    """ephemeral=false must appear in JSON (persistent instance)."""
    inst = instance_pb2.Instance(
        ip="192.168.1.1", port=8080, weight=1.0,
        healthy=True, enabled=True, ephemeral=False,
    )
    json_str = MessageToJson(inst, always_print_fields_with_no_presence=True,
                              preserving_proto_field_name=True)
    data = json.loads(json_str)
    assert "ephemeral" in data, f"ephemeral missing from JSON: {json_str}"
    assert data["ephemeral"] is False, f"ephemeral should be false: {data['ephemeral']}"


def test_int_zero_emitted():
    """port=0 must appear in JSON."""
    inst = instance_pb2.Instance(
        ip="192.168.1.1", port=0, weight=1.0, ephemeral=True,
    )
    json_str = MessageToJson(inst, always_print_fields_with_no_presence=True,
                              preserving_proto_field_name=True)
    data = json.loads(json_str)
    assert "port" in data, f"port missing from JSON: {json_str}"
    assert data["port"] == 0, f"port should be 0: {data['port']}"


def test_empty_map_emitted():
    """Empty map should appear as {} in JSON."""
    req = config_req.ConfigPublishRequest(
        dataId="test", group="DEFAULT_GROUP", content="test",
        additionMap={},
    )
    json_str = MessageToJson(req, always_print_fields_with_no_presence=True,
                              preserving_proto_field_name=True)
    data = json.loads(json_str)
    assert "additionMap" in data, f"additionMap missing from JSON: {json_str}"
    assert data["additionMap"] == {}, f"additionMap should be empty: {data['additionMap']}"


def test_protojson_vs_json_comparison():
    """Print side-by-side comparison for manual review (always passes)."""
    inst = instance_pb2.Instance(
        ip="192.168.1.1", port=8080, weight=1.0,
        healthy=True, enabled=True, ephemeral=False,
    )
    pj_with = MessageToJson(inst, always_print_fields_with_no_presence=True,
                             preserving_proto_field_name=True)
    pj_without = MessageToJson(inst, always_print_fields_with_no_presence=False,
                                preserving_proto_field_name=True)
    print(f"\nprotojson(default_values=True):  {pj_with}")
    print(f"protojson(default_values=False): {pj_without}")
    # Verify the critical difference
    with_data = json.loads(pj_with)
    without_data = json.loads(pj_without)
    assert "ephemeral" in with_data
    assert "ephemeral" not in without_data  # omitted when false + no default emission
