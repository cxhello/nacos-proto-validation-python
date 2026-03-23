def test_connection_handshake(nacos_client):
    assert nacos_client.connection_id != ""
    print(f"Connection established, connectionId={nacos_client.connection_id}")
