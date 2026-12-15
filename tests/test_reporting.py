import csv
import gc
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock,patch
from client.views.report_export import write_csv
from client.views.guided_view import ClientView
from client.models.session import Session


class CsvTests(unittest.TestCase):
    def test_unicode_numbers_leading_zero_and_formula_are_safe(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'report.csv'
            self.assertEqual(write_csv(path,[{'title':'Phòng Sông Hàn','amount':125000,'cccd':'000000000001',
                 'note':' =HYPERLINK("https://example.test")','password_hash':'SECRET','_photo':'BASE64','token':'TOKEN'}]),1)
            self.assertTrue(path.read_bytes().startswith(b'\xef\xbb\xbf'))
            text=path.read_text(encoding='utf-8-sig')
            self.assertIn('Phòng Sông Hàn',text);self.assertIn('125000',text);self.assertIn("'000000000001",text)
            self.assertIn("' =HYPERLINK",text)
            for secret in ('SECRET','BASE64','TOKEN'):self.assertNotIn(secret,text)

    def test_nested_finance_export_keeps_summary_and_all_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'report.csv'
            data={'totalRevenue':900,'payments':[{'id':1,'amount':1000},{'id':2,'amount':100}],
                  'monthlyRevenue':[{'month':'2026-12','netRevenue':900}]}
            self.assertEqual(write_csv(path,data),4)
            with path.open(encoding='utf-8-sig',newline='') as stream:rows=list(csv.DictReader(stream))
            self.assertEqual(len(rows),4)
            self.assertIn('Tổng hợp',[r['Nhóm dữ liệu'] for r in rows])


class ReportGuiTests(unittest.TestCase):
    def setUp(self):
        self.app=ClientView();self.app.withdraw();self.addCleanup(self.close_app)
        self.app.controller.session=Session('demo',{'role':'HOST','fullName':'Demo'})
        self.app.build_menu();self.app.work=lambda fn,cb:cb(fn())

    def close_app(self):
        app=self.app;self.app=None;app.destroy();del app;gc.collect()

    def test_dashboard_does_not_replace_raw_details_and_logout_clears(self):
        data={'totalRevenue':900000,'deposits':300000,'remaining':700000,'refunds':100000,'totalBookings':3,
              'monthlyRevenue':[{'month':'2026-12','netRevenue':900000}],
              'bookingStatuses':[{'booking_status':'COMPLETED','count':3}]}
        self.app.receive('HOST_REVENUE',{'success':True,'data':data})
        self.assertEqual(self.app.tabs.select(),str(self.app.analytics))
        self.assertIn('900000',self.app.output.get('1.0','end'))
        self.assertEqual(self.app.analytics.data,data)
        self.app.clear_results();self.assertIsNone(self.app.analytics.data)
        self.assertEqual(self.app.tabs.tab(self.app.analytics,'state'),'hidden')

    def test_export_uses_current_detail_instead_of_previous_list(self):
        self.app.receive('HOST_HOMESTAY_LIST',{'success':True,'data':[{'id':1,'title':'Old list'}]})
        self.app.render_detail({'bookingId':9,'remainingAmount':120000})
        with patch('client.views.guided_view.filedialog.asksaveasfilename',return_value='example.csv'),\
             patch('client.views.guided_view.write_csv',return_value=1) as writer,\
             patch('client.views.guided_view.messagebox.showinfo'):
            self.app.export_current()
        self.assertEqual(writer.call_args.args[1],{'bookingId':9,'remainingAmount':120000})

    def test_readonly_refresh_skips_drafts_busy_and_write_actions(self):
        self.app.controller.request=Mock(return_value={'success':True,'data':{}})
        self.app.navigate('HOST_REVENUE');self.app.submit_request()
        self.app.controller.request.reset_mock()
        self.app.refresh_readonly();self.app.controller.request.assert_called_once_with('HOST_REVENUE',{})
        self.app.controller.request.reset_mock()
        self.app.inputs['from'].insert(0,'2026-01-01');self.app.refresh_readonly()
        self.app.controller.request.assert_not_called()
        self.app.navigate('HOST_HOMESTAY_CREATE');self.app.refresh_readonly()
        self.app.controller.request.assert_not_called()

    def test_reload_refreshes_reference_choices_and_then_reloads_list(self):
        self.app.controller.client=Mock()
        self.app.controller.request=Mock(return_value={'success':True,'data':[]})
        self.app.navigate('HOST_BOOKING_LIST');self.app.controller.request.reset_mock()
        self.app.reload_current()
        self.assertEqual([c.args[0] for c in self.app.controller.request.call_args_list],['UI_OPTIONS','HOST_BOOKING_LIST'])

    def test_expired_options_return_to_login_without_cached_data(self):
        self.app.controller.client=Mock()
        def expired(*args):
            self.app.controller.session=None
            return {'success':False,'code':'SESSION_EXPIRED','message':'Hãy đăng nhập lại'}
        self.app.controller.request=expired
        self.app.navigate('HOST_HOMESTAY_UPDATE')
        self.assertEqual(self.app.current[1],'AUTH_LOGIN')
        self.assertFalse(self.app.row_data)
