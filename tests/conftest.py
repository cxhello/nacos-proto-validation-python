import pytest
from client.nacos_client import NacosClient

NACOS_ADDR = "127.0.0.1:9848"


@pytest.fixture
def nacos_client():
    client = NacosClient(NACOS_ADDR)
    yield client
    client.close()
