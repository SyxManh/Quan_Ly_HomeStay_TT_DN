import socketserver
import json
import logging
import socket
import time
import uuid
from common.protocol import decode_message, encode_message, MAX_MESSAGE_BYTES
from server.core.router import dispatch, ROUTES
from server.core.errors import AppError

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")

def describe_listener(address):
    host, port = address[:2]
    summary = f"TCP socket {host}:{port}"
    if host == "0.0.0.0":
        try:
            ips = sorted({row[4][0] for row in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)})
        except OSError:
            ips = []
        candidates = [f"{ip}:{port}" for ip in ips if not ip.startswith("127.")]
        summary += " | IP máy để Client thử kết nối: " + (", ".join(candidates) or "xem IPv4 bằng ipconfig")
        summary += " | Cùng máy: 127.0.0.1:" + str(port)
    return summary

def log_request_id(value):
    try:
        return str(uuid.UUID(str(value)))
    except (ValueError, TypeError, AttributeError):
        return "-"

class ClientHandler(socketserver.StreamRequestHandler):
    def on_request_processed(self):
        pass

    def handle(self):
        peer = f"{self.client_address[0]}:{self.client_address[1]}"
        logging.info("Client kết nối: %s", peer)
        try:
            while True:
                line = self.rfile.readline(MAX_MESSAGE_BYTES + 1)
                if not line:
                    break
                started = time.perf_counter()
                request_id = None
                action = "INVALID"
                close_after = len(line) > MAX_MESSAGE_BYTES or not line.endswith(b"\n")
                logging.info("NHẬN TCP | client=%s | bytes=%d", peer, len(line))
                try:
                    if close_after:
                        raise ValueError("Thông điệp quá lớn hoặc thiếu ký tự kết thúc dòng")
                    message = decode_message(line)
                    request_id = message.get("request_id")
                    requested_action = str(message.get("action") or "").upper()
                    action = requested_action if requested_action in ROUTES else "UNKNOWN"
                    logging.info("XỬ LÝ | client=%s | request=%s | action=%s",
                                 peer, log_request_id(request_id), action)
                    result = dispatch(message)
                    response = {"request_id": request_id, **result}
                except (AppError, ValueError) as exc:
                    response = {"request_id": request_id, "success": False, "message": str(exc),
                                "code":getattr(exc,'code','INVALID_REQUEST'),"data": None}
                except Exception as exc:
                    # Do not log exception values: DB errors can contain personal data.
                    logging.error("Xử lý thất bại | client=%s | action=%s | loại lỗi=%s", peer, action, type(exc).__name__)
                    response = {"request_id": request_id, "success": False,
                                "message": "Lỗi hệ thống. Vui lòng kiểm tra log Server.", "data": None}
                encoded = encode_message(response)
                self.wfile.write(encoded)
                self.wfile.flush()
                logging.info("GỬI TCP | client=%s | request=%s | action=%s | success=%s | bytes=%d | %.1f ms",
                             peer, log_request_id(request_id), action, response.get("success"),
                             len(encoded), (time.perf_counter()-started)*1000)
                self.on_request_processed()
                if close_after:
                    break
        except OSError:
            logging.info("Kết nối TCP đã đóng | client=%s", peer)
        finally:
            logging.info("Client ngắt kết nối: %s", peer)

class ThreadedTCPServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

def run_server(host="127.0.0.1", port=6000):
    with ThreadedTCPServer((host, int(port)), ClientHandler) as server:
        logging.info("Đang lắng nghe | %s", describe_listener(server.server_address))
        logging.info("Giao thức: JSON Lines qua TCP | Nhiều Client đồng thời")
        server.serve_forever()
