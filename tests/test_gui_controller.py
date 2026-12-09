import unittest
from unittest.mock import Mock
from client.controllers.gui_controller import GuiController, parse_fields
from client.controllers.app_controller import F, N, G, CSV

class GuiTests(unittest.TestCase):
    def test_form(self):
        self.assertEqual(parse_fields([N('n','Số'),CSV('ids','Mã'),G('guests','Khách'),F('note','Ghi chú',True)],{'n':'2','ids':'a, b','guests':'Test | 000000000001','note':''}),{'n':2,'ids':['a','b'],'guests':[{'fullName':'Test','cccd':'000000000001'}]})
    def test_required(self):
        with self.assertRaises(ValueError): parse_fields([F('x','Tên')],{'x':''})
    def test_login_logout(self):
        c=GuiController(); c.client=Mock(); c.client.send.return_value={'success':True,'data':{'token':'test','user':{'role':'CUSTOMER'}}}; c.request('AUTH_LOGIN',{}); self.assertEqual(c.session.role,'CUSTOMER'); self.assertEqual(c.client.token,'test'); c.request('AUTH_LOGOUT',{}); self.assertIsNone(c.session)
