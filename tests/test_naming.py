import time
from gen.naming import naming_request_pb2 as naming_req
from gen.naming import naming_response_pb2 as naming_resp
from gen.naming import instance_pb2


def test_instance_register(nacos_client):
    req = naming_req.InstanceRequest(
        namespace="public",
        serviceName="py-proto-test-service",
        groupName="DEFAULT_GROUP",
        type="registerInstance",
        instance=instance_pb2.Instance(
            ip="192.168.1.200",
            port=8080,
            weight=1.0,
            healthy=True,
            enabled=True,
            ephemeral=True,
            clusterName="DEFAULT",
            serviceName="py-proto-test-service",
            metadata={"version": "1.0", "lang": "python"},
        ),
    )
    resp = nacos_client.unary_request(req, "InstanceRequest")
    assert resp.resultCode == 200


def test_service_query(nacos_client):
    # Register first
    reg = naming_req.InstanceRequest(
        namespace="public", serviceName="py-proto-test-query", groupName="DEFAULT_GROUP",
        type="registerInstance",
        instance=instance_pb2.Instance(
            ip="192.168.1.201", port=8081, weight=1.0,
            healthy=True, enabled=True, ephemeral=True, clusterName="DEFAULT",
        ),
    )
    nacos_client.unary_request(reg, "InstanceRequest")
    time.sleep(1)

    # Query
    req = naming_req.ServiceQueryRequest(
        namespace="public", serviceName="py-proto-test-query",
        groupName="DEFAULT_GROUP", cluster="DEFAULT",
    )
    resp = nacos_client.unary_request(req, "ServiceQueryRequest")
    assert resp.serviceInfo is not None
    assert resp.serviceInfo.name != ""


def test_instance_deregister(nacos_client):
    # Register first
    reg = naming_req.InstanceRequest(
        namespace="public", serviceName="py-proto-test-dereg", groupName="DEFAULT_GROUP",
        type="registerInstance",
        instance=instance_pb2.Instance(
            ip="192.168.1.202", port=8082, weight=1.0,
            healthy=True, enabled=True, ephemeral=True, clusterName="DEFAULT",
        ),
    )
    nacos_client.unary_request(reg, "InstanceRequest")
    time.sleep(1)

    # Deregister
    dereg = naming_req.InstanceRequest(
        namespace="public", serviceName="py-proto-test-dereg", groupName="DEFAULT_GROUP",
        type="deregisterInstance",
        instance=instance_pb2.Instance(
            ip="192.168.1.202", port=8082, ephemeral=True, clusterName="DEFAULT",
        ),
    )
    resp = nacos_client.unary_request(dereg, "InstanceRequest")
    assert resp.resultCode == 200


def test_subscribe(nacos_client):
    # Register first
    reg = naming_req.InstanceRequest(
        namespace="public", serviceName="py-proto-test-sub", groupName="DEFAULT_GROUP",
        type="registerInstance",
        instance=instance_pb2.Instance(
            ip="192.168.1.203", port=8083, weight=1.0,
            healthy=True, enabled=True, ephemeral=True, clusterName="DEFAULT",
        ),
    )
    nacos_client.unary_request(reg, "InstanceRequest")
    time.sleep(1)

    # Subscribe
    req = naming_req.SubscribeServiceRequest(
        namespace="public", serviceName="py-proto-test-sub",
        groupName="DEFAULT_GROUP", subscribe=True, clusters="",
    )
    resp = nacos_client.unary_request(req, "SubscribeServiceRequest")
    assert resp.serviceInfo is not None
    assert len(resp.serviceInfo.hosts) > 0
