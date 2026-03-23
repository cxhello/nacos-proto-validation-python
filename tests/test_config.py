import time
import threading
from gen.config import config_request_pb2 as config_req
from gen.config import config_response_pb2 as config_resp


def test_config_publish(nacos_client):
    req = config_req.ConfigPublishRequest(
        dataId="py-proto-test.yaml",
        group="DEFAULT_GROUP",
        tenant="",
        content="server:\n  port: 8080",
        additionMap={"type": "yaml"},
    )
    resp = nacos_client.unary_request(req, "ConfigPublishRequest")
    assert resp.resultCode == 200


def test_config_query(nacos_client):
    # Publish first
    pub = config_req.ConfigPublishRequest(
        dataId="py-proto-test.yaml", group="DEFAULT_GROUP",
        content="server:\n  port: 9090",
    )
    nacos_client.unary_request(pub, "ConfigPublishRequest")
    time.sleep(1)

    # Query
    req = config_req.ConfigQueryRequest(
        dataId="py-proto-test.yaml", group="DEFAULT_GROUP",
    )
    resp = nacos_client.unary_request(req, "ConfigQueryRequest")
    assert resp.content == "server:\n  port: 9090"
    assert resp.lastModified > 0


def test_config_remove(nacos_client):
    # Publish first
    pub = config_req.ConfigPublishRequest(
        dataId="py-proto-test-remove.yaml", group="DEFAULT_GROUP",
        content="to-be-removed",
    )
    nacos_client.unary_request(pub, "ConfigPublishRequest")
    time.sleep(1)

    # Remove
    req = config_req.ConfigRemoveRequest(
        dataId="py-proto-test-remove.yaml", group="DEFAULT_GROUP",
    )
    resp = nacos_client.unary_request(req, "ConfigRemoveRequest")
    assert resp.resultCode == 200


def test_config_listen(nacos_client):
    from client.nacos_client import NacosClient

    # Publish initial config
    pub = config_req.ConfigPublishRequest(
        dataId="py-proto-test-listen.yaml", group="DEFAULT_GROUP",
        content="version: 1",
    )
    nacos_client.unary_request(pub, "ConfigPublishRequest")
    time.sleep(1)

    # Send BatchListen
    listen_req = config_req.ConfigBatchListenRequest(
        listen=True,
        configListenContexts=[
            config_req.ConfigListenContext(
                dataId="py-proto-test-listen.yaml", group="DEFAULT_GROUP", md5="",
            ),
        ],
    )
    resp = nacos_client.unary_request(listen_req, "ConfigBatchListenRequest")
    assert isinstance(resp, config_resp.ConfigChangeBatchListenResponse)

    # Set up push receiver
    received = threading.Event()
    notify_msg = [None]

    def on_push(msg):
        notify_msg[0] = msg
        received.set()

    nacos_client.wait_for_push("ConfigChangeNotifyRequest", on_push)

    # Modify config from another connection to trigger push
    c2 = NacosClient("127.0.0.1:9848")
    pub2 = config_req.ConfigPublishRequest(
        dataId="py-proto-test-listen.yaml", group="DEFAULT_GROUP",
        content="version: 2",
    )
    c2.unary_request(pub2, "ConfigPublishRequest")
    c2.close()

    # Wait for push
    assert received.wait(timeout=10), "Timeout waiting for ConfigChangeNotifyRequest"
    assert notify_msg[0].dataId == "py-proto-test-listen.yaml"
