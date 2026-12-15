import unittest
from unittest.mock import patch
from server.core import security
from server.modules.auth import service as auth
from client.controllers.gui_controller import GuiController
from unittest.mock import Mock


class SessionTests(unittest.TestCase):
    def setUp(self):
        security._sessions.clear()
        self.user={'id':51,'role':'CUSTOMER','full_name':'Demo','email':'demo@example.test'}

    def tearDown(self):security._sessions.clear()

    def test_absolute_expiry_and_session_is_a_copy(self):
        with patch.object(security.time,'monotonic',return_value=100),patch.object(security,'SESSION_TTL_SECONDS',10):
            token=security.issue_token(self.user)
        with patch.object(security.time,'monotonic',return_value=109):
            data=security.get_session(token);data['role']='ADMIN'
            self.assertEqual(security.get_session(token)['role'],'CUSTOMER')
            self.assertNotIn('expires_at',data)
        with patch.object(security.time,'monotonic',return_value=110):
            self.assertIsNone(security.get_session(token))
            self.assertNotIn(token,security._sessions)

    def test_password_change_revokes_other_sessions_only(self):
        one,two=security.issue_token(self.user),security.issue_token(self.user)
        other=security.issue_token({**self.user,'id':52})
        with patch.object(auth,'fetch_one',return_value={'password_hash':'old'}),patch.object(auth,'verify_password',return_value=True),\
             patch.object(auth,'execute'),patch.object(auth,'hash_password',return_value='new'):
            auth.change_password({'user':self.user,'token':one},{'oldPassword':'oldpass','newPassword':'newpass'})
        self.assertIsNotNone(security.get_session(one))
        self.assertIsNone(security.get_session(two))
        self.assertIsNotNone(security.get_session(other))

    def test_revoke_does_not_restore_token_after_unlock(self):
        token=security.issue_token(self.user)
        self.assertEqual(security.revoke_user_tokens(51),1)
        self.assertIsNone(security.get_session(token))

    def test_gui_clears_expired_session_but_keeps_tcp_connection(self):
        controller=GuiController();controller.client=Mock();controller.session=Mock()
        controller.client.send.return_value={'success':False,'code':'SESSION_EXPIRED','message':'Hết hạn'}
        controller.request('BOOKING_MY_LIST',{})
        self.assertIsNone(controller.session);self.assertIsNone(controller.client.token)
        self.assertIsNotNone(controller.client)
