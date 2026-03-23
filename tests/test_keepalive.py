"""Test that ephemeral instance registration stays alive via BiStream heartbeat.

Validates that gRPC keepalive + ClientDetectionRequest/Response keeps the
connection alive and the ephemeral instance registered.
"""
import time
import logging
from gen.naming import naming_request_pb2 as naming_req
from gen.naming import instance_pb2

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

SERVICE_NAME = "py-proto-test-keepalive"
INSTANCE_IP = "192.168.1.250"
INSTANCE_PORT = 8888
KEEPALIVE_DURATION = 60  # seconds


def test_registration_keepalive(nacos_client):
    """Register an ephemeral instance and verify it stays alive for 60s.

    This catches the issue where BiStream drops due to missing gRPC keepalive
    or incorrect ClientDetectionResponse, causing ephemeral instances to be
    deregistered by the server.
    """
    # Register
    reg = naming_req.InstanceRequest(
        namespace="public",
        serviceName=SERVICE_NAME,
        groupName="DEFAULT_GROUP",
        type="registerInstance",
        instance=instance_pb2.Instance(
            ip=INSTANCE_IP,
            port=INSTANCE_PORT,
            weight=1.0,
            healthy=True,
            enabled=True,
            ephemeral=True,
            clusterName="DEFAULT",
            serviceName=SERVICE_NAME,
            metadata={"lang": "python", "test": "keepalive"},
        ),
    )
    resp = nacos_client.unary_request(reg, "InstanceRequest")
    assert resp.resultCode == 200
    logger.info(f"Instance registered: {INSTANCE_IP}:{INSTANCE_PORT}")

    # Poll every 10 seconds to verify instance + BiStream stay alive
    checks = KEEPALIVE_DURATION // 10
    for i in range(checks):
        time.sleep(10)
        elapsed = (i + 1) * 10

        query = naming_req.ServiceQueryRequest(
            namespace="public",
            serviceName=SERVICE_NAME,
            groupName="DEFAULT_GROUP",
            cluster="DEFAULT",
        )
        query_resp = nacos_client.unary_request(query, "ServiceQueryRequest")

        hosts = query_resp.serviceInfo.hosts if query_resp.serviceInfo else []
        found = any(h.ip == INSTANCE_IP and h.port == INSTANCE_PORT for h in hosts)
        bistream_alive = nacos_client.conn._receiver_thread.is_alive()

        logger.info(f"[{elapsed}s] instance={found}, bistream={bistream_alive}")
        assert found, (
            f"Instance {INSTANCE_IP}:{INSTANCE_PORT} disappeared after {elapsed}s! "
            f"Hosts: [{', '.join(f'{h.ip}:{h.port}' for h in hosts)}]"
        )
        assert bistream_alive, f"BiStream thread died after {elapsed}s!"

    logger.info(f"Instance stayed alive for {KEEPALIVE_DURATION}s - PASSED")
