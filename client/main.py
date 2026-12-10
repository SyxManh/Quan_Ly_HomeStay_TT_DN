import os
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from client.network.tcp_client import TCPClient
from client.controllers.app_controller import run_app

def main():
    host=os.getenv("SERVER_HOST","127.0.0.1")
    port=int(os.getenv("SERVER_PORT","6000"))
    client=TCPClient(host,port)
    try:
        print(f"Đang kết nối TCP Server {host}:{port} ...")
        client.connect()
        print("Đã kết nối Server.")
        run_app(client)
    except KeyboardInterrupt:
        print("\\nĐã thoát chương trình.")
    except Exception as exc:
        print("Không thể chạy Client:",exc)
        print("Kiểm tra Server, địa chỉ IP, cổng TCP và kết nối mạng.")
    finally:
        client.close()

if __name__=="__main__":
    main()
