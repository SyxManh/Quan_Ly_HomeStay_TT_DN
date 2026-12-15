import socket
import uuid
import json
from common.protocol import encode_message, decode_message, MAX_MESSAGE_BYTES

class TCPClient:
    def __init__(self, host="127.0.0.1", port=6000):
        self.host=host
        self.port=int(port)
        self.sock=None
        self.reader=None
        self.token=None

    def connect(self):
        self.sock=socket.create_connection((self.host,self.port),timeout=10)
        self.sock.settimeout(10)
        self.reader=self.sock.makefile("rb")

    def send(self, action, data=None):
        if not self.sock:
            raise ConnectionError("Chưa kết nối Server")
        request_id=str(uuid.uuid4())
        payload={"request_id":request_id,"action":action,"token":self.token,"data":data or {}}
        self.sock.sendall(encode_message(payload))
        while True:
            line=self.reader.readline(MAX_MESSAGE_BYTES+1)
            if not line:
                raise ConnectionError("Server đã ngắt kết nối")
            response=decode_message(line)
            if response.get("event"):
                print("\\n[THÔNG BÁO]",response.get("event"),response.get("data"))
                continue
            if response.get("request_id")==request_id:
                return response

    def close(self):
        try:
            if self.reader: self.reader.close()
        finally:
            if self.sock: self.sock.close()
            self.reader=None
            self.sock=None
