# Nacos Proto Python Validation

End-to-end validation that Python's protobuf `MessageToJson` produces JSON fully compatible with Nacos Server (Jackson).

Related: [nacos#14683 - Multi-language SDK Proto Unification](https://github.com/alibaba/nacos/issues/14683)

## Prerequisites

- Python 3.10+
- Nacos Server running on `127.0.0.1:9848` (gRPC port)

## Quick Start

```bash
git clone --recurse-submodules https://github.com/cxhello/nacos-proto-validation-python.git
cd nacos-proto-validation-python
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
make generate
PYTHONPATH=. pytest -v tests/
```

> If you already cloned without `--recurse-submodules`, run `git submodule update --init` to fetch the proto definitions.

## Test Results

| Category   | Test                      | Status |
|------------|---------------------------|--------|
| Connection | Handshake (ServerCheck → BiStream → SetupAck) | ✅ PASS |
| Config     | Publish                   | ✅ PASS |
| Config     | Query                     | ✅ PASS |
| Config     | Remove                    | ✅ PASS |
| Config     | Listen + Push Notification | ✅ PASS |
| Naming     | Instance Register         | ✅ PASS |
| Naming     | Service Query             | ✅ PASS |
| Naming     | Instance Deregister       | ✅ PASS |
| Naming     | Subscribe                 | ✅ PASS |
| Zero-value | boolean false emitted     | ✅ PASS |
| Zero-value | int zero emitted          | ✅ PASS |
| Zero-value | empty map emitted         | ✅ PASS |
| Zero-value | protojson comparison      | ✅ PASS |
| Keepalive  | 60s registration survival | ✅ PASS |

**14/14 tests passed** — Python `protobuf.json_format.MessageToJson` with `always_print_fields_with_no_presence=True` is fully compatible with Nacos Server's Jackson-based JSON deserialization.

## Key Finding

Python protobuf v5+/v6 renamed the parameter from `including_default_value_fields` to `always_print_fields_with_no_presence`. With this flag enabled, zero-value fields (boolean false, int 0, empty maps) are correctly serialized, ensuring wire compatibility with the Nacos Server.

## Architecture

```
client/
├── codec.py          # MessageToJson/Parse + type registry
├── connection.py     # gRPC connection + handshake + heartbeat
└── nacos_client.py   # High-level unary_request / wait_for_push

tests/
├── test_connection.py   # Handshake validation
├── test_config.py       # Config CRUD + Listen
├── test_naming.py       # Naming Register/Deregister/Query/Subscribe
├── test_zero_values.py  # Zero-value edge cases
└── test_keepalive.py    # Ephemeral instance registration survival
```
