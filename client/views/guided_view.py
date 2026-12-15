"""Desktop workflow: browse, select, act. All data still travels over TCP."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import math
import base64
import io
import json
from datetime import datetime
from common.ui_theme import COLORS as C, RoundedPanel, initials
from client.views.date_picker import DatePicker
from client.views.gui_view import ClientView as BaseView
from client.views.presentation import label,display,choices,is_reference,entity_field,option_label,detail_text,nav_title,choice_title
from client.controllers.gui_controller import parse_fields
from client.views.analytics_view import AnalyticsView
from client.views.report_export import write_csv
from common.photo_rules import PHOTO_HELP
from client.views.booking_dialog import BookingDialog

REPORT_ACTIONS={'HOST_REVENUE','MANAGER_STATS','ADMIN_VIEW_STATS'}
REFRESH_ACTIONS=REPORT_ACTIONS|{'BOOKING_MY_LIST','HOST_HOMESTAY_LIST','HOST_BOOKING_LIST',
    'RECEPTION_PENDING_LIST','RECEPTION_STAYING_LIST','STAFF_TASK_LIST','MANAGER_LISTING_PENDING',
    'MANAGER_TASK_LIST','MANAGER_INCIDENT_LIST','POLICE_LIST','SERVICE_REQUEST_LIST'}


class ClientView(BaseView):
    def __init__(self):
        self.maps={}; self.selected={}; self.history={}; self.drafts={}; self.row_data={}
        self.list_action=None; self.ready=False; self.field_groups=[]; self._form_columns=None
        self.gallery_rows=[]; self.gallery_columns=0; self._gallery_job=None; self.photo_cache={}; self.search_advanced=False
        self._detail_horizontal=None;self.detail_encoded=None
        self.detail_data=None;self.refresh_snapshot=None;self._refresh_job=None;self.booked_room_context=None;self.trip_notice=''
        self.pending_booking_id=None;self.pending_booking_room=None;self.booking_dialog=None;self.detail_photo_action='HOMESTAY_PHOTO'
        super().__init__()
        self.filter_toggle=ttk.Button(self.submit.master,text='Lọc theo giá',style='Quiet.TButton',command=self.toggle_price_filters)
        self.export_button=ttk.Button(self.submit.master,text='Xuất CSV',style='Quiet.TButton',command=self.export_current,state='disabled')
        self.export_button.pack(side='right',padx=(8,0))
        self.auth_switch=ttk.Button(self.submit.master,text='Đã có tài khoản? Đăng nhập',style='Quiet.TButton',command=self.go_to_login)
        self.historybar=ttk.Frame(self.results)
        self.historybar.pack(fill='x',before=self.tabs,pady=(0,7))
        ttk.Label(self.historybar,text='Đã xem',style='Muted.TLabel',font=(self.ui_font,9)).pack(side='left',padx=(0,9))
        self.history_picker=ttk.Combobox(self.historybar,state='readonly',width=32)
        self.history_picker.pack(side='left'); self.history_picker.bind('<<ComboboxSelected>>',self.restore_history)
        self.reload=ttk.Button(self.historybar,text='↻  Tải lại',command=self.reload_current,style='Quiet.TButton')
        self.reload.pack(side='right')
        self.auto_refresh=tk.BooleanVar(value=True)
        ttk.Checkbutton(self.historybar,text='Tự cập nhật 30s',variable=self.auto_refresh).pack(side='right',padx=12)
        self.quick=ttk.Frame(self.results); self.quick.pack(fill='x',before=self.tabs,pady=(0,6))
        self.gallerytab=ttk.Frame(self.tabs); self.tabs.insert(0,self.gallerytab,text='Chỗ nghỉ')
        self.gallery_toolbar=ttk.Frame(self.gallerytab,padding=(0,12,0,8)); self.gallery_toolbar.pack(fill='x')
        self.gallery_search=tk.StringVar()
        self.bookable_only=tk.BooleanVar(value=False)
        ttk.Label(self.gallery_toolbar,text='Tìm nhanh',style='Muted.TLabel').pack(side='left',padx=(0,8))
        self.gallery_find=ttk.Entry(self.gallery_toolbar,textvariable=self.gallery_search,width=28)
        self.gallery_find.pack(side='left',fill='x',expand=True,padx=(0,15))
        self.gallery_search.trace_add('write',lambda *_:self.refresh_gallery())
        self.sort_order=tk.StringVar(value='Phòng đặt được trước')
        ttk.Label(self.gallery_toolbar,text='Sắp xếp',style='Muted.TLabel').pack(side='left',padx=(0,7))
        self.sort_picker=ttk.Combobox(self.gallery_toolbar,textvariable=self.sort_order,state='readonly',width=23,
            values=['Phòng đặt được trước','Tên chỗ nghỉ A → Z','Giá: thấp đến cao','Giá: cao đến thấp'])
        self.sort_picker.pack(side='left'); self.sort_picker.bind('<<ComboboxSelected>>',lambda _:self.refresh_gallery())
        ttk.Button(self.gallery_toolbar,text='Đã xem',command=self.toggle_history,style='Quiet.TButton').pack(side='right',padx=(10,0))
        ttk.Button(self.gallery_toolbar,text='↻',command=self.reload_current,width=3,style='Quiet.TButton').pack(side='right')
        self.bookable_toggle=ttk.Checkbutton(self.gallery_toolbar,text='Chỉ phòng đặt được',variable=self.bookable_only,command=self.refresh_gallery)
        self.bookable_toggle.pack(side='right',padx=8)
        gallerywrap=ttk.Frame(self.gallerytab); gallerywrap.pack(fill='both',expand=True)
        self.gallery=tk.Canvas(gallerywrap,bg=C['bg'],highlightthickness=0)
        self.gallery.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(gallerywrap,command=self.gallery.yview); scroll.pack(side='right',fill='y')
        self.gallery.configure(yscrollcommand=scroll.set)
        self.cards=ttk.Frame(self.gallery); self.cards_window=self.gallery.create_window((0,0),window=self.cards,anchor='nw')
        self.cards.bind('<Configure>',lambda _:self.gallery.configure(scrollregion=self.gallery.bbox('all')))
        self.gallery.bind('<Configure>',self.gallery_resized)
        self.table.bind('<<TreeviewSelect>>',self.pick_row); self.table.bind('<Double-1>',self.open_selected)
        self.table.configure(selectmode='browse')
        self.detail_actions=ttk.Frame(self.detail_tab,style='Surface.TFrame',padding=(16,9))
        self.photo_controls=ttk.Frame(self.detail_media,style='Surface.TFrame',padding=(8,7))
        self.photo_controls.pack(side='bottom',fill='x')
        self.photo_label=ttk.Label(self.detail_media,style='Surface.TLabel',anchor='center')
        self.photo_label.pack(fill='both',expand=True)
        self.photo_prev=ttk.Button(self.photo_controls,text='‹  Ảnh trước',command=lambda:self.load_photo_page(-1))
        self.photo_prev.pack(side='left')
        self.photo_caption=ttk.Label(self.photo_controls,text='',style='SurfaceMuted.TLabel')
        self.photo_caption.pack(side='left',padx=15)
        self.photo_next=ttk.Button(self.photo_controls,text='Ảnh tiếp  ›',command=lambda:self.load_photo_page(1))
        self.photo_next.pack(side='left')
        self.detail_photo_id=None; self.detail_photo_index=0; self.detail_photo_count=0
        self.detail_split.bind('<Configure>',self.detail_resized)
        self.analytics=AnalyticsView(self.tabs);self.tabs.add(self.analytics,text='Tổng quan',state='hidden')
        self.show_photo_page({}); self.ready=True
        self._refresh_job=self.after(30000,self.refresh_readonly)
        self.bind('<MouseWheel>',self.scroll_at_pointer,add='+')
        self.bind('<Button-4>',self.scroll_at_pointer,add='+')
        self.bind('<Button-5>',self.scroll_at_pointer,add='+')

    def reload_current(self):
        if not self.current or self.busy:return
        if any(is_reference(self.current[1],f[0]) for f in self.current[2]):self.load_choices(then_submit=True)
        else:self.submit_request()

    def go_to_login(self,account=None):
        if self.busy:return
        values=self.values()
        account=account or values.get('phone') or values.get('email') or values.get('account') or self.drafts.get('AUTH_LOGIN',{}).get('account','')
        self.navigate('AUTH_LOGIN')
        self.inputs['account'].delete(0,'end');self.inputs['account'].insert(0,account)
        self.inputs['password'].delete(0,'end')
        self.inputs['password' if account else 'account'].focus_set()

    def refresh_readonly(self):
        self._refresh_job=self.after(30000,self.refresh_readonly)
        if not self.auto_refresh.get() or self.busy or self.booking_dialog or not self.controller.session or not self.refresh_snapshot or not self.current:return
        action,values,payload=self.refresh_snapshot
        if self.current[1]!=action or action not in REFRESH_ACTIONS or self.values()!=values:return
        if action=='BOOKING_MY_LIST' and self.tabs.select()!=str(self.gallerytab):return
        self.work(lambda:self.controller.request(action,payload),lambda r:self.receive(action,r))

    def export_current(self):
        if self.busy:return
        tab=self.tabs.select()
        data=self.analytics.data if tab==str(self.analytics) else self.detail_data if tab==str(self.detail_tab) else list(self.row_data.values())
        if tab==str(self.gallerytab):data=getattr(self,'visible_gallery_rows',self.gallery_rows)
        if data is None or data==[]:
            messagebox.showinfo('Xuất báo cáo','Chưa có dữ liệu trong trang đang xem.');return
        path=filedialog.asksaveasfilename(title='Xuất dữ liệu trang đang xem',defaultextension='.csv',
            initialfile='F5_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.csv',filetypes=[('CSV cho Excel','*.csv')])
        if not path:return
        try:
            n=write_csv(path,data)
            messagebox.showinfo('Đã xuất CSV',f'Đã lưu {n} dòng dữ liệu. Tệp dùng UTF-8 và mở được trong Excel.')
        except (OSError,ValueError) as exc:messagebox.showerror('Không xuất được CSV',str(exc))

    def toggle_price_filters(self):
        self.search_advanced=not self.search_advanced;self._form_columns=None
        self.filter_toggle.configure(text='Ẩn bộ lọc giá' if self.search_advanced else 'Lọc theo giá')
        self.reflow_form(self.canvas.winfo_width())

    def toggle_history(self):
        if self.historybar.winfo_manager():self.historybar.pack_forget()
        else:self.historybar.pack(fill='x',before=self.tabs,pady=(0,7))

    def scroll_at_pointer(self,event):
        widget=self.winfo_containing(event.x_root,event.y_root)
        while widget is not None:
            if widget in (self.gallery,self.menu,self.canvas,self.output,self.analytics.canvas):
                direction=-1 if getattr(event,'num',None)==4 else 1 if getattr(event,'num',None)==5 else (-1 if event.delta>0 else 1)
                widget.yview_scroll(direction*3,'units')
                return 'break'
            if isinstance(widget,(tk.Listbox,ttk.Treeview)) and widget is not self.menu:return
            widget=getattr(widget,'master',None)

    def values(self):
        values={}
        for key,w in self.inputs.items():
            if isinstance(w,tk.Listbox): value=','.join(self.maps.get(key,{}).get(w.get(i),'') for i in w.curselection())
            elif isinstance(w,tk.Text): value=w.get('1.0','end').strip()
            else:
                value=w.get().strip(); value=str(self.maps.get(key,{}).get(value,value))
            values[key]=value
        return values

    def show_form(self,item):
        if item[1]=='BOOKING_CREATE':
            self.navigate('HOMESTAY_SEARCH')
            return
        if self.current:
            self.drafts[self.current[1]]={k:v for k,v in self.values().items() if 'password' not in k.lower()}
        self.current=item; self.inputs={}; self.maps={}; self.field_groups=[]; self._form_columns=None
        action=item[1]; title=nav_title(action,item[0]); self.heading.configure(text=title)
        if action!='BOOKING_MY_LIST':self.trip_notice=''
        compact=action in ('HOMESTAY_SEARCH','HOST_HOMESTAY_LIST','MANAGER_LISTING_PENDING') or not item[2]
        self.hero.configure(height=80 if compact else 102)
        if compact:self.eyebrow.place_forget()
        else:self.eyebrow.place(x=20,y=9)
        self.heading.place(x=18,y=8 if compact else 25)
        self.heading.configure(font=(self.ui_font,21,'bold'))
        self.subtitle.place(x=20,y=46 if compact else 67)
        self.eyebrow.configure(text='KHÁM PHÁ ĐÀ NẴNG' if action=='HOMESTAY_SEARCH' else 'KHÔNG GIAN CỦA BẠN')
        subtitles={
            'HOMESTAY_SEARCH':'Chọn phòng bạn thích rồi bấm Đặt phòng ngay trên ảnh. Không cần chọn lại trong danh sách.',
            'AUTH_LOGIN':'Chào mừng trở lại. Đăng nhập để tiếp tục chuyến đi của bạn.',
            'AUTH_REGISTER':'Tạo tài khoản Khách hàng. Tạo xong, bạn sẽ chuyển sang Đăng nhập.',
            'AUTH_REGISTER_HOST':'Tạo tài khoản Chủ nhà riêng. Email, số điện thoại và CCCD phải chưa được đăng ký.',
            'BOOKING_CREATE':'Chọn chỗ nghỉ, thời gian lưu trú và dịch vụ bạn cần.',
            'BOOKING_DECLARE_GUESTS':'Khai báo đúng thông tin của từng khách trước ngày nhận phòng.',
            'HOST_HOMESTAY_LIST':'Tất cả chỗ nghỉ, thông tin và lịch đón khách của bạn.',
            'HOST_HOMESTAY_CREATE':'Nhập thông tin, chọn ảnh bìa rồi gửi duyệt. Tiếp theo, gán Quản lý trong mục Quản lý nhân sự.',
            'MANAGER_LISTING_PENDING':'Duyệt thông tin, giá và ảnh của chỗ nghỉ được phân công. Nếu chưa thấy bài, Chủ nhà cần gán bạn trong Quản lý nhân sự.',
            'BOOKING_MY_LIST':'Theo dõi lịch trình, thanh toán và trạng thái đặt phòng.',
            'ADMIN_USER_LIST':'Quản lý tài khoản và phân quyền trong một nơi.',
            'RECEPTION_PENDING_LIST':'Kiểm tra đơn chờ và chuẩn bị trải nghiệm đón khách.',
            'STAFF_TASK_LIST':'Theo dõi công việc được giao và cập nhật tiến độ.',
            'POLICE_LIST':'Theo dõi hồ sơ lưu trú trong phạm vi được phân công.',
        }
        self.subtitle.configure(text=subtitles.get(action,'Chọn thông tin bên dưới để thực hiện. Danh sách đã xem luôn được giữ lại.'))
        for w in self.form.winfo_children():w.destroy()
        for col in range(6):self.form.columnconfigure(col,weight=0,minsize=0)
        date_keys={'checkIn','checkOut','startDate','endDate','from','to','expiryDate','date'}
        for key,original,kind,optional in item[2]:
            group=ttk.Frame(self.form,style='Surface.TFrame'); self.field_groups.append((group,key))
            caption={'homestayId':'Chỗ nghỉ','bookingId':'Đơn đặt phòng','serviceId':'Dịch vụ',
                     'serviceIds':'Dịch vụ bổ sung · chọn nhiều','requestId':'Yêu cầu dịch vụ','declarationId':'Hồ sơ lưu trú',
                     'reviewId':'Đánh giá','taskId':'Công việc','incidentId':'Sự cố','userId':'Tài khoản',
                     'minPrice':'Giá từ (đ/đêm)','maxPrice':'Giá đến (đ/đêm)','guests':'Số khách' if kind!='guests' else 'Khách lưu trú',
                     'district':'Khu vực / thành phố','landmark':'Địa danh / tên đường'}.get(key,original)
            ttk.Label(group,text=caption+('' if optional else ' *'),style='Surface.TLabel',font=(self.ui_font,9,'bold')).pack(anchor='w',pady=(0,5))
            field=ttk.Frame(group,style='Surface.TFrame'); field.pack(fill='x')
            opts=choices(action,key,original)
            if key=='serviceIds':
                widget=tk.Listbox(field,height=3,selectmode='multiple',exportselection=False,bg='white',fg=C['text'],
                    selectbackground=C['soft'],selectforeground=C['ink'],relief='flat',highlightthickness=1,highlightbackground=C['line'],font=(self.ui_font,10))
            elif opts or is_reference(action,key):
                mapping={choice_title(key,v):v for v in opts}
                if opts:self.maps[key]=mapping
                widget=ttk.Combobox(field,state='readonly',values=([''] if optional else [])+list(mapping),width=20)
                if key in ('homestayId','bookingId'):widget.bind('<<ComboboxSelected>>',self.parent_changed)
            elif kind=='guests':
                widget=tk.Text(field,height=3,font=(self.ui_font,10),bg='white',fg=C['ink'],relief='flat',
                    highlightthickness=1,highlightbackground=C['line'],padx=10,pady=6)
            else:widget=ttk.Entry(field,show='*' if kind=='password' else '',width=20)
            widget.pack(side='left',fill='x',expand=True); self.inputs[key]=widget
            if kind=='photo':ttk.Button(field,text='Chọn ảnh',command=lambda w=widget:self.choose_photo(w)).pack(side='right',padx=(6,0))
            if key in date_keys:ttk.Button(field,text='Lịch',command=lambda w=widget:DatePicker(w) if not self.busy else None,width=4).pack(side='right',padx=(5,0))
            helper=''
            if kind=='guests':helper='Mỗi dòng: Họ tên | CCCD · Nhập đủ số khách trong đơn.'
            elif action in ('AUTH_REGISTER','AUTH_REGISTER_HOST') and key=='email':helper='Email cần có @, ví dụ tenban@gmail.com.'
            elif action in ('AUTH_REGISTER','AUTH_REGISTER_HOST') and key=='phone':helper='10 chữ số, bắt đầu bằng 0; chưa dùng cho tài khoản khác.'
            elif action in ('AUTH_REGISTER','AUTH_REGISTER_HOST') and key=='cccd':helper='Đủ 12 chữ số; chưa dùng cho tài khoản khác.'
            elif action in ('AUTH_REGISTER','AUTH_REGISTER_HOST') and key=='password':helper='Tối thiểu 6 ký tự. Bạn sẽ dùng mật khẩu này để đăng nhập.'
            elif action=='AUTH_LOGIN' and key=='account':helper='Dùng email hoặc số điện thoại đã đăng ký, không dùng họ tên.'
            elif action=='HOMESTAY_SEARCH' and key=='district':helper='VD: Hải Châu, Đà Nẵng hoặc hai chau.'
            elif action=='HOMESTAY_SEARCH' and key=='landmark':helper='VD: Cầu Rồng, Chợ Hàn, Bạch Đằng · Có thể gõ không dấu.'
            elif key in date_keys:helper='Định dạng YYYY-MM-DD hoặc chọn trong lịch.'
            elif kind=='csv':helper='Nhiều giá trị: phân cách bằng dấu phẩy.'
            elif kind=='photo':helper=PHOTO_HELP
            elif is_reference(action,key):helper='Chọn theo tên. Danh sách tự tải từ máy chủ.'
            if helper and action!='HOMESTAY_SEARCH':ttk.Label(group,text=helper,style='SurfaceMuted.TLabel',font=(self.ui_font,8),wraplength=400).pack(anchor='w',pady=(4,0))
            value=self.drafts.get(action,{}).get(key,'')
            if value and not is_reference(action,key):
                if isinstance(widget,tk.Text):widget.insert('1.0',value)
                elif isinstance(widget,ttk.Combobox):widget.set(next((t for t,v in self.maps.get(key,{}).items() if str(v)==str(value)),value))
                else:widget.insert(0,value)
        if item[2]:self.form_shell.pack(fill='x',after=self.hero,pady=(0,8))
        else:self.form_shell.pack_forget()
        self.submit.configure(text='Tìm chỗ nghỉ' if action=='HOMESTAY_SEARCH' else 'Tải lại danh sách' if not item[2] else title)
        if hasattr(self,'filter_toggle'):
            if action=='HOMESTAY_SEARCH':
                if any(self.inputs[k].get() for k in ('minPrice','maxPrice')):self.search_advanced=True
                self.filter_toggle.configure(text='Ẩn bộ lọc giá' if self.search_advanced else 'Lọc theo giá')
                self.filter_toggle.pack(side='right')
            else:self.filter_toggle.pack_forget()
        self.form_hint.configure(text='Các bộ lọc kết hợp với nhau. Để trống để xem tất cả.' if action=='HOMESTAY_SEARCH' else 'Các trường có dấu * là bắt buộc.' if item[2] else '')
        self.reflow_form(self.canvas.winfo_width())
        self.canvas.yview_moveto(0)
        if hasattr(self,'auth_switch'):
            if action in ('AUTH_REGISTER','AUTH_REGISTER_HOST'):
                self.auth_switch.pack(side='right');self.export_button.pack_forget()
            else:
                self.auth_switch.pack_forget()
                if action=='AUTH_LOGIN':self.export_button.pack_forget()
                else:self.export_button.pack(side='right',padx=(8,0))
        if action in ('AUTH_REGISTER','AUTH_REGISTER_HOST','AUTH_LOGIN'):
            self.results.pack_forget();self.result_label.pack_forget()
        elif not self.results.winfo_manager():self.results.pack(fill='both',expand=True)
        if self.ready and self.controller.client and not getattr(self,'menu_rebuilding',False):
            if any(is_reference(action,f[0]) for f in item[2]):self.load_choices()
            elif self.is_landing(action):self.submit_request()

    def reflow_form(self,width):
        width=width if width>100 else 850
        action=self.current[1] if self.current else ''
        columns=(5 if width>=1140 and self.search_advanced else 3 if width>=640 else 2) if action=='HOMESTAY_SEARCH' else (2 if width>=600 else 1)
        if not self.field_groups:
            self.canvas.configure(height=28);return
        if self._form_columns==columns:return
        self._form_columns=columns
        for c in range(6):self.form.columnconfigure(c,weight=1 if c<columns else 0,uniform='fields' if c<columns else '')
        row=col=0
        ordered=sorted(self.field_groups,key=lambda pair:['district','landmark','guests','minPrice','maxPrice'].index(pair[1])) if action=='HOMESTAY_SEARCH' else self.field_groups
        for group,key in ordered:
            if action=='HOMESTAY_SEARCH' and key in ('minPrice','maxPrice') and not self.search_advanced:
                group.grid_remove();continue
            wide=key in ('guests','serviceIds') and action!='HOMESTAY_SEARCH'
            if wide and col:row+=1;col=0
            group.grid(row=row,column=col,columnspan=columns if wide else 1,sticky='new',padx=(0,12),pady=(5,8))
            if wide:row+=1;col=0
            else:
                col+=1
                if col>=columns:row+=1;col=0
        self.form.update_idletasks()
        self.canvas.configure(height=min(260,max(66,self.form.winfo_reqheight()+5)))
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))

    def is_landing(self,action):
        return action in ('HOMESTAY_SEARCH','HOST_HOMESTAY_LIST','BOOKING_MY_LIST','RECEPTION_PENDING_LIST','MANAGER_LISTING_PENDING','STAFF_TASK_LIST','POLICE_LIST','ADMIN_USER_LIST','HOMESTAY_PROMOTIONS','HOST_REPORT_LIST')

    def navigate(self,action):
        if self.busy: return
        if self.nav_query.get():self.nav_query.set('')
        for node,item in self.nodes.items():
            if item[1]==action:
                self.menu.selection_set(node); self.menu.see(node); self.show_form(item); return

    def toggle(self):
        super().toggle()
        if self.booking_dialog and self.booking_dialog.winfo_exists():self.booking_dialog.set_enabled(not self.busy)

    def show_status(self):
        self.result_label.pack_forget()
        if self.results.winfo_manager():self.result_label.pack(anchor='w',before=self.results,pady=(2,8))
        else:self.result_label.pack(anchor='w',pady=(2,8))

    def select(self,event=None):
        nodes=self.menu.selection()
        if nodes and nodes[0] in self.nodes and not self.busy:
            item=self.nodes[nodes[0]]
            if not self.current or item[1]!=self.current[1]: self.show_form(item)

    def parent_changed(self,event=None):
        for key in ('serviceId','serviceIds'):
            self.drafts.get(self.current[1],{}).pop(key,None); self.selected.pop(key,None)
            w=self.inputs.get(key)
            if isinstance(w,tk.Listbox): w.selection_clear(0,'end')
            elif w: w.set('')
        self.load_choices()

    def load_choices(self,then_submit=False):
        if self.busy or not self.current or not self.controller.client: return
        action=self.current[1]; keys=[f[0] for f in self.current[2] if is_reference(action,f[0])]
        wanted={**self.drafts.get(action,{}),**{k:str(v) for k,v in self.selected.items()},**{k:v for k,v in self.values().items() if v}}
        def fetch():
            result={}
            for key in keys:
                r=self.controller.request('UI_OPTIONS',{'targetAction':action,'field':key,'homestayId':wanted.get('homestayId'),'bookingId':wanted.get('bookingId')})
                if r.get('code') in ('SESSION_EXPIRED','SESSION_REVOKED'):return {'_auth_error':r}
                if not r.get('success'): raise ValueError(r.get('message','Không tải được lựa chọn'))
                result[key]=r.get('data') or []
            return result
        def loaded(result):
            if '_auth_error' in result:
                self.receive('UI_OPTIONS',result['_auth_error']);return
            for key,rows in result.items():
                w=self.inputs[key]; mapping={option_label(row):str(row['id']) for row in rows}; self.maps[key]=mapping
                matches=set(str(wanted.get(key,'')).split(','))
                if isinstance(w,tk.Listbox):
                    w.delete(0,'end')
                    for i,(text,value) in enumerate(mapping.items()):
                        w.insert('end',text)
                        if value in matches: w.selection_set(i)
                else:
                    optional=next(f[3] for f in self.current[2] if f[0]==key)
                    w.configure(values=([''] if optional else [])+list(mapping))
                    w.set(next((text for text,value in mapping.items() if value in matches),''))
            self.result_status.set('Chọn theo tên. Dịch vụ được lọc theo Homestay hoặc đơn đã chọn.')
            if then_submit:self.submit_request()
        self.work(fetch,loaded)

    def submit_request(self):
        if not self.current or self.busy: return
        _,action,fields=self.current
        try: data=parse_fields(fields,self.values())
        except ValueError as e: messagebox.showerror('Dữ liệu chưa hợp lệ',str(e)); return
        if action=='BOOKING_CANCEL':
            self.work(lambda:self.controller.request('BOOKING_DETAIL',{'bookingId':data['bookingId']}),lambda r:self.confirm_booking_cancel(data,r))
            return
        if action in ('RECEPTION_BOOKING_REJECT','RECEPTION_CHECKOUT','ADMIN_USER_LOCK','ADMIN_USER_SET_ROLE','ADMIN_SCOPE_ASSIGN','MANAGER_LISTING_APPROVE','MANAGER_LISTING_REJECT'):
            if not messagebox.askyesno('Xác nhận',self.current[0]+' với mục đã chọn?'): return
        if action in REFRESH_ACTIONS:self.refresh_snapshot=(action,self.values(),dict(data))
        self.work(lambda:self.controller.request(action,data),lambda r:self.receive(action,r))

    def confirm_booking_cancel(self,data,response):
        if not response.get('success'):self.receive('BOOKING_DETAIL',response);return
        booking=response['data'];terms=booking.get('cancellation',{})
        if not terms.get('allowed'):
            self.result_status.set('Đơn không còn ở trạng thái cho phép hủy.');self.show_status();return
        room=booking.get('room') or {}
        text=(f"Hủy đơn #{booking['id']} · {room.get('title','Chỗ nghỉ đã đặt')}?\n"
              f"Ngày ở: {booking['check_in']} → {booking['check_out']}\n\n"
              'Hoàn cọc dự kiến: '+display('amount',terms['refundAmount'])+'\n'+terms['policy']+
              '\n\nSố tiền thực tế được kiểm tra lại khi hủy. Bạn có chắc muốn hủy đơn này?')
        if messagebox.askyesno('Xác nhận hủy phòng đã đặt',text):
            self.work(lambda:self.controller.request('BOOKING_CANCEL',data),lambda r:self.receive('BOOKING_CANCEL',r))

    def clear_results(self):
        if self.booking_dialog:
            self.booking_dialog.destroy();self.booking_dialog=None
        super().clear_results()
        self.maps={}; self.selected={}; self.history={}; self.drafts={}; self.row_data={}; self.list_action=None; self.current=None
        self.gallery_rows=[]; self.photo_cache.clear()
        self.detail_data=None;self.refresh_snapshot=None
        self.booked_room_context=None;self.trip_notice=''
        self.pending_booking_id=None;self.pending_booking_room=None
        if self.ready:
            self.detail_actions.pack_forget()
            for child in self.detail_actions.winfo_children():child.destroy()
            self.analytics.clear();self.tabs.tab(self.analytics,state='hidden');self.export_button.configure(state='disabled')
            self.gallery_search.set('')
            self.bookable_only.set(False)
            self.photo_label.configure(image=''); self.photo_label.image=None
            self.detail_encoded=None
            if hasattr(self,'photo_controls'):
                self.detail_photo_id=None
                self.show_photo_page({})
            self.history_picker.set(''); self.history_picker.configure(values=[])
            for panel in (self.cards,self.quick):
                for w in panel.winfo_children(): w.destroy()

    def receive(self,action,response):
        self.result_status.set(str(response.get('message') or ('Đã cập nhật.' if response.get('success') else 'Không thực hiện được.')))
        if not response.get('success'):
            if response.get('code') in ('SESSION_EXPIRED','SESSION_REVOKED'):
                self.clear_results();self.build_menu();self.navigate('AUTH_LOGIN')
                self.result_status.set(str(response.get('message','Phiên đã hết hạn. Hãy đăng nhập lại.')))
            self.result_label.configure(foreground=C['error'])
            self.show_status()
            return
        self.result_label.configure(foreground=C['muted'])
        if action in ('AUTH_REGISTER','AUTH_REGISTER_HOST'):
            account=(response.get('data') or {}).get('email') or self.values().get('email','')
            self.go_to_login(account=account)
            self.drafts.pop(action,None)
            kind='Chủ nhà' if action=='AUTH_REGISTER_HOST' else 'Khách hàng'
            self.result_status.set(f'Đã tạo tài khoản {kind}. Email/SĐT đã được điền sẵn; nhập mật khẩu vừa tạo rồi bấm Đăng nhập.')
            self.result_label.configure(foreground=C['green'])
            self.show_status()
            return
        if action=='AUTH_UPDATE_PROFILE' and self.controller.session:
            name=self.controller.session.user.get('fullName','Thành viên')
            self.identity.set(name);self.avatar.configure(text=initials(name))
        if action in ('AUTH_LOGIN','AUTH_LOGOUT'):
            pending_booking=self.pending_booking_room if action=='AUTH_LOGIN' else None
            self.clear_results(); self.build_menu()
            session=self.controller.session
            if session:
                if session.role=='CUSTOMER' and pending_booking:
                    self.card_book(pending_booking)
                else:
                    landing={'CUSTOMER':'HOMESTAY_SEARCH','HOST':'HOST_HOMESTAY_LIST','MANAGER':'MANAGER_LISTING_PENDING','RECEPTIONIST':'RECEPTION_PENDING_LIST','STAFF':'STAFF_TASK_LIST','POLICE':'POLICE_LIST','ADMIN':'ADMIN_USER_LIST'}
                    self.navigate(landing[session.role])
            return
        if action=='HOST_HOMESTAY_CREATE':
            self.navigate('HOST_HOMESTAY_LIST');self.drafts.pop(action,None);return
        if action=='BOOKING_CANCEL':
            self.trip_notice=str(response.get('message','Đã hủy đơn.'))
            self.selected.pop('bookingId',None);self.drafts.pop(action,None);self.navigate('BOOKING_MY_LIST');return
        if action in ('MANAGER_LISTING_APPROVE','MANAGER_LISTING_REJECT'):
            self.selected.pop('homestayId',None)
            self.navigate('MANAGER_LISTING_PENDING')
            self.drafts.pop(action,None);return
        data=response.get('data')
        if data is not None:self.export_button.configure(state='normal')
        if action in REPORT_ACTIONS and isinstance(data,dict):
            self.render_detail(data,False)
            self.analytics.render(data);self.tabs.tab(self.analytics,state='normal');self.tabs.select(self.analytics)
            self.quick.pack_forget();self.historybar.pack(fill='x',before=self.tabs,pady=(0,7));self.result_label.pack_forget()
            return
        if isinstance(data,list):
            self.result_label.pack_forget()
            self.history[action]=data
            names={i[1]:i[0] for i in self.nodes.values()}
            self.history_actions={names.get(a,a):a for a in self.history}
            self.history_picker.configure(values=list(self.history_actions)); self.render_list(action,data)
        else: self.render_detail(data)

    def restore_history(self,event=None):
        if self.busy: return
        action=self.history_actions.get(self.history_picker.get())
        if action: self.render_list(action,self.history[action])

    def render_list(self,action,rows):
        self.list_action=action; self.table.delete(*self.table.get_children()); self.row_data={}
        rows=[r for r in rows if isinstance(r,dict)]
        keys=list(dict.fromkeys(k for r in rows for k,v in r.items() if not isinstance(v,(list,dict)) and k not in ('password_hash','token','_photo','_photo_count')))
        self.table['columns']=keys
        for key in keys: self.table.heading(key,text=label(key)); self.table.column(key,width=220 if key in ('title','homestay','description','content') else 145,stretch=False)
        for index,row in enumerate(rows):
            node=self.table.insert('','end',values=[display(k,row.get(k)) for k in keys],tags=('even',) if index%2 else ()); self.row_data[node]=row
        for w in self.quick.winfo_children(): w.destroy()
        ttk.Label(self.quick,text=f'{len(rows)} kết quả  ·  Chọn một dòng để thao tác',style='Muted.TLabel').pack(side='left',padx=(0,10))
        field=entity_field(action)
        actions={'homestayId':[('Chi tiết','HOMESTAY_DETAIL'),('Đặt phòng','BOOKING_CREATE'),('Sửa','HOST_HOMESTAY_UPDATE'),('Duyệt','MANAGER_LISTING_APPROVE'),('Yêu cầu sửa','MANAGER_LISTING_REJECT')],
         'bookingId':[('Chi tiết','BOOKING_DETAIL'),('Cọc','BOOKING_PAY_DEPOSIT'),('Duyệt','RECEPTION_BOOKING_APPROVE'),('Check-in','RECEPTION_CHECKIN'),('Thu tiền','RECEPTION_COLLECT_REMAINING'),('Check-out','RECEPTION_CHECKOUT')],
         'requestId':[('Cập nhật','SERVICE_REQUEST_UPDATE')],'declarationId':[('Chi tiết','POLICE_DETAIL')],
         'serviceId':[('Chỉnh sửa','HOST_SERVICE_UPDATE')],'taskId':[('Tiến độ','STAFF_TASK_UPDATE')]}.get(field,[])
        available={i[1] for i in self.nodes.values()}
        for text,target in actions:
            if target in available:
                callback=self.book_selected if target=='BOOKING_CREATE' else lambda a=target:self.navigate(a)
                ttk.Button(self.quick,text=text,command=callback).pack(side='left',padx=2)
        if action=='HOMESTAY_SEARCH':self.bookable_toggle.pack(side='right',padx=8)
        else:self.bookable_toggle.pack_forget();self.bookable_only.set(False)
        room_sorts=['Phòng đặt được trước','Tên chỗ nghỉ A → Z','Giá: thấp đến cao','Giá: cao đến thấp']
        sort_values=['Đơn mới nhất','Ngày nhận phòng gần nhất'] if action=='BOOKING_MY_LIST' else room_sorts
        self.sort_picker.configure(values=sort_values)
        if self.sort_order.get() not in sort_values:self.sort_order.set(sort_values[0])
        if field=='homestayId' or action=='BOOKING_MY_LIST': self.render_cards(rows); self.tabs.select(0)
        else: self.tabs.select(1)
        if action=='HOMESTAY_SEARCH':
            self.historybar.pack_forget();self.quick.pack_forget()
        else:
            self.historybar.pack(fill='x',before=self.tabs,pady=(0,7))
            self.quick.pack(fill='x',before=self.tabs,pady=(0,6))
        for title,a in getattr(self,'history_actions',{}).items():
            if a==action: self.history_picker.set(title)
        if not rows: self.result_status.set('Không có kết quả trong phạm vi hoặc bộ lọc hiện tại.')
        if action=='BOOKING_MY_LIST' and self.trip_notice:
            self.result_status.set(self.trip_notice);self.show_status()
        if action=='HOST_HOMESTAY_LIST':
            pending=sum(r.get('status') in ('PENDING','NEEDS_REVISION') for r in rows)
            if pending:
                self.result_status.set(f'{pending} chỗ nghỉ đang chờ duyệt/chỉnh sửa. Quản lý được phân công duyệt xong thì Khách hàng mới tìm và đặt được. Nếu chưa gán Quản lý, mở Quản lý nhân sự → Gán nhân sự.')
                self.show_status()

    def render_cards(self,rows):
        self.gallery_rows=list(rows)
        self.refresh_gallery()

    def gallery_resized(self,event):
        self.gallery.itemconfigure(self.cards_window,width=event.width)
        if self._gallery_job:self.after_cancel(self._gallery_job)
        self._gallery_job=self.after(140,self.refresh_gallery)

    def refresh_gallery(self):
        if not hasattr(self,'cards'):return
        if self._gallery_job:
            self.after_cancel(self._gallery_job)
        self._gallery_job=None
        width=self.gallery.winfo_width()
        width=width if width>100 else 900
        columns=3 if width>=1050 else 2 if width>=640 else 1
        card_width=max(240,(width-18*columns)//columns)
        query=self.normalized(self.gallery_search.get().strip())
        trips=self.list_action=='BOOKING_MY_LIST'
        rows=[r for r in self.gallery_rows if not query or query in self.normalized(str(r.get('homestay' if trips else 'title',''))+' '+str(r.get('address','')))]
        def price(row):
            try:return float(row.get('price_per_night') or 0)
            except (ValueError,TypeError):return 0
        if self.bookable_only.get():rows=[r for r in rows if price(r)>0 and r.get('status')=='APPROVED']
        order=self.sort_order.get()
        if trips:
            rows.sort(key=lambda r:(str(r.get('check_in','')),r['id']) if order=='Ngày nhận phòng gần nhất' else -int(r['id']))
        elif order.startswith('Giá:'):
            rows.sort(key=lambda r:(price(r)<=0, price(r) if 'thấp đến cao' in order else -price(r)))
        elif order=='Phòng đặt được trước':rows.sort(key=lambda r:(price(r)<=0,self.normalized(r.get('title',''))))
        else:rows.sort(key=lambda r:self.normalized(r.get('title','')))
        self.visible_gallery_rows=list(rows)
        for widget in self.cards.winfo_children():widget.destroy()
        for i in range(6):self.cards.columnconfigure(i,weight=1 if i<columns else 0,uniform='rooms' if i<columns else '')
        self.gallery_columns=columns
        self.tabs.tab(0,text=('Chuyến đi' if trips else 'Chỗ nghỉ')+f' ({len(rows)})')
        self.card_booking_buttons={};self.trip_buttons={}
        if not rows:
            empty=ttk.Frame(self.cards,padding=(30,35)); empty.grid(sticky='ew')
            moderation=self.list_action=='MANAGER_LISTING_PENDING' and not query
            ttk.Label(empty,text='Bạn chưa có chuyến đi nào' if trips else 'Không có bài đăng chờ duyệt' if moderation else 'Chưa có chỗ nghỉ phù hợp',font=(self.ui_font,17,'bold'),foreground=C['ink']).pack(anchor='w')
            ttk.Label(empty,text='Chọn chỗ nghỉ để bắt đầu chuyến đi. Đơn đã đặt sẽ xuất hiện ở đây cùng ảnh phòng.' if trips and not query else 'Chỉ bài PENDING của chỗ nghỉ được phân công xuất hiện tại đây. Chủ nhà gán Quản lý trong Quản lý nhân sự → Gán nhân sự.' if moderation else 'Thử điều chỉnh bộ lọc hoặc xóa từ khóa tìm nhanh.',style='Muted.TLabel').pack(anchor='w',pady=8)
            if trips and not query:ttk.Button(empty,text='Tìm phòng',command=lambda:self.navigate('HOMESTAY_SEARCH'),style='Primary.TButton').pack(anchor='w',pady=8)
            if query:ttk.Button(empty,text='Xóa tìm nhanh',command=lambda:self.gallery_search.set('')).pack(anchor='w',pady=8)
            return
        for i,row in enumerate(rows):
            panel=RoundedPanel(self.cards,padding=14,width=card_width)
            panel.grid(row=i//columns,column=i%columns,sticky='nsew',padx=(0,12),pady=(0,14))
            card=panel.body; image_width=max(200,card_width-28); image_height=160 if columns>=2 else 220
            art=tk.Canvas(card,height=image_height,bg=C['soft'],highlightthickness=0)
            art.pack(fill='x')
            if row.get('_photo'):
                try:
                    img=self.cover_image(row['_photo'],image_width,image_height)
                    art.create_image(0,0,image=img,anchor='nw');art.image=img
                except (tk.TclError,ValueError,OSError):
                    art.create_text(22,image_height//2,text='Ảnh chưa tải được',anchor='w',fill=C['muted'])
            else:
                art.create_text(22,image_height//2-10,text='Chỗ nghỉ của bạn',anchor='w',fill=C['green'],font=(self.ui_font,15,'bold'))
                art.create_text(22,image_height//2+18,text='Cơ sở chưa cung cấp ảnh',anchor='w',fill=C['muted'],font=(self.ui_font,9))
            district=str(row.get('district') or 'Đà Nẵng')
            badge=tk.Label(art,text=display('booking_status',row.get('booking_status')) if trips else district,bg='white',fg=C['ink'],font=(self.ui_font,8,'bold'),padx=9,pady=4)
            badge.place(x=10,y=10)
            customer=not self.controller.session or self.controller.session.role=='CUSTOMER'
            if trips:
                button=ttk.Button(art,text='Xem phòng',command=lambda bid=row['id']:self.open_booked_room(bid),style='Primary.TButton')
                button.place(relx=1,x=-9,y=9,anchor='ne');self.trip_buttons[row['id']]={'room':button}
            elif customer:
                available=price(row)>0 and row.get('status')=='APPROVED'
                button=ttk.Button(art,text='Đặt phòng' if available else 'Liên hệ báo giá',style='Primary.TButton' if available else 'TButton',
                                  command=(lambda r=row:self.card_book(r)) if available else (lambda r=row:self.card_detail(r)))
                button.place(relx=1,x=-9,y=9,anchor='ne');self.card_booking_buttons[row['id']]=button
            if row.get('_photo_count',0)>1:
                tk.Label(art,text=str(row['_photo_count'])+' ảnh',bg=C['nav'],fg='white',font=(self.ui_font,8),padx=7,pady=3).place(relx=1,rely=1,x=-9,y=-9,anchor='se')
            title=str(row.get('homestay' if trips else 'title') or 'Chỗ nghỉ')
            parts=title.split(' · ',1)
            tk.Label(card,text=parts[0],bg='white',fg=C['ink'],font=(self.ui_font,13,'bold'),
                     wraplength=image_width,anchor='w',justify='left').pack(fill='x',pady=(10,3))
            if len(parts)>1:
                tk.Label(card,text=parts[1],bg='white',fg=C['muted'],font=(self.ui_font,9),wraplength=image_width,
                         anchor='w',justify='left').pack(fill='x',pady=(0,5))
            has_price=price(row)>0
            price_bar=tk.Frame(card,bg='white');price_bar.pack(fill='x',pady=(0,2))
            tk.Label(price_bar,text=display('total_amount',row.get('total_amount')) if trips else display('price_per_night',row.get('price_per_night')),bg='white',fg=C['green'],
                     font=(self.ui_font,15,'bold'),anchor='w').pack(side='left')
            source='Nguồn chính thức:' in str(row.get('description',''))
            note='Giá tham khảo / đêm · Cần xác nhận' if source and has_price else '/ đêm' if has_price else 'Chưa có giá xác nhận · Chưa mở đặt trực tuyến'
            if trips:note=f"Đơn #{row['id']} · {row.get('check_in','')} → {row.get('check_out','')}"
            tk.Label(card,text=note,bg='white',fg=C['muted'],font=(self.ui_font,8),anchor='w',wraplength=image_width,justify='left').pack(fill='x',pady=(0,8))
            tk.Label(card,text=str(row.get('address','')),bg='white',fg=C['muted'],font=(self.ui_font,9),
                     wraplength=image_width,justify='left',anchor='w').pack(fill='x',pady=(0,4))
            meta=f"Tối đa {row.get('max_guests','—')} khách"
            if trips:meta=f"{row.get('guest_count','—')} khách · "+display('payment_status',row.get('payment_status'))
            if self.controller.session and self.controller.session.role!='CUSTOMER':meta+='  ·  '+display('status',row.get('status'))
            tk.Label(card,text=meta,bg='white',fg='#59735d',font=(self.ui_font,9),anchor='w').pack(fill='x')
            tk.Frame(card,bg=C['line'],height=1).pack(fill='x',pady=8)
            buttons=ttk.Frame(card,style='Surface.TFrame');buttons.pack(fill='x')
            if trips:
                button=ttk.Button(buttons,text='Chi tiết đơn',command=lambda bid=row['id']:self.open_booking_detail(bid))
                button.pack(side='left',fill='x',expand=True);self.trip_buttons[row['id']]['detail']=button
                if row.get('booking_status') in ('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED'):
                    button=ttk.Button(buttons,text='Hủy đơn',style='Danger.TButton',command=lambda bid=row['id']:self.cancel_selected_booking(bid))
                    button.pack(side='right',padx=(5,0));self.trip_buttons[row['id']]['cancel']=button
            else:ttk.Button(buttons,text='Xem phòng  →',command=lambda r=row:self.card_detail(r)).pack(side='left',fill='x',expand=True)
            if self.controller.session and self.controller.session.role=='MANAGER' and row.get('status')=='PENDING':
                ttk.Button(buttons,text='Duyệt',style='Primary.TButton',command=lambda r=row:self.moderate_room(r)).pack(side='right',padx=(7,0))

    def pick_row(self,event=None):
        if self.busy: return
        nodes=self.table.selection()
        if not nodes or nodes[0] not in self.row_data: return
        row=self.row_data[nodes[0]]; field=entity_field(self.list_action)
        if field:
            value=row.get('booking_id') if field=='bookingId' and row.get('booking_id') else row.get('id',row.get('code'))
            if value is not None: self.selected[field]=value
        if row.get('homestay_id'): self.selected['homestayId']=row['homestay_id']
        self.render_detail(row,False)
        # Populate the current form only on an explicit row selection.
        if field in self.inputs:
            w=self.inputs[field]
            if isinstance(w,ttk.Combobox):
                w.set(next((text for text,value in self.maps.get(field,{}).items() if value==str(self.selected.get(field))),''))
            if field in ('homestayId','bookingId') and any(k in self.inputs for k in ('serviceId','serviceIds')):
                self.parent_changed()

    def open_selected(self,event=None):
        if self.busy: return
        field=entity_field(self.list_action)
        action={'homestayId':'HOMESTAY_DETAIL','bookingId':'BOOKING_DETAIL','declarationId':'POLICE_DETAIL','taskId':'STAFF_TASK_DETAIL'}.get(field)
        if action in {i[1] for i in self.nodes.values()} and field in self.selected:
            self.work(lambda:self.controller.request(action,{field:self.selected[field]}),lambda r:self.receive(action,r))
        else: self.tabs.select(2)

    def card_detail(self,row):
        if self.busy: return
        self.selected['homestayId']=row['id']
        if row.get('status')!='APPROVED': self.render_detail(row); return
        self.work(lambda:self.controller.request('HOMESTAY_DETAIL',{'homestayId':row['id']}),lambda r:self.receive('HOMESTAY_DETAIL',r))

    def open_booking_detail(self,booking_id):
        if self.busy:return
        self.selected['bookingId']=booking_id
        self.work(lambda:self.controller.request('BOOKING_DETAIL',{'bookingId':booking_id}),lambda r:self.receive('BOOKING_DETAIL',r))

    def open_booked_room(self,booking_id):
        if self.busy:return
        self.selected['bookingId']=booking_id
        def received(response):
            if not response.get('success'):self.receive('BOOKING_DETAIL',response);return
            booking=response['data'];room=booking.get('room')
            if not room:
                self.result_status.set('Không còn thông tin phòng. Bạn vẫn có thể xem thông tin và xử lý đơn đã đặt.');self.show_status()
                self.render_detail(booking);return
            room={**room,'_photo':booking.get('_photo'),'_photo_count':booking.get('_photo_count',0)}
            self.form_shell.pack_forget()
            self.render_detail(room,booking_context=booking)
        self.work(lambda:self.controller.request('BOOKING_DETAIL',{'bookingId':booking_id}),received)

    def cancel_selected_booking(self,booking_id):
        if self.busy:return
        self.selected['bookingId']=booking_id
        self.navigate('BOOKING_CANCEL')

    def card_book(self,row):
        if self.busy: return
        if 'price_per_night' in row and float(row.get('price_per_night') or 0)<=0:
            self.card_detail(row);return
        if not self.controller.session:
            self.pending_booking_id=row['id'];self.pending_booking_room=dict(row);self.go_to_login();return
        if self.controller.session.role!='CUSTOMER':return
        if self.booking_dialog and self.booking_dialog.winfo_exists():self.booking_dialog.lift();return
        self.selected['homestayId']=row['id']
        self.booking_dialog=BookingDialog(self,row);self.booking_dialog.load()

    def book_selected(self):
        hid=self.selected.get('homestayId')
        row=next((r for r in self.gallery_rows if str(r.get('id'))==str(hid)),None)
        if row:self.card_book(row)
        else:self.navigate('HOMESTAY_SEARCH')

    def moderate_room(self,row,reject=False):
        if self.busy or not self.controller.session or self.controller.session.role!='MANAGER':return
        if row.get('status')!='PENDING':return
        self.selected['homestayId']=row['id']
        self.navigate('MANAGER_LISTING_REJECT' if reject else 'MANAGER_LISTING_APPROVE')

    def render_detail(self,data,focus=True,booking_context=None):
        self.detail_data=data
        self.booked_room_context=booking_context
        self.render_detail_actions(data)
        if hasattr(self,'photo_label'):
            self.photo_label.configure(image=''); self.photo_label.image=None
            self.detail_encoded=None
            if isinstance(data,dict) and data.get('_photo'):
                try:
                    self.detail_encoded=data['_photo'];self.paint_detail_photo()
                except (tk.TclError,ValueError,OSError): pass
            if hasattr(self,'photo_controls'):
                booked=booking_context or (data if isinstance(data,dict) and data.get('homestay_id') and 'booking_status' in data else None)
                self.detail_photo_id=(booked['id'] if booked else data.get('id')) if isinstance(data,dict) and data.get('_photo') else None
                self.detail_photo_field='bookingId' if booked else 'homestayId'
                self.detail_photo_action='BOOKING_ROOM_PHOTO' if booked else 'LISTING_PHOTO' if isinstance(data,dict) and data.get('status') in ('PENDING','NEEDS_REVISION') else 'HOMESTAY_PHOTO'
                self.detail_photo_index=0
                self.detail_photo_count=data.get('_photo_count',1) if self.detail_photo_id else 0
                self.show_photo_page({'photoCount':self.detail_photo_count,'photoIndex':0})
        self.output.configure(state='normal'); self.output.delete('1.0','end')
        if isinstance(data,dict):
            priority=('title','homestay','full_name','service_name','target','content','booking_status','status',
                      'address','district','check_in','check_out','guest_count','price_per_night','total_amount',
                      'deposit_amount','remaining_amount','max_guests','amenities','nearby_landmarks','description')
            data={**{k:data[k] for k in priority if k in data},**{k:v for k,v in data.items() if k not in priority}}
        self.output.insert('1.0','\n'.join(detail_text(data)) if data is not None else 'Không có dữ liệu bổ sung.')
        for index,line in enumerate(self.output.get('1.0','end').splitlines(),1):
            if line.strip() and line.strip().isupper():self.output.tag_add('section',f'{index}.0',f'{index}.end')
        self.output.configure(state='disabled')
        if focus: self.tabs.select(2)

    def render_detail_actions(self,data):
        for child in self.detail_actions.winfo_children():child.destroy()
        self.detail_actions.pack_forget()
        booking=self.booked_room_context or (data if isinstance(data,dict) and data.get('homestay_id') and 'booking_status' in data else None)
        if booking and self.controller.session and self.controller.session.role=='CUSTOMER':
            self.detail_actions.pack(fill='x',before=self.detail_split)
            bid=booking['id']
            if self.booked_room_context:
                ttk.Label(self.detail_actions,text=f'Phòng của đơn #{bid} · Ảnh/thông tin hiện tại; giá và lịch ở theo đơn.',style='SurfaceMuted.TLabel',wraplength=390).pack(side='left',fill='x',expand=True)
                ttk.Button(self.detail_actions,text='Về chi tiết đơn',command=lambda:self.open_booking_detail(bid)).pack(side='right')
            else:
                ttk.Label(self.detail_actions,text=f'Đơn #{bid} · '+display('booking_status',booking['booking_status']),style='SurfaceMuted.TLabel',wraplength=300).pack(side='left',fill='x',expand=True)
                ttk.Button(self.detail_actions,text='Xem phòng đã đặt',style='Primary.TButton',command=lambda:self.open_booked_room(bid)).pack(side='right')
            if booking['booking_status'] in ('WAITING_DEPOSIT','PENDING_APPROVAL','APPROVED'):
                ttk.Button(self.detail_actions,text='Đặt nhầm? Hủy đơn',style='Danger.TButton',command=lambda:self.cancel_selected_booking(bid)).pack(side='right',padx=6)
            return
        if not isinstance(data,dict) or 'price_per_night' not in data or not data.get('id'):return
        self.detail_actions.pack(fill='x',before=self.detail_split)
        status=data.get('status');session=self.controller.session
        if status=='APPROVED':
            priced=float(data.get('price_per_night') or 0)>0
            ttk.Label(self.detail_actions,text='Chọn ngày và số khách để đặt chỗ nghỉ này.' if priced else 'Phòng chưa có giá xác nhận. Vui lòng liên hệ cơ sở trong phần mô tả.',
                      style='SurfaceMuted.TLabel',wraplength=620).pack(side='left',fill='x',expand=True)
            if priced and (not session or session.role=='CUSTOMER'):
                ttk.Button(self.detail_actions,text='Đặt phòng này',style='Primary.TButton',command=lambda:self.card_book(data)).pack(side='right')
        elif status in ('PENDING','NEEDS_REVISION'):
            ttk.Label(self.detail_actions,text='Bài đăng đang chờ duyệt/chỉnh sửa, chưa hiển thị cho Khách hàng.',style='SurfaceMuted.TLabel',wraplength=550).pack(side='left',fill='x',expand=True)
            if session and session.role=='MANAGER' and status=='PENDING':
                ttk.Button(self.detail_actions,text='Duyệt bài đăng',style='Primary.TButton',command=lambda:self.moderate_room(data)).pack(side='right')
                ttk.Button(self.detail_actions,text='Yêu cầu sửa',command=lambda:self.moderate_room(data,True)).pack(side='right',padx=7)

    def show_photo_page(self,payload):
        encoded=payload.get('imageBase64')
        if encoded:
            try:
                self.detail_encoded=encoded;self.paint_detail_photo()
            except (tk.TclError,ValueError,OSError): pass
        self.detail_photo_index=payload.get('photoIndex',0)
        self.detail_photo_count=payload.get('photoCount',0)
        self.photo_caption.configure(text=f'Ảnh {self.detail_photo_index+1}/{self.detail_photo_count}' if self.detail_photo_count else '')
        self.photo_prev.configure(state='normal' if self.detail_photo_index>0 else 'disabled')
        self.photo_next.configure(state='normal' if self.detail_photo_index+1<self.detail_photo_count else 'disabled')
        self.detail_resized(force=True)

    def detail_resized(self,event=None,force=False):
        width=self.detail_split.winfo_width()
        horizontal=width>=850 if width>100 else True
        if horizontal==self._detail_horizontal and not force:return
        self._detail_horizontal=horizontal
        self.detail_media.configure(width=400,height=190 if not horizontal else 280)
        for column in (0,1):self.detail_split.columnconfigure(column,weight=0,uniform='')
        for row in (0,1):self.detail_split.rowconfigure(row,weight=0)
        if not self.detail_photo_count:
            self.detail_media.grid_remove()
            self.detail_text.grid(row=0,column=0,columnspan=2,sticky='nsew')
            self.detail_split.columnconfigure(0,weight=1);self.detail_split.rowconfigure(0,weight=1)
        elif horizontal:
            self.detail_media.grid(row=0,column=0,columnspan=1,sticky='nsew')
            self.detail_text.grid(row=0,column=1,columnspan=1,sticky='nsew')
            self.detail_split.columnconfigure(0,weight=2,uniform='detail');self.detail_split.columnconfigure(1,weight=3,uniform='detail')
            self.detail_split.rowconfigure(0,weight=1)
        else:
            self.detail_media.grid(row=0,column=0,columnspan=2,sticky='nsew')
            self.detail_text.grid(row=1,column=0,columnspan=2,sticky='nsew')
            self.detail_split.columnconfigure(0,weight=1);self.detail_split.rowconfigure(1,weight=1)
        if self.detail_encoded:self.paint_detail_photo()

    def paint_detail_photo(self):
        size=(320,250) if self._detail_horizontal is not False else (680,140)
        img=self.cover_image(self.detail_encoded,*size,crop=False)
        self.photo_label.configure(image=img);self.photo_label.image=img

    def load_photo_page(self,step):
        if self.busy or not self.detail_photo_id: return
        index=self.detail_photo_index+step
        if not 0<=index<self.detail_photo_count: return
        def receive(response):
            if response.get('success'): self.show_photo_page(response['data'])
            elif response.get('code') in ('SESSION_EXPIRED','SESSION_REVOKED'):self.receive(self.detail_photo_action,response)
            else: messagebox.showerror('Ảnh phòng',response.get('message','Không tải được ảnh'))
        self.work(lambda:self.controller.request(self.detail_photo_action,{self.detail_photo_field:self.detail_photo_id,'photoIndex':index}),receive)

    def cover_image(self,encoded,width,height,crop=True):
        key=(hash(encoded),int(width),int(height),crop)
        if key in self.photo_cache:return self.photo_cache[key]
        try:
            from PIL import Image, ImageOps, ImageTk, ImageDraw
            raw=base64.b64decode(encoded)
            source=Image.open(io.BytesIO(raw)).convert('RGB')
            if crop:picture=ImageOps.fit(source,(int(width),int(height)),method=Image.Resampling.LANCZOS)
            else:picture=ImageOps.pad(source,(int(width),int(height)),method=Image.Resampling.LANCZOS,color='white')
            mask=Image.new('L',picture.size,0);ImageDraw.Draw(mask).rounded_rectangle((0,0,width-1,height-1),radius=10,fill=255)
            picture=picture.convert('RGBA');picture.putalpha(mask)
            img=ImageTk.PhotoImage(picture,master=self)
        except ImportError:
            img=tk.PhotoImage(data=encoded,master=self)
            factor=max(1,math.ceil(img.width()/width),math.ceil(img.height()/height))
            img=img.subsample(factor,factor)
        if len(self.photo_cache)>160:self.photo_cache.clear()
        self.photo_cache[key]=img
        return img

    def destroy(self):
        if self._refresh_job:
            try:self.after_cancel(self._refresh_job)
            except tk.TclError:pass
        if self._gallery_job:
            try:self.after_cancel(self._gallery_job)
            except tk.TclError:pass
        super().destroy()

    def choose_photo(self,widget):
        filename=filedialog.askopenfilename(title='Ảnh bìa Homestay (tối đa 10 MB)',filetypes=[('Ảnh JPG / PNG / WebP','*.jpg *.jpeg *.png *.webp'),('Tất cả tệp','*.*')])
        if filename:
            widget.delete(0,'end'); widget.insert(0,filename)
