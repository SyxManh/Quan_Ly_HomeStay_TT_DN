import unittest
import sys
import types
# Offline tests: stub MySQL driver only if not installed; database functions are mocked.
try:
    import mysql.connector
except ImportError:
    mysql_module = types.ModuleType("mysql")
    connector_module = types.ModuleType("mysql.connector")
    connector_module.pooling = types.SimpleNamespace()
    mysql_module.connector = connector_module
    sys.modules["mysql"] = mysql_module
    sys.modules["mysql.connector"] = connector_module
from unittest.mock import patch
from server.core.errors import AppError
from server.modules.common import can_access_homestay

class HomestayAccessTests(unittest.TestCase):
    @patch('server.modules.common.assigned_homestay_ids', return_value=[2])
    @patch('server.modules.common.fetch_one', return_value={'id': 1, 'host_id': 30})
    def test_manager_cannot_access_unassigned_homestay(self, *_):
        with self.assertRaises(AppError):
            can_access_homestay({'user': {'id': 20, 'role': 'MANAGER'}}, 1)

    @patch('server.modules.common.assigned_homestay_ids', return_value=[1])
    @patch('server.modules.common.fetch_one', return_value={'id': 1, 'host_id': 30})
    def test_assigned_manager_can_access(self, *_):
        self.assertEqual(can_access_homestay({'user': {'id': 20, 'role': 'MANAGER'}}, 1)['id'], 1)
