"""Desktop workflow: browse, select, act. All data still travels over TCP."""
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import math
from client.views.gui_view import ClientView as BaseView
from client.views.presentation import label,display,choices,is_reference,entity_field,option_label,detail_text
from client.controllers.gui_controller import parse_fields


class ClientView(BaseView):
    def __init__(self):
        self.maps={}; self.selected={}; self.history={}; self.drafts={}; self.row_data={}; self.list_action=None; self.ready=False
        super().__init__()
        self.canvas.master.pack_configure(fill='x',expand=False)
        self.title('F5 Stay • Khám phá & lưu trú')
        self.geometry(f'{min(1280,self.winfo_screenwidth()-50)}x{min(820,self.winfo_screenheight()-80)}'); self.minsize(1000,680)
        for frame in self.winfo_children():
            for widget in frame.winfo_children():
                if isinstance(widget,tk.Label) and widget.cget('text')=='CLIENT DESKTOP  /  TCP SOCKET  /  MYSQL':
                    widget.configure(text='Khám phá chỗ nghỉ · Chọn dịch vụ · Quản lý chuyến đi')
        self.tabs.tab(0,text='Danh sách'); self.tabs.tab(1,text='Thông tin chi tiết')
        self.output.configure(font=('Segoe UI',11),padx=18,pady=14,bg='white',relief='flat')
        self.historybar=ttk.Frame(self.tabs.master)
        self.historybar.pack(fill='x',before=self.tabs,pady=5)
        ttk.Label(self.historybar,text='Danh sách đã xem:').pack(side='left')
        self.history_picker=ttk.Combobox(self.historybar,state='readonly',width=45); self.history_picker.pack(side='left',padx=8)
        self.history_picker.bind('<<ComboboxSelected>>',self.restore_history)
        self.reload=ttk.Button(self.historybar,text='Tải lại lựa chọn',command=self.load_choices); self.reload.pack(side='right')
        self.quick=ttk.Frame(self.tabs.master); self.quick.pack(fill='x',before=self.tabs,pady=4)
        self.gallerytab=ttk.Frame(self.tabs); self.tabs.insert(0,self.gallerytab,text='Khám phá Homestay')
        self.gallery=tk.Canvas(self.gallerytab,bg='#edf3ee',highlightthickness=0); self.gallery.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(self.gallerytab,command=self.gallery.yview); scroll.pack(side='right',fill='y'); self.gallery.configure(yscrollcommand=scroll.set)
        self.cards=ttk.Frame(self.gallery); win=self.gallery.create_window((0,0),window=self.cards,anchor='nw')
        self.cards.bind('<Configure>',lambda _:self.gallery.configure(scrollregion=self.gallery.bbox('all')))
        self.gallery.bind('<Configure>',lambda e:self.gallery.itemconfigure(win,width=e.width))
        self.table.bind('<<TreeviewSelect>>',self.pick_row); self.table.bind('<Double-1>',self.open_selected)
        self.table.configure(selectmode='browse'); self.ready=True
        self.photo_label=ttk.Label(self.output.master)
        self.photo_label.pack(side='top',before=self.output)
        self.photo_controls=ttk.Frame(self.output.master)
        self.photo_controls.pack(side='top',before=self.output)
        self.photo_prev=ttk.Button(self.photo_controls,text='‹ Ảnh trước',command=lambda:self.load_photo_page(-1))
        self.photo_prev.pack(side='left')
        self.photo_caption=ttk.Label(self.photo_controls,text='')
        self.photo_caption.pack(side='left',padx=12)
        self.photo_next=ttk.Button(self.photo_controls,text='Ảnh tiếp ›',command=lambda:self.load_photo_page(1))
        self.photo_next.pack(side='left')
        self.detail_photo_id=None; self.detail_photo_index=0; self.detail_photo_count=0
        self.show_photo_page({})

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
        if self.current:
            self.drafts[self.current[1]]={k:v for k,v in self.values().items() if 'password' not in k.lower()}
        self.current=item; self.heading.configure(text=item[0]); self.inputs={}; self.maps={}
        for w in self.form.winfo_children(): w.destroy()
        self.form.columnconfigure(1,weight=1); self.form.columnconfigure(3,weight=0)
        action=item[1]
        compact=action=='HOMESTAY_SEARCH'
        if compact: self.form.columnconfigure(3,weight=1)
        for i,(key,title,kind,optional) in enumerate(item[2]):
            title={'homestayId':'Homestay','bookingId':'Đơn đặt phòng','serviceId':'Dịch vụ',
                   'serviceIds':'Dịch vụ bổ sung (chọn nhiều)','requestId':'Yêu cầu dịch vụ','declarationId':'Hồ sơ lưu trú',
                   'reviewId':'Đánh giá','taskId':'Nhiệm vụ','incidentId':'Sự cố','userId':'Tài khoản'}.get(key,title)
            row,col=(i//2,(i%2)*2) if compact else (i,0)
            ttk.Label(self.form,text=title+('' if optional else ' *'),wraplength=150 if compact else 235).grid(row=row,column=col,sticky='nw',padx=(0,12),pady=5)
            opts=choices(action,key,title)
            if key=='serviceIds': w=tk.Listbox(self.form,height=3,selectmode='multiple',exportselection=False)
            elif opts or is_reference(action,key):
                w=ttk.Combobox(self.form,state='readonly',values=([''] if optional else [])+opts)
                if key in ('homestayId','bookingId'): w.bind('<<ComboboxSelected>>',self.parent_changed)
            elif kind=='guests':
                w=tk.Text(self.form,height=3,font=('Segoe UI',10)); ttk.Label(self.form,text='Mỗi dòng: Họ tên | CCCD').grid(row=i,column=2)
            else: w=ttk.Entry(self.form,show='*' if kind=='password' else '')
            w.grid(row=row,column=col+1,sticky='ew',pady=5,padx=(0,10) if compact else 0); self.inputs[key]=w
            if kind=='photo': ttk.Button(self.form,text='Chọn ảnh…',command=lambda widget=w:self.choose_photo(widget)).grid(row=i,column=2,padx=6)
            value=self.drafts.get(action,{}).get(key,'')
            if value and not is_reference(action,key):
                if isinstance(w,tk.Text): w.insert('1.0',value)
                elif isinstance(w,ttk.Combobox): w.set(value)
                else: w.insert(0,value)
        if not item[2]: ttk.Label(self.form,text='Bấm để tải dữ liệu mới nhất. Danh sách trước vẫn được giữ.').grid(sticky='w')
        self.submit.configure(text=item[0]); self.canvas.configure(height=min(210,max(50,((len(item[2])+1)//2 if compact else len(item[2]))*36))); self.canvas.yview_moveto(0)
        if self.ready and self.controller.client:
            if any(is_reference(action,f[0]) for f in item[2]): self.load_choices()
            elif self.is_landing(action): self.submit_request()

    def is_landing(self,action):
        return action in ('HOMESTAY_SEARCH','HOST_HOMESTAY_LIST','BOOKING_MY_LIST','RECEPTION_PENDING_LIST','MANAGER_LISTING_PENDING','STAFF_TASK_LIST','POLICE_LIST','ADMIN_USER_LIST','HOMESTAY_PROMOTIONS','HOST_REPORT_LIST')

    def navigate(self,action):
        if self.busy: return
        for node,item in self.nodes.items():
            if item[1]==action:
                self.menu.selection_set(node); self.menu.see(node); self.show_form(item); return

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

    def load_choices(self):
        if self.busy or not self.current or not self.controller.client: return
        action=self.current[1]; keys=[f[0] for f in self.current[2] if is_reference(action,f[0])]
        wanted={**self.drafts.get(action,{}),**{k:str(v) for k,v in self.selected.items()},**{k:v for k,v in self.values().items() if v}}
        def fetch():
            result={}
            for key in keys:
                r=self.controller.request('UI_OPTIONS',{'targetAction':action,'field':key,'homestayId':wanted.get('homestayId'),'bookingId':wanted.get('bookingId')})
                if not r.get('success'): raise ValueError(r.get('message','Không tải được lựa chọn'))
                result[key]=r.get('data') or []
            return result
        def loaded(result):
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
        self.work(fetch,loaded)

    def submit_request(self):
        if not self.current or self.busy: return
        _,action,fields=self.current
        try: data=parse_fields(fields,self.values())
        except ValueError as e: messagebox.showerror('Dữ liệu chưa hợp lệ',str(e)); return
        if action in ('BOOKING_CANCEL','RECEPTION_BOOKING_REJECT','RECEPTION_CHECKOUT','ADMIN_USER_LOCK','ADMIN_USER_SET_ROLE','ADMIN_SCOPE_ASSIGN'):
            if not messagebox.askyesno('Xác nhận',self.current[0]+' với mục đã chọn?'): return
        self.work(lambda:self.controller.request(action,data),lambda r:self.receive(action,r))

    def clear_results(self):
        super().clear_results()
        self.maps={}; self.selected={}; self.history={}; self.drafts={}; self.row_data={}; self.list_action=None; self.current=None
        if self.ready:
            self.photo_label.configure(image=''); self.photo_label.image=None
            if hasattr(self,'photo_controls'):
                self.detail_photo_id=None
                self.show_photo_page({})
            self.history_picker.set(''); self.history_picker.configure(values=[])
            for panel in (self.cards,self.quick):
                for w in panel.winfo_children(): w.destroy()

    def receive(self,action,response):
        self.result_status.set(('Thành công: ' if response.get('success') else 'Không thực hiện được: ')+str(response.get('message','')))
        if not response.get('success'): return
        if action in ('AUTH_LOGIN','AUTH_LOGOUT'):
            self.clear_results(); self.build_menu()
            session=self.controller.session
            if session:
                landing={'CUSTOMER':'HOMESTAY_SEARCH','HOST':'HOST_HOMESTAY_LIST','MANAGER':'MANAGER_LISTING_PENDING','RECEPTIONIST':'RECEPTION_PENDING_LIST','STAFF':'STAFF_TASK_LIST','POLICE':'POLICE_LIST','ADMIN':'ADMIN_USER_LIST'}
                self.navigate(landing[session.role])
            return
        data=response.get('data')
        if isinstance(data,list):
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
        for row in rows:
            node=self.table.insert('','end',values=[display(k,row.get(k)) for k in keys]); self.row_data[node]=row
        for w in self.quick.winfo_children(): w.destroy()
        ttk.Label(self.quick,text=f'{len(rows)} kết quả · Bấm dòng để chọn').pack(side='left',padx=(0,10))
        field=entity_field(action)
        actions={'homestayId':[('Chi tiết','HOMESTAY_DETAIL'),('Đặt phòng','BOOKING_CREATE'),('Sửa','HOST_HOMESTAY_UPDATE'),('Duyệt','MANAGER_LISTING_APPROVE')],
         'bookingId':[('Chi tiết','BOOKING_DETAIL'),('Cọc','BOOKING_PAY_DEPOSIT'),('Duyệt','RECEPTION_BOOKING_APPROVE'),('Check-in','RECEPTION_CHECKIN'),('Thu tiền','RECEPTION_COLLECT_REMAINING'),('Check-out','RECEPTION_CHECKOUT')],
         'requestId':[('Cập nhật','SERVICE_REQUEST_UPDATE')],'declarationId':[('Chi tiết','POLICE_DETAIL')],
         'serviceId':[('Chỉnh sửa','HOST_SERVICE_UPDATE')],'taskId':[('Tiến độ','STAFF_TASK_UPDATE')]}.get(field,[])
        available={i[1] for i in self.nodes.values()}
        for text,target in actions:
            if target in available: ttk.Button(self.quick,text=text,command=lambda a=target:self.navigate(a)).pack(side='left',padx=2)
        if field=='homestayId': self.render_cards(rows); self.tabs.select(0)
        else: self.tabs.select(1)
        for title,a in getattr(self,'history_actions',{}).items():
            if a==action: self.history_picker.set(title)
        if not rows: self.result_status.set('Không có kết quả trong phạm vi hoặc bộ lọc hiện tại.')

    def render_cards(self,rows):
        for w in self.cards.winfo_children(): w.destroy()
        for i,row in enumerate(rows):
            card=tk.Frame(self.cards,bg='white',padx=16,pady=14,highlightbackground='#dce5df',highlightthickness=1)
            card.grid(row=i//2,column=i%2,sticky='nsew',padx=7,pady=7); self.cards.columnconfigure(i%2,weight=1)
            art=tk.Canvas(card,height=72,bg=['#dcece1','#e5e9f3','#f3eadb'][i%3],highlightthickness=0); art.pack(fill='x')
            art.create_polygon(22,42,55,14,88,42,fill='#587e6b',outline=''); art.create_rectangle(31,41,79,69,fill='#faf6eb',outline=''); art.create_rectangle(50,49,62,69,fill='#bba57c',outline='')
            art.create_text(110,36,anchor='w',text='CHƯA CÓ ẢNH · MINH HỌA',fill='#416252',font=('Segoe UI',10,'bold'))
            if row.get('_photo'):
                try:
                    img=self.cover_image(row['_photo'],340,170); art.configure(height=170)
                    art.delete('all'); art.create_image(0,0,image=img,anchor='nw'); art.image=img
                except tk.TclError: pass
            tk.Label(card,text=row.get('title','Homestay'),bg='white',fg='#173e35',font=('Segoe UI',13,'bold'),wraplength=340,anchor='w').pack(fill='x',pady=(10,4))
            tk.Label(card,text=str(row.get('district',''))+' · '+str(row.get('address','')),bg='white',fg='#62756b',wraplength=340,justify='left',anchor='w').pack(fill='x')
            price_text=display('price_per_night',row.get('price_per_night'))
            if float(row.get('price_per_night') or 0)>0 and 'Nguồn chính thức:' in str(row.get('description','')):
                price_text='Tham khảo: '+price_text
            tk.Label(card,text=price_text+(' / đêm' if float(row.get('price_per_night') or 0)>0 else ''),bg='white',fg='#166b58',font=('Segoe UI',14,'bold'),anchor='w').pack(fill='x',pady=6)
            if 'Nguồn chính thức:' in str(row.get('description','')):
                tk.Label(card,text='Thông tin tham khảo · Chưa đồng bộ tồn phòng',bg='white',fg='#62756b',font=('Segoe UI',9),anchor='w').pack(fill='x')
            tk.Label(card,text=f"Tối đa {row.get('max_guests','—')} khách · {display('status',row.get('status'))}",bg='white',anchor='w').pack(fill='x')
            buttons=ttk.Frame(card); buttons.pack(fill='x',pady=(10,0))
            ttk.Button(buttons,text='Xem chi tiết',command=lambda r=row:self.card_detail(r)).pack(side='left')
            if self.controller.session and self.controller.session.role=='CUSTOMER':
                priced=float(row.get('price_per_night') or 0)>0
                ttk.Button(buttons,text='Đặt phòng' if priced else 'Xem liên hệ',command=(lambda r=row:self.card_book(r)) if priced else (lambda r=row:self.card_detail(r))).pack(side='right')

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

    def card_book(self,row):
        if self.busy: return
        self.selected['homestayId']=row['id']; self.navigate('BOOKING_CREATE')

    def render_detail(self,data,focus=True):
        if hasattr(self,'photo_label'):
            self.photo_label.configure(image=''); self.photo_label.image=None
            if isinstance(data,dict) and data.get('_photo'):
                try:
                    img=self.cover_image(data['_photo'],500,190); self.photo_label.configure(image=img); self.photo_label.image=img
                except tk.TclError: pass
            if hasattr(self,'photo_controls'):
                self.detail_photo_id=data.get('id') if isinstance(data,dict) and data.get('_photo') else None
                self.detail_photo_index=0
                self.detail_photo_count=data.get('_photo_count',1) if self.detail_photo_id else 0
                self.show_photo_page({'photoCount':self.detail_photo_count,'photoIndex':0})
        self.output.configure(state='normal'); self.output.delete('1.0','end')
        self.output.insert('1.0','\n'.join(detail_text(data)) if data is not None else 'Không có dữ liệu bổ sung.'); self.output.configure(state='disabled')
        if focus: self.tabs.select(2)

    def show_photo_page(self,payload):
        encoded=payload.get('imageBase64')
        if encoded:
            try:
                img=self.cover_image(encoded,680,300)
                self.photo_label.configure(image=img); self.photo_label.image=img
            except tk.TclError: pass
        self.detail_photo_index=payload.get('photoIndex',0)
        self.detail_photo_count=payload.get('photoCount',0)
        self.photo_caption.configure(text=f'Ảnh {self.detail_photo_index+1}/{self.detail_photo_count}' if self.detail_photo_count else '')
        self.photo_prev.configure(state='normal' if self.detail_photo_index>0 else 'disabled')
        self.photo_next.configure(state='normal' if self.detail_photo_index+1<self.detail_photo_count else 'disabled')

    def load_photo_page(self,step):
        if self.busy or not self.detail_photo_id: return
        index=self.detail_photo_index+step
        if not 0<=index<self.detail_photo_count: return
        def receive(response):
            if response.get('success'): self.show_photo_page(response['data'])
            else: messagebox.showerror('Ảnh phòng',response.get('message','Không tải được ảnh'))
        self.work(lambda:self.controller.request('HOMESTAY_PHOTO',{'homestayId':self.detail_photo_id,'photoIndex':index}),receive)

    def cover_image(self,encoded,width,height):
        img=tk.PhotoImage(data=encoded)
        factor=max(1,math.ceil(img.width()/width),math.ceil(img.height()/height))
        return img.subsample(factor,factor)

    def choose_photo(self,widget):
        filename=filedialog.askopenfilename(title='Ảnh bìa Homestay',filetypes=[('Ảnh PNG','*.png')])
        if filename:
            widget.delete(0,'end'); widget.insert(0,filename)
