"""Book one selected room without navigating away from the gallery."""
from datetime import date, timedelta
import tkinter as tk
from tkinter import ttk

from common.form_rules import validate_fields
from common.ui_theme import COLORS as C
from client.views.date_picker import DatePicker
from client.views.presentation import display


class BookingDialog(tk.Toplevel):
    def __init__(self, app, room):
        super().__init__(app)
        self.app=app;self.room=dict(room);self.room_id=room['id']
        self.loaded=False;self.saving=False;self.result=None;self.controls=[]
        self.service_vars={};self.services=[];self.promos=[];self.ranges=[]
        self.title('Đặt phòng đã chọn • F5 Stay');self.configure(bg='white')
        self.transient(app);self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda _:self.close())
        width=min(800,app.winfo_screenwidth()-50);height=min(690,app.winfo_screenheight()-90)
        self.geometry(f'{width}x{height}+{max(10,app.winfo_rootx()+(app.winfo_width()-width)//2)}+{max(20,app.winfo_rooty()+(app.winfo_height()-height)//2)}')
        self.minsize(620,540)
        self.columnconfigure(0,weight=1);self.rowconfigure(2,weight=1)
        header=ttk.Frame(self,style='Surface.TFrame',padding=(22,16,22,10));header.grid(row=0,column=0,sticky='ew')
        ttk.Label(header,text='ĐẶT PHÒNG ĐÃ CHỌN',style='SurfaceMuted.TLabel',font=(app.ui_font,9,'bold')).pack(anchor='w')
        self.room_title=ttk.Label(header,text=room.get('title','Chỗ nghỉ'),style='Surface.TLabel',font=(app.ui_font,18,'bold'),wraplength=710)
        self.room_title.pack(anchor='w',pady=(5,4))
        self.address=ttk.Label(header,text=room.get('address',''),style='SurfaceMuted.TLabel',wraplength=710);self.address.pack(anchor='w')
        summary=ttk.Frame(self,style='Surface.TFrame',padding=(22,0,22,10));summary.grid(row=1,column=0,sticky='ew')
        if room.get('_photo'):
            photo=ttk.Label(summary,style='Surface.TLabel')
            try:
                photo.image=app.cover_image(room['_photo'],100,65);photo.configure(image=photo.image);photo.pack(side='left',padx=(0,12))
            except (tk.TclError,ValueError,OSError):pass
        self.room_price=ttk.Label(summary,text='',style='Surface.TLabel',font=(app.ui_font,12,'bold'));self.room_price.pack(side='left')
        ttk.Button(summary,text='Đổi phòng',command=self.close,style='Quiet.TButton').pack(side='right')
        # One scrolling body. The room and the final action stay visible.
        wrap=ttk.Frame(self,style='Surface.TFrame');wrap.grid(row=2,column=0,sticky='nsew')
        self.canvas=tk.Canvas(wrap,bg='white',highlightthickness=0);self.canvas.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(wrap,command=self.canvas.yview);scroll.pack(side='right',fill='y');self.canvas.configure(yscrollcommand=scroll.set)
        body=ttk.Frame(self.canvas,style='Surface.TFrame',padding=(22,4,16,8));self.body=body
        window=self.canvas.create_window((0,0),window=body,anchor='nw')
        body.bind('<Configure>',lambda _:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(window,width=e.width))
        self.bind('<MouseWheel>',self.scroll_body,add='+')
        body.columnconfigure(0,weight=1);body.columnconfigure(1,weight=1)
        today=date.today()
        self.vars={'checkIn':tk.StringVar(value=today.isoformat()),'checkOut':tk.StringVar(value=(today+timedelta(days=1)).isoformat()),
                   'guestCount':tk.StringVar(value='1'),'promoCode':tk.StringVar()}
        self.inputs={}
        for col,(key,caption) in enumerate((('checkIn','Ngày nhận phòng'),('checkOut','Ngày trả phòng'))):
            box=ttk.Frame(body,style='Surface.TFrame');box.grid(row=0,column=col,sticky='ew',padx=(0,12),pady=(0,10))
            ttk.Label(box,text=caption,style='Surface.TLabel',font=(app.ui_font,10,'bold')).pack(anchor='w',pady=(0,5))
            line=ttk.Frame(box,style='Surface.TFrame');line.pack(fill='x')
            entry=ttk.Entry(line,textvariable=self.vars[key],width=13);entry.pack(side='left',fill='x',expand=True)
            self.inputs[key]=entry;self.controls.append(entry)
            button=ttk.Button(line,text='Chọn ngày',command=lambda w=entry:DatePicker(w));button.pack(side='left',padx=(5,0));self.controls.append(button)
        guests=ttk.Frame(body,style='Surface.TFrame');guests.grid(row=1,column=0,columnspan=2,sticky='ew',pady=(0,8))
        ttk.Label(guests,text='Số khách',style='Surface.TLabel',font=(app.ui_font,10,'bold')).pack(side='left',padx=(0,12))
        spin=ttk.Spinbox(guests,from_=1,to=int(room.get('max_guests') or 1),textvariable=self.vars['guestCount'],width=5)
        spin.pack(side='left');self.controls.append(spin);self.inputs['guestCount']=spin
        self.capacity=ttk.Label(guests,text='',style='SurfaceMuted.TLabel');self.capacity.pack(side='left',padx=12)
        ttk.Label(body,text='Ngày theo dạng YYYY-MM-DD. Bạn có thể bấm Chọn ngày để dùng lịch.',style='SurfaceMuted.TLabel',font=(app.ui_font,9)).grid(row=2,column=0,columnspan=2,sticky='w',pady=(0,9))
        self.extra_button=ttk.Button(body,text='+ Thêm dịch vụ / mã giảm giá (tùy chọn)',command=self.toggle_extras,style='Quiet.TButton')
        self.extra_button.grid(row=3,column=0,columnspan=2,sticky='w',pady=(0,5));self.controls.append(self.extra_button)
        self.extras=ttk.Frame(body,style='Surface.TFrame');self.extras_open=False
        self.service_box=ttk.Frame(self.extras,style='Surface.TFrame');self.service_box.pack(fill='x')
        ttk.Label(self.extras,text='Mã giảm giá',style='Surface.TLabel').pack(anchor='w',pady=(8,4))
        self.promo=ttk.Combobox(self.extras,textvariable=self.vars['promoCode'],width=25)
        self.promo.pack(fill='x',padx=(0,12));self.inputs['promoCode']=self.promo;self.controls.append(self.promo)
        self.message=tk.StringVar(value='Đang tải giá, dịch vụ và lịch phòng…')
        self.message_label=ttk.Label(body,textvariable=self.message,style='SurfaceMuted.TLabel',wraplength=700)
        self.message_label.grid(row=5,column=0,columnspan=2,sticky='ew',pady=(10,2))
        footer=tk.Frame(self,bg=C['soft'],padx=22,pady=12);footer.grid(row=3,column=0,sticky='ew')
        self.estimate=tk.StringVar();self.deposit=tk.StringVar()
        ttk.Label(footer,textvariable=self.estimate,background=C['soft'],foreground=C['ink'],font=(app.ui_font,14,'bold')).pack(anchor='w')
        ttk.Label(footer,textvariable=self.deposit,background=C['soft'],foreground=C['muted'],wraplength=700).pack(anchor='w',pady=(3,8))
        actions=tk.Frame(footer,bg=C['soft']);actions.pack(fill='x')
        self.cancel=ttk.Button(actions,text='Quay lại chọn phòng',command=self.close);self.cancel.pack(side='left')
        self.confirm=ttk.Button(actions,text='Xác nhận đặt phòng',style='Primary.TButton',command=self.submit);self.confirm.pack(side='right')
        self.next_button=ttk.Button(actions,text='Tiếp tục đặt cọc',style='Primary.TButton',command=self.pay_deposit)
        self.view_room_button=ttk.Button(actions,text='Xem phòng đã đặt',command=self.view_booked_room)
        for value in self.vars.values():value.trace_add('write',lambda *_:self.update_estimate())
        self.update_estimate();self.set_enabled(False)
        self.grab_set();self.inputs['checkIn'].focus_set()

    def scroll_body(self,event):
        widget=self.winfo_containing(event.x_root,event.y_root)
        if isinstance(widget,(ttk.Spinbox,ttk.Combobox)):return
        self.canvas.yview_scroll(-3 if event.delta>0 else 3,'units');return 'break'

    def toggle_extras(self):
        self.extras_open=not self.extras_open
        if self.extras_open:self.extras.grid(row=4,column=0,columnspan=2,sticky='ew')
        else:self.extras.grid_remove()
        self.extra_button.configure(text=('− Ẩn' if self.extras_open else '+ Thêm')+' dịch vụ / mã giảm giá (tùy chọn)')

    def set_enabled(self,enabled):
        for widget in self.controls:widget.configure(state='normal' if enabled and not self.result else 'disabled')
        self.confirm.configure(state='normal' if enabled and self.loaded and not self.saving and not self.result else 'disabled')
        self.cancel.configure(state='normal' if enabled else 'disabled')
        self.next_button.configure(state='normal' if enabled else 'disabled')
        self.view_room_button.configure(state='normal' if enabled else 'disabled')

    def load(self):
        hid=self.room_id
        def fetch():
            result=self.app.controller.request('HOMESTAY_DETAIL',{'homestayId':hid})
            if not result.get('success'):return result
            promo=self.app.controller.request('UI_OPTIONS',{'targetAction':'BOOKING_CREATE','field':'promoCode','homestayId':hid})
            if not promo.get('success'):return promo
            ranges=self.app.controller.request('HOMESTAY_AVAILABILITY',{'homestayId':hid})
            if not ranges.get('success'):return ranges
            return {'success':True,'data':{'room':result['data'],'promos':promo.get('data',[]),'ranges':ranges.get('data',{}).get('unavailableRanges',[])}}
        self.run(fetch,self.loaded_response)

    def run(self,fn,callback):
        def safe():
            try:return fn()
            except Exception as exc:return {'success':False,'message':str(exc),'_connection_error':True}
        def received(response):
            if not self.winfo_exists():return
            if response.get('code') in ('SESSION_EXPIRED','SESSION_REVOKED'):
                self.destroy();self.app.booking_dialog=None;self.app.receive('BOOKING_CREATE',response);return
            if response.get('_connection_error'):
                self.destroy();self.app.booking_dialog=None;self.app.refresh_connection();self.app.result_status.set(response['message']);return
            callback(response)
        self.app.work(safe,received)

    def loaded_response(self,response):
        if not response.get('success'):
            self.message.set(response.get('message','Không tải được thông tin phòng. Hãy quay lại và chọn phòng khác.'));self.message_label.configure(foreground=C['error']);return
        data=response['data'];room=data['room']
        if str(room.get('id'))!=str(self.room_id) or room.get('status')!='APPROVED' or float(room.get('price_per_night') or 0)<=0:
            self.message.set('Phòng chưa có giá xác nhận hoặc không còn mở đặt. Hãy quay lại chọn phòng khác.');return
        self.room=room;self.promos=data['promos'];self.ranges=data['ranges'];self.loaded=True
        self.room_title.configure(text=room.get('title','Chỗ nghỉ'));self.address.configure(text=room.get('address',''))
        reference=' · Giá tham khảo' if 'Nguồn chính thức:' in str(room.get('description','')) else ''
        self.room_price.configure(text=display('price_per_night',room['price_per_night'])+' / đêm'+reference)
        self.capacity.configure(text=f"Tối đa {room['max_guests']} khách");self.inputs['guestCount'].configure(to=int(room['max_guests']))
        self.services=room.get('services',[])
        if not self.services:ttk.Label(self.service_box,text='Chỗ nghỉ chưa có dịch vụ bổ sung.',style='SurfaceMuted.TLabel').pack(anchor='w')
        for service in self.services:
            value=tk.BooleanVar(value=False);self.service_vars[str(service['id'])]=value
            title=service.get('serviceName') or service.get('service_name','Dịch vụ')
            button=ttk.Checkbutton(self.service_box,text=title+' · '+display('price',service['price'])+' / '+str(service.get('unit') or 'lượt'),variable=value,command=self.update_estimate)
            button.pack(anchor='w',pady=2);self.controls.append(button)
        self.promo.configure(values=['']+[str(p.get('code',p.get('id',''))) for p in self.promos])
        self.message.set('Kiểm tra thông tin rồi xác nhận. Đơn mới cần đặt cọc 30% trước khi Lễ tân duyệt.')
        self.set_enabled(True);self.update_estimate()

    def payload(self):
        data={'homestayId':self.room_id,'checkIn':self.vars['checkIn'].get().strip(),'checkOut':self.vars['checkOut'].get().strip(),
              'guestCount':self.vars['guestCount'].get().strip()}
        if not data['checkIn'] or not data['checkOut'] or not data['guestCount']:raise ValueError('Hãy chọn đủ ngày nhận, ngày trả và số khách.')
        validate_fields(data)
        start=date.fromisoformat(data['checkIn']);end=date.fromisoformat(data['checkOut'])
        if start<date.today():raise ValueError('Ngày nhận phòng không được ở quá khứ.')
        if int(data['guestCount'])>int(self.room.get('max_guests') or 0):raise ValueError(f"Phòng nhận tối đa {self.room['max_guests']} khách.")
        for interval in self.ranges:
            if start<date.fromisoformat(str(interval['end'])[:10]) and end>date.fromisoformat(str(interval['start'])[:10]):
                raise ValueError('Khoảng ngày này đã có khách đặt hoặc tạm ngưng nhận khách. Hãy chọn ngày khác.')
        data['guestCount']=int(data['guestCount'])
        selected=[key for key,value in self.service_vars.items() if value.get()]
        if selected:data['serviceIds']=selected
        code=self.vars['promoCode'].get().strip().upper()
        if code:data['promoCode']=code
        return data

    def update_estimate(self):
        if self.result:return
        try:
            start=date.fromisoformat(self.vars['checkIn'].get());end=date.fromisoformat(self.vars['checkOut'].get());nights=(end-start).days
            if nights<1:raise ValueError()
            room_cost=nights*float(self.room.get('price_per_night') or 0)
            extra=sum(float(s['price']) for s in self.services if self.service_vars[str(s['id'])].get())
            total=room_cost+extra;code=self.vars['promoCode'].get().strip().upper()
            promo=next((p for p in self.promos if str(p.get('code',p.get('id',''))).upper()==code),None) if code else None
            # This is an estimate; the Server validates code limits and commits the final price.
            if promo:total-=min(round(total*float(promo['discount_percent'])/100),float(promo.get('max_discount') or 0))
            self.estimate.set(f'{nights} đêm · Tạm tính '+display('amount',max(0,total)))
            self.deposit.set('Đặt cọc 30%: '+display('amount',round(max(0,total)*.3))+' · Tổng tiền cuối cùng được cập nhật khi tạo đơn.')
        except (ValueError,TypeError):
            self.estimate.set('Chọn ngày nhận và ngày trả hợp lệ');self.deposit.set('Tổng tiền sẽ xuất hiện tại đây trước khi xác nhận.')

    def submit(self):
        if self.app.busy or self.saving or self.result or not self.loaded:return
        try:data=self.payload()
        except ValueError as exc:
            self.message.set(str(exc));self.message_label.configure(foreground=C['error']);return
        self.saving=True;self.message.set('Đang tạo đơn đặt phòng…');self.message_label.configure(foreground=C['muted'])
        self.run(lambda:self.app.controller.request('BOOKING_CREATE',data),self.created)

    def created(self,response):
        self.saving=False
        if not response.get('success'):
            self.message.set(response.get('message','Chưa tạo được đơn.'));self.message_label.configure(foreground=C['error']);self.set_enabled(True);return
        self.result=response['data'];self.set_enabled(True);self.confirm.pack_forget();self.extra_button.configure(state='disabled')
        self.next_button.pack(side='right');self.cancel.configure(text='Xem chuyến đi của tôi',command=self.view_bookings)
        self.view_room_button.pack(side='left',padx=(10,0))
        self.estimate.set('Đã tạo đơn #'+str(self.result['bookingId'])+' · '+display('amount',self.result['totalAmount']))
        self.deposit.set('Cần đặt cọc: '+display('amount',self.result['depositAmount']))
        self.message.set('Đặt phòng thành công. Tiếp tục đặt cọc để gửi đơn cho Lễ tân duyệt.');self.message_label.configure(foreground=C['green'])
        self.app.drafts.pop('BOOKING_CREATE',None)

    def pay_deposit(self):
        if not self.result or self.app.busy:return
        bid=self.result['bookingId'];self.destroy();self.app.booking_dialog=None
        self.app.selected['bookingId']=bid;self.app.navigate('BOOKING_PAY_DEPOSIT')

    def view_bookings(self):
        if self.app.busy:return
        self.destroy();self.app.booking_dialog=None;self.app.navigate('BOOKING_MY_LIST')

    def view_booked_room(self):
        if not self.result or self.app.busy:return
        bid=self.result['bookingId'];self.destroy();self.app.booking_dialog=None
        self.app.open_booked_room(bid)

    def close(self):
        if self.app.busy:return
        self.destroy();self.app.booking_dialog=None
        if self.app.current and self.app.current[1]=='HOMESTAY_SEARCH' and not self.app.gallery_rows and self.app.controller.client:
            self.app.submit_request()
