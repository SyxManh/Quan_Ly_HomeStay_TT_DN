import gc
import unittest
from unittest.mock import Mock,patch
from client.views.guided_view import ClientView
from common.form_rules import validate_fields
from server.modules.auth import service as auth
from server.core.errors import AppError


class RegistrationValidationTests(unittest.TestCase):
    def test_email_must_include_separator_and_domain(self):
        for email in ('missinggmail.com','a@','@example.com','a @example.com','a@example'):
            with self.subTest(email=email),self.assertRaisesRegex(ValueError,'Email'):
                validate_fields({'email':email})
        validate_fields({'email':'someone+demo@example.test'})
        # Account is also a phone number; old accounts are still allowed to log in.
        validate_fields({'account':'old-email-without-at'})

    def test_server_normalizes_new_registration_and_keeps_explicit_role(self):
        data={'fullName':' Demo ','email':' DEMO@EXAMPLE.TEST ','phone':'0900012345',
              'cccd':'000000009001','password':'test-password'}
        for role in ('CUSTOMER','HOST'):
            with self.subTest(role=role),patch.object(auth,'fetch_one',return_value=None),\
                 patch.object(auth,'execute',return_value=(99,1)) as insert,\
                 patch.object(auth,'hash_password',return_value='HASH'):
                response=auth.register(data,role)
                self.assertEqual(response['data']['email'],'demo@example.test')
                self.assertEqual(insert.call_args.args[1][-1],role)

    def test_duplicate_keeps_single_account_and_returns_login_guidance(self):
        data={'fullName':'Demo','email':'demo@example.test','phone':'0900012345',
              'cccd':'000000009001','password':'test-password'}
        with patch.object(auth,'fetch_one',return_value={'id':99}),patch.object(auth,'execute') as insert:
            with self.assertRaises(AppError) as error:auth.register(data,'HOST')
            self.assertEqual(error.exception.code,'DUPLICATE_ACCOUNT')
            self.assertIn('Đăng nhập',str(error.exception));insert.assert_not_called()


class RegistrationGuiTests(unittest.TestCase):
    def setUp(self):
        self.app=ClientView();self.app.withdraw();self.addCleanup(self.close_app)
        self.app.work=lambda fn,callback:callback(fn())

    def close_app(self):
        app=self.app;self.app=None;app.destroy();del app;gc.collect()

    def test_both_registrations_redirect_to_login_without_storing_password(self):
        for action in ('AUTH_REGISTER','AUTH_REGISTER_HOST'):
            self.app.navigate(action)
            for key,value in {'email':'demo@example.test','phone':'0900012345','password':'SECRET-PASSWORD'}.items():
                self.app.inputs[key].insert(0,value)
            self.app.receive(action,{'success':True,'data':{'id':99,'email':'demo@example.test'}})
            self.assertEqual(self.app.current[1],'AUTH_LOGIN')
            self.assertEqual(self.app.values()['account'],'demo@example.test')
            self.assertEqual(self.app.values()['password'],'')
            self.assertNotIn(action,self.app.drafts)
            self.assertNotIn('SECRET-PASSWORD',repr(self.app.drafts))
            self.assertEqual(self.app.result_label.winfo_manager(),'pack')
            self.assertIn('Đã tạo tài khoản',self.app.result_status.get())

    def test_duplicate_keeps_registration_form_and_login_shortcut_uses_phone(self):
        self.app.navigate('AUTH_REGISTER_HOST')
        self.app.inputs['phone'].insert(0,'0900012345')
        self.app.receive('AUTH_REGISTER_HOST',{'success':False,'code':'DUPLICATE_ACCOUNT','message':'Đã có tài khoản. Hãy Đăng nhập'})
        self.assertEqual(self.app.current[1],'AUTH_REGISTER_HOST')
        self.assertEqual(self.app.result_label.winfo_manager(),'pack')
        self.assertEqual(self.app.auth_switch.winfo_manager(),'pack')
        self.app.auth_switch.invoke()
        self.assertEqual(self.app.current[1],'AUTH_LOGIN')
        self.assertEqual(self.app.values()['account'],'0900012345')

    def test_auth_forms_hide_previous_business_result_and_restore_it_on_return(self):
        self.app.receive('HOMESTAY_SEARCH',{'success':True,'data':[{'id':1,'title':'Old room'}]})
        self.app.navigate('AUTH_REGISTER')
        self.assertFalse(self.app.results.winfo_manager())
        self.app.navigate('HOMESTAY_SEARCH')
        self.assertEqual(self.app.results.winfo_manager(),'pack')
        self.assertEqual(len(self.app.table.get_children()),1)
