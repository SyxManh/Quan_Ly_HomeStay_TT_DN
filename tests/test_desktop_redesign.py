"""Regression checks for user workflows affected by the desktop redesign."""
import gc
import unittest
from datetime import date
from unittest.mock import Mock, patch
from tkinter import ttk

from client.controllers.app_controller import MENUS
from client.controllers.gui_controller import parse_fields
from client.models.session import Session
from client.views.date_picker import DatePicker
from client.views.guided_view import ClientView
from client.views.presentation import choices, is_reference


class DesktopRedesignTests(unittest.TestCase):
    def setUp(self):
        self.app = ClientView()
        self.app.withdraw()
        self.addCleanup(self.close_app)

    def close_app(self):
        app = self.app
        self.app = None
        app.destroy()
        del app
        gc.collect()

    def role(self, role):
        self.app.controller.session = Session('demo', {'role': role, 'fullName': 'Demo'})
        self.app.build_menu()

    def test_every_role_retains_every_action_and_editable_field(self):
        # Compare with the shared business menu, including forms below the fold.
        for role, groups in MENUS.items():
            self.role(role)
            items = [item for _, entries in groups for item in entries]
            self.assertEqual({i[1] for i in self.app.nodes.values()},
                             {i[1] for i in items} | {'AUTH_LOGOUT'})
            for item in items:
                with self.subTest(role=role, action=item[1]):
                    self.app.navigate(item[1])
                    self.assertEqual(set(self.app.inputs), {f[0] for f in item[2]})
                    for key, original, _, _ in item[2]:
                        opts = choices(item[1], key, original)
                        if opts and not is_reference(item[1], key):
                            widget = self.app.inputs[key]
                            # A friendly Vietnamese caption must send the exact original token.
                            for raw in opts:
                                caption = next(k for k, v in self.app.maps[key].items() if v == raw)
                                widget.set(caption)
                                self.assertEqual(self.app.values()[key], raw)

    def test_filter_navigation_then_change_role_removes_old_nodes(self):
        self.role('ADMIN')
        old_nodes = tuple(self.app.nodes)
        self.app.nav_query.set('tai khoan')
        self.assertLess(sum(len(self.app.menu.get_children(p)) for p in self.app.menu.get_children()), len(old_nodes))
        self.app.nav_query.set('')
        self.assertEqual(sum(len(self.app.menu.get_children(p)) for p in self.app.menu.get_children()), len(old_nodes))
        self.app.nav_query.set('khong tim thay')
        self.role('CUSTOMER')
        self.assertTrue(all(not self.app.menu.exists(n) for n in old_nodes))
        self.assertIn('BOOKING_CREATE', {i[1] for i in self.app.nodes.values()})

    def test_collapsed_price_filter_retains_data_sent_to_server(self):
        self.app.navigate('HOMESTAY_SEARCH')
        self.app.inputs['minPrice'].insert(0, '200000')
        self.app.inputs['maxPrice'].insert(0, '900000')
        self.app.toggle_price_filters()
        self.app.toggle_price_filters()
        self.app.controller.request = Mock(return_value={'success': True, 'data': []})
        self.app.work = lambda fn, cb: cb(fn())
        self.app.submit_request()
        self.app.controller.request.assert_called_once_with('HOMESTAY_SEARCH', {'minPrice': 200000, 'maxPrice': 900000})
        self.app.navigate('AUTH_LOGIN')
        self.app.navigate('HOMESTAY_SEARCH')
        self.assertEqual(self.app.values()['minPrice'], '200000')
        self.assertTrue(self.app.search_advanced)

    def test_calendar_rolls_across_year_and_writes_valid_iso_date(self):
        self.role('CUSTOMER')
        self.app.navigate('BOOKING_CREATE')
        entry = self.app.inputs['checkIn']
        entry.insert(0, '2026-12-31')
        picker = DatePicker(entry)
        picker.change(1)
        self.assertEqual((picker.year, picker.month), (2027, 1))
        picker.choose(date(2027, 1, 3))
        self.app.inputs['checkOut'].insert(0, '2027-01-05')
        self.app.maps['homestayId'] = {'Phòng demo': '5'}
        self.app.inputs['homestayId'].set('Phòng demo')
        self.app.inputs['guestCount'].insert(0, '2')
        payload = parse_fields(self.app.current[2], self.app.values())
        self.assertEqual(payload['checkIn'], '2027-01-03')
        self.assertEqual(payload['checkOut'], '2027-01-05')
        self.assertEqual(payload['homestayId'], '5')

    def test_busy_request_locks_fields_and_restores_dropdowns(self):
        self.role('CUSTOMER')
        self.app.navigate('BOOKING_CREATE')
        self.app.busy = True
        self.app.toggle()
        self.assertTrue(all(str(w.cget('state')) == 'disabled' for w in self.app.inputs.values()))
        self.app.busy = False
        self.app.toggle()
        self.assertEqual(str(self.app.inputs['homestayId'].cget('state')), 'readonly')
        self.assertEqual(str(self.app.inputs['checkIn'].cget('state')), 'normal')
        self.assertEqual(str(self.app.inputs['serviceIds'].cget('state')), 'normal')

    def test_quick_search_sort_and_card_button_keep_correct_room(self):
        rooms = [
            {'id': 1, 'title': 'Phòng Sông Hàn', 'address': 'Hải Châu', 'price_per_night': 800000},
            {'id': 2, 'title': 'Phòng Vườn', 'address': 'Thanh Khê', 'price_per_night': 300000},
            {'id': 3, 'title': 'Phòng Liên Hệ', 'price_per_night': 0},
        ]
        self.app.card_detail = Mock()
        self.app.render_list('HOMESTAY_SEARCH', rooms)
        self.app.sort_order.set('Giá: thấp đến cao')
        self.app.refresh_gallery()
        def open_first():
            panel = self.app.cards.winfo_children()[0]
            buttons = [w for frame in panel.body.winfo_children() for w in frame.winfo_children() if isinstance(w, ttk.Button)]
            buttons[0].invoke()
        open_first()
        self.assertEqual(self.app.card_detail.call_args.args[0]['id'], 2)
        self.app.sort_order.set('Giá: cao đến thấp')
        self.app.refresh_gallery()
        open_first()
        self.assertEqual(self.app.card_detail.call_args.args[0]['id'], 1)
        self.app.gallery_search.set('song han')
        self.assertEqual(len(self.app.cards.winfo_children()), 1)
        open_first()
        self.assertEqual(self.app.card_detail.call_args.args[0]['id'], 1)
        self.assertEqual(len(self.app.table.get_children()), 3)
        self.app.gallery_search.set('')
        self.assertEqual(len(self.app.cards.winfo_children()), 3)

    def test_failed_action_does_not_discard_results_or_drafts(self):
        self.role('CUSTOMER')
        self.app.receive('HOMESTAY_SEARCH', {'success': True, 'data': [{'id': 1, 'title': 'Demo'}]})
        self.app.navigate('BOOKING_CREATE')
        self.app.inputs['checkIn'].insert(0, '2027-01-03')
        self.app.receive('BOOKING_CREATE', {'success': False, 'message': 'Ngày đã có khách đặt'})
        self.assertEqual(len(self.app.table.get_children()), 1)
        self.assertEqual(self.app.values()['checkIn'], '2027-01-03')
        self.assertEqual(self.app.result_status.get(), 'Ngày đã có khách đặt')
        self.app.navigate('BOOKING_MY_LIST')
        self.app.navigate('BOOKING_CREATE')
        self.assertEqual(self.app.values()['checkIn'], '2027-01-03')

    def test_cancellation_confirmation_still_required(self):
        self.role('CUSTOMER')
        self.app.navigate('BOOKING_CANCEL')
        self.app.maps['bookingId'] = {'Đơn demo': '7'}
        self.app.inputs['bookingId'].set('Đơn demo')
        self.app.work = Mock()
        with patch('client.views.guided_view.messagebox.askyesno', return_value=False) as confirm:
            self.app.submit_request()
        confirm.assert_called_once()
        self.app.work.assert_not_called()

    def test_detail_keeps_information_visible_when_photo_layout_changes(self):
        encoded='iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+aRZkAAAAASUVORK5CYII='
        self.app.render_detail({'id': 5, 'title': 'Phòng thử', 'address': 'Đà Nẵng',
                                '_photo': encoded, '_photo_count': 3})
        with patch.object(self.app.detail_split, 'winfo_width', return_value=1100):
            self.app.detail_resized(force=True)
        self.assertEqual(int(self.app.detail_media.grid_info()['columnspan']), 1)
        self.assertEqual(int(self.app.detail_text.grid_info()['column']), 1)
        with patch.object(self.app.detail_split, 'winfo_width', return_value=700):
            self.app.detail_resized(force=True)
        self.assertEqual(int(self.app.detail_text.grid_info()['row']), 1)
        self.assertTrue(self.app.output.get('1.0', 'end').startswith('Tên Homestay: Phòng thử'))
        self.assertIn('Địa chỉ: Đà Nẵng', self.app.output.get('1.0', 'end'))
        self.assertIn('Mã: 5', self.app.output.get('1.0', 'end'))
        self.app.render_detail({'bookingId': 7, 'remainingAmount': 200000})
        self.assertFalse(self.app.detail_media.winfo_manager())
        self.assertEqual(int(self.app.detail_text.grid_info()['row']), 0)


if __name__ == '__main__':
    unittest.main()
