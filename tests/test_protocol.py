import unittest
from common.protocol import encode_message, decode_message

class ProtocolTests(unittest.TestCase):
    def test_json_line_round_trip(self):
        source={"request_id":"abc","action":"HOMESTAY_SEARCH","data":{"district":"Hải Châu"}}
        self.assertEqual(decode_message(encode_message(source).rstrip(b"\n")),source)

if __name__=="__main__":
    unittest.main()
