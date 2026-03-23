from client.codec import build_payload, parse_payload
from client.connection import Connection


class NacosClient:
    def __init__(self, server_addr: str):
        self.conn = Connection(server_addr)

    @property
    def connection_id(self) -> str:
        return self.conn.connection_id

    def unary_request(self, msg, type_name: str):
        payload = build_payload(msg, type_name)
        resp = self.conn.request_stub.request(payload)
        result, resp_type = parse_payload(resp)
        if resp_type == "ErrorResponse":
            raise RuntimeError(f"Server error: {result}")
        return result

    def wait_for_push(self, target_type: str, callback):
        def handler(type_name, msg):
            if type_name == target_type:
                callback(msg)
        self.conn.set_push_handler(handler)

    def close(self):
        self.conn.close()
