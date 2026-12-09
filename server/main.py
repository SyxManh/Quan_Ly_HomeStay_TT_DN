import os
from server.database.connection import fetch_one
from server.network.tcp_server import run_server

def main():
    # Kiểm tra MySQL trước khi mở cổng TCP.
    fetch_one("SELECT 1 AS connected")
    host=os.getenv("SERVER_HOST","127.0.0.1")
    port=int(os.getenv("SERVER_PORT","6000"))
    run_server(host,port)

if __name__=="__main__":
    main()
