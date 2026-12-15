import json

MAX_MESSAGE_BYTES = 16 * 1024 * 1024

def encode_message(payload: dict) -> bytes:
    return (json.dumps(payload, ensure_ascii=False, default=str) + "\n").encode("utf-8")

def decode_message(line: bytes) -> dict:
    if len(line) > MAX_MESSAGE_BYTES:
        raise ValueError("Thông điệp vượt quá giới hạn 16 MB")
    obj = json.loads(line.decode("utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("Thông điệp phải là JSON object")
    return obj
