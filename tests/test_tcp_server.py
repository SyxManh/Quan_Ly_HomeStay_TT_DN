import socket
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from common.protocol import encode_message, decode_message
from client.network.tcp_client import TCPClient
from server.network.tcp_server import ThreadedTCPServer, ClientHandler, describe_listener


class NetworkTests(unittest.TestCase):
    def setUp(self):
        self.dispatch = patch('server.network.tcp_server.dispatch',
                              side_effect=lambda message: {'success': True, 'data': message['data']})
        self.dispatch.start()
        self.server = ThreadedTCPServer(('127.0.0.1',0), ClientHandler)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(3)
        self.dispatch.stop()

    def test_two_clients_and_private_data_not_logged(self):
        barrier = threading.Barrier(2)
        def call(index):
            client = TCPClient(*self.server.server_address)
            client.connect()
            try:
                barrier.wait(3)
                return client.send('AUTH_LOGIN', {'index':index, 'password':'SECRET_PASSWORD', 'cccd':'000000000001'})
            finally:
                client.close()
        with self.assertLogs(level='INFO') as logs:
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(call, (1,2)))
        self.assertEqual([r['data']['index'] for r in results], [1,2])
        text = '\n'.join(logs.output)
        for marker in ('NHẬN TCP','XỬ LÝ','GỬI TCP'):
            self.assertIn(marker, text)
        self.assertNotIn('SECRET_PASSWORD', text)
        self.assertNotIn('000000000001', text)

    def test_fragmented_and_combined_messages_keep_request_ids(self):
        with socket.create_connection(self.server.server_address, timeout=3) as sock:
            with sock.makefile('rb') as reader:
                first = encode_message({'request_id':'one','action':'HOMESTAY_SEARCH','data':{'n':1}})
                second = encode_message({'request_id':'two','action':'HOMESTAY_SEARCH','data':{'n':2}})
                sock.sendall(first[:9])
                sock.sendall(first[9:] + second)
                self.assertEqual(decode_message(reader.readline())['request_id'], 'one')
                self.assertEqual(decode_message(reader.readline())['request_id'], 'two')

    def test_invalid_json_does_not_break_next_message(self):
        with socket.create_connection(self.server.server_address, timeout=3) as sock:
            with sock.makefile('rb') as reader:
                sock.sendall(b'bad json\n' + encode_message({'request_id':'ok','data':{}}))
                self.assertFalse(decode_message(reader.readline())['success'])
                self.assertEqual(decode_message(reader.readline())['request_id'], 'ok')

    def test_photo_sized_response_above_one_megabyte_is_not_truncated(self):
        client=TCPClient(*self.server.server_address);client.connect()
        try:
            blob='x'*(2*1024*1024)
            response=client.send('HOMESTAY_PHOTO',{'blob':blob})
            self.assertTrue(response['success']);self.assertEqual(response['data']['blob'],blob)
        finally:client.close()

    def test_wildcard_listener_shows_client_address(self):
        with patch('server.network.tcp_server.socket.getaddrinfo', return_value=[(None,None,None,None,('192.168.1.20',0))]):
            self.assertIn('192.168.1.20:6000', describe_listener(('0.0.0.0',6000)))


if __name__ == '__main__':
    unittest.main()
