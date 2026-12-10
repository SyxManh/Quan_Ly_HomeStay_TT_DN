import unittest
from server.core.security import hash_password, verify_password

class PasswordTests(unittest.TestCase):
    def test_password_hash(self):
        encoded=hash_password("123456")
        self.assertTrue(verify_password("123456",encoded))
        self.assertFalse(verify_password("wrong",encoded))

if __name__=="__main__":
    unittest.main()
