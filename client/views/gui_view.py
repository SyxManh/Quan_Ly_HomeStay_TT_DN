"""Native desktop shell; request handling remains in GuiController."""
import os
import json
import queue
import threading
import unicodedata
import tkinter as tk
from tkinter import ttk, messagebox
from client.controllers.app_controller import MENUS, PUBLIC_MENU, ROLE_NAMES, F, P
from client.controllers.gui_controller import GuiController, parse_fields
from common.ui_theme import COLORS as C, apply_theme, initials, ScenicHeader


class ClientView(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('F5 Stay • Khám phá & lưu trú')
        self.geometry(f'{min(1440,self.winfo_screenwidth()-50)}x{min(900,self.winfo_screenheight()-80)}')
        self.minsize(1024,700)
        self.configure(bg=C['bg'])
        self.controller=GuiController(); self.events=queue.Queue(); self.busy=False
        self.current=None; self.inputs={}; self.nodes={}; self.nav_layout=[]
        self.protocol('WM_DELETE_WINDOW',self.close_app)
        apply_theme(self)
        f=self.ui_font
        self.sidebar=tk.Frame(self,bg=C['nav'],width=224)
        self.sidebar.pack(side='left',fill='y'); self.sidebar.pack_propagate(False)
        brand=tk.Frame(self.sidebar,bg=C['nav'],padx=18,pady=16); brand.pack(fill='x')
        tk.Label(brand,text='F5',font=(f,23,'bold'),fg='#e1efb6',bg=C['nav']).pack(side='left')
        names=tk.Frame(brand,bg=C['nav']); names.pack(side='left',padx=10)
        tk.Label(names,text='STAY',font=(f,16,'bold'),fg='white',bg=C['nav']).pack(anchor='w')
        tk.Label(names,text='ĐÀ NẴNG',font=(f,8),fg='#aac4ad',bg=C['nav']).pack(anchor='w')
        tk.Frame(self.sidebar,bg='#315345',height=1).pack(fill='x',padx=22)
        self.role_caption=tk.Label(self.sidebar,text='KHÔNG GIAN KHÁCH',font=(f,8,'bold'),fg='#9ebca8',bg=C['nav'],anchor='w')
        self.role_caption.pack(fill='x',padx=22,pady=(20,9))
        navsearch=tk.Frame(self.sidebar,bg=C['nav_hover'],padx=10,pady=8); navsearch.pack(fill='x',padx=16,pady=(0,10))
        tk.Label(navsearch,text='⌕',fg='#a8c6af',bg=C['nav_hover'],font=(f,13)).pack(side='left',padx=(0,6))
        self.nav_query=tk.StringVar()
        self.nav_input=tk.Entry(navsearch,textvariable=self.nav_query,bg=C['nav_hover'],fg='white',
                                insertbackground='white',relief='flat',borderwidth=0,font=(f,10))
        self.nav_input.pack(side='left',fill='x',expand=True)
        tk.Label(self.sidebar,text='Tìm chức năng · Ctrl+F',bg=C['nav'],fg='#a8c6af',font=(f,8),anchor='w').pack(fill='x',padx=24,pady=(0,7))
        self.nav_query.trace_add('write',lambda *_:self.filter_navigation())
        self.nav_input.bind('<Escape>',lambda _:self.nav_query.set(''))
        navwrap=tk.Frame(self.sidebar,bg=C['nav']); navwrap.pack(fill='both',expand=True,padx=(12,5))
        self.menu=ttk.Treeview(navwrap,show='tree',selectmode='browse',style='Navigation.Treeview')
        self.menu.column('#0',width=208,minwidth=100,stretch=True)
        self.menu.pack(side='left',fill='both',expand=True)
        navscroll=ttk.Scrollbar(navwrap,command=self.menu.yview); navscroll.pack(side='right',fill='y')
        self.menu.configure(yscrollcommand=navscroll.set); self.menu.bind('<<TreeviewSelect>>',self.select)
        self.menu.tag_configure('group',foreground='#a9c3af',font=(f,8,'bold'))
        tk.Frame(self.sidebar,bg='#315345',height=1).pack(fill='x',padx=22,pady=(10,0))
        tk.Label(self.sidebar,text='Chọn chỗ nghỉ. Trọn trải nghiệm.',fg='#b4cabb',bg=C['nav'],font=(f,9),
                 anchor='w',wraplength=200).pack(fill='x',padx=22,pady=18)
        main=tk.Frame(self,bg=C['bg']); main.pack(side='left',fill='both',expand=True)
        self.topbar=tk.Frame(main,bg='white',height=58,padx=26)
        self.topbar.pack(fill='x'); self.topbar.pack_propagate(False)
        tk.Label(self.topbar,text='Đà Nẵng  /  Trung tâm thành phố',fg=C['muted'],bg='white',font=(f,10)).pack(side='left')
        self.account_button=ttk.Button(self.topbar,text='Đăng nhập',command=self.account_action,style='Quiet.TButton')
        self.account_button.pack(side='right',padx=(10,0))
        self.avatar=tk.Label(self.topbar,text='KH',bg=C['soft'],fg=C['green'],font=(f,10,'bold'),padx=9,pady=7)
        self.avatar.pack(side='right',padx=10)
        self.identity=tk.StringVar(value='Khách ghé thăm')
        ttk.Label(self.topbar,textvariable=self.identity,style='SurfaceMuted.TLabel').pack(side='right')
        self.connection_toggle=ttk.Button(self.topbar,text='Kết nối',command=self.toggle_connection,style='Quiet.TButton')
        self.connection_toggle.pack(side='right',padx=(5,18))
        self.connection_panel=ttk.Frame(main,style='Surface.TFrame',padding=(26,10))
        self.connection_panel.pack(fill='x')
        ttk.Label(self.connection_panel,text='Máy chủ',style='SurfaceMuted.TLabel').pack(side='left')
        self.host=ttk.Entry(self.connection_panel,width=16); self.host.insert(0,os.getenv('SERVER_HOST','127.0.0.1')); self.host.pack(side='left',padx=(8,16))
        ttk.Label(self.connection_panel,text='Cổng',style='SurfaceMuted.TLabel').pack(side='left')
        self.port=ttk.Entry(self.connection_panel,width=7); self.port.insert(0,os.getenv('SERVER_PORT','6000')); self.port.pack(side='left',padx=8)
        self.connect_button=ttk.Button(self.connection_panel,text='Kết nối máy chủ',command=self.connect,style='Primary.TButton'); self.connect_button.pack(side='left',padx=6)
        self.disconnect_button=ttk.Button(self.connection_panel,text='Ngắt kết nối',command=self.disconnect); self.disconnect_button.pack(side='left')
        self.workspace=ttk.Frame(main,padding=(18,10,18,0)); self.workspace.pack(fill='both',expand=True)
        self.hero=ScenicHeader(self.workspace,eyebrow='CHÀO MỪNG ĐẾN F5 STAY',title='Đăng nhập',subtitle='Một không gian cho mọi chuyến đi.')
        self.hero.pack(fill='x',pady=(0,12))
        self.eyebrow=self.hero.eyebrow;self.heading=self.hero.heading;self.subtitle=self.hero.subtitle
        self.form_shell=tk.Frame(self.workspace,bg='white',highlightthickness=1,highlightbackground=C['line'])
        self.form_shell.pack(fill='x',pady=(0,8))
        self.form_wrap=ttk.Frame(self.form_shell,style='Surface.TFrame',padding=(16,9,10,0)); self.form_wrap.pack(fill='x')
        self.canvas=tk.Canvas(self.form_wrap,height=140,bg='white',highlightthickness=0)
        self.canvas.pack(side='left',fill='x',expand=True)
        formscroll=ttk.Scrollbar(self.form_wrap,command=self.canvas.yview); formscroll.pack(side='right',fill='y')
        self.canvas.configure(yscrollcommand=formscroll.set)
        self.form=ttk.Frame(self.canvas,style='Surface.TFrame')
        self.form_window=self.canvas.create_window((0,0),window=self.form,anchor='nw')
        self.form.bind('<Configure>',lambda _:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',self.form_width_changed)
        actions=ttk.Frame(self.form_shell,style='Surface.TFrame',padding=(16,5,16,12)); actions.pack(fill='x')
        self.submit=ttk.Button(actions,text='Thực hiện',command=self.submit_request,style='Primary.TButton'); self.submit.pack(side='left')
        self.form_hint=ttk.Label(actions,text='Các trường có dấu * là bắt buộc.',style='SurfaceMuted.TLabel',font=(f,9),wraplength=300); self.form_hint.pack(side='left',padx=14)
        self.result_status=tk.StringVar(value='Kết nối máy chủ để khám phá chỗ nghỉ và sử dụng dịch vụ.')
        self.result_label=ttk.Label(self.workspace,textvariable=self.result_status,style='Muted.TLabel',wraplength=950)
        self.result_label.pack(anchor='w',pady=(2,9))
        self.results=ttk.Frame(self.workspace); self.results.pack(fill='both',expand=True)
        self.tabs=ttk.Notebook(self.results); self.tabs.pack(fill='both',expand=True)
        tab=ttk.Frame(self.tabs,style='Surface.TFrame'); self.tabs.add(tab,text='Danh sách')
        self.table=ttk.Treeview(tab,show='headings',height=8); self.table.grid(row=0,column=0,sticky='nsew')
        sy=ttk.Scrollbar(tab,command=self.table.yview); sy.grid(row=0,column=1,sticky='ns')
        sx=ttk.Scrollbar(tab,orient='horizontal',command=self.table.xview); sx.grid(row=1,column=0,sticky='ew')
        self.table.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
        tab.rowconfigure(0,weight=1); tab.columnconfigure(0,weight=1)
        self.table.tag_configure('even',background='#f8faf6')
        raw=ttk.Frame(self.tabs,style='Surface.TFrame'); self.tabs.add(raw,text='Thông tin chi tiết');self.detail_tab=raw
        self.detail_split=ttk.Frame(raw,style='Surface.TFrame'); self.detail_split.pack(fill='both',expand=True)
        self.detail_media=ttk.Frame(self.detail_split,style='Surface.TFrame',width=400,height=280)
        self.detail_media.pack_propagate(False)
        self.detail_text=ttk.Frame(self.detail_split,style='Surface.TFrame')
        self.detail_media.grid(row=0,column=0,sticky='nsew');self.detail_text.grid(row=0,column=1,sticky='nsew')
        self.detail_split.columnconfigure(0,weight=2,uniform='detail');self.detail_split.columnconfigure(1,weight=3,uniform='detail')
        self.detail_split.rowconfigure(0,weight=1)
        self.output=tk.Text(self.detail_text,height=10,wrap='word',font=(f,11),state='disabled',bg='white',fg=C['text'],
                            relief='flat',padx=24,pady=20,spacing1=3,spacing3=6,highlightthickness=0)
        self.output.pack(side='left',fill='both',expand=True)
        rs=ttk.Scrollbar(self.detail_text,command=self.output.yview); rs.pack(side='right',fill='y'); self.output.configure(yscrollcommand=rs.set)
        self.output.tag_configure('section',foreground=C['green'],font=(f,10,'bold'),spacing1=12,spacing3=6)
        footer=ttk.Frame(main,padding=(26,8)); footer.pack(fill='x')
        self.status=tk.StringVar(value='● Chưa kết nối')
        self.status_label=ttk.Label(footer,textvariable=self.status,style='Status.TLabel'); self.status_label.pack(side='left')
        ttk.Label(footer,text='F5 Stay  ·  Chăm chút từng trải nghiệm',style='Muted.TLabel',font=(f,9)).pack(side='right')
        self.bind('<Control-f>',lambda _:self.nav_input.focus_set())
        self.build_menu(); self.after(80,self.poll)

    def account_action(self):
        if not self.controller.session and hasattr(self,'go_to_login'):
            self.go_to_login();return
        action='AUTH_LOGOUT' if self.controller.session else 'AUTH_LOGIN'
        if hasattr(self,'navigate'): self.navigate(action)

    def toggle_connection(self):
        if self.connection_panel.winfo_manager(): self.connection_panel.pack_forget()
        else: self.connection_panel.pack(fill='x',before=self.workspace)

    def form_width_changed(self,event):
        self.canvas.itemconfigure(self.form_window,width=event.width)
        if hasattr(self,'reflow_form'): self.reflow_form(event.width)

    @staticmethod
    def normalized(text):
        return ''.join(c for c in unicodedata.normalize('NFD',str(text).lower().replace('đ','d')) if unicodedata.category(c)!='Mn')

    def build_menu(self):
        # Filtering detaches nodes: delete these too when changing accounts.
        for node in self.nodes:
            if self.menu.exists(node): self.menu.delete(node)
        for parent,children in self.nav_layout:
            if self.menu.exists(parent): self.menu.delete(parent)
        self.nav_layout=[]; self.nodes={}
        session=self.controller.session
        groups=MENUS.get(session.role,[]) if session else [('Bắt đầu', [('Đăng nhập','AUTH_LOGIN',[F('account','Email hoặc số điện thoại'),P('password','Mật khẩu')])]+PUBLIC_MENU)]
        if session and session.role=='CUSTOMER':
            groups=sorted(groups,key=lambda g:0 if any(i[1]=='HOMESTAY_SEARCH' for i in g[1]) else 2 if any(i[1]=='AUTH_UPDATE_PROFILE' for i in g[1]) else 1)
        if session: groups=groups+[('Tài khoản',[('Đăng xuất','AUTH_LOGOUT',[])])]
        from client.views.presentation import nav_title
        for group,items in groups:
            parent=self.menu.insert('','end',text=group.upper(),open=True,tags=('group',))
            children=[]
            for item in items:
                node=self.menu.insert(parent,'end',text=nav_title(item[1],item[0])); self.nodes[node]=item; children.append(node)
            self.nav_layout.append((parent,children))
        name=session.user.get('fullName','Thành viên') if session else 'Khách ghé thăm'
        self.identity.set(name)
        self.avatar.configure(text=initials(name))
        self.role_caption.configure(text=ROLE_NAMES.get(session.role,'Không gian khách').upper() if session else 'KHÔNG GIAN KHÁCH')
        self.account_button.configure(text='Tài khoản' if session else 'Đăng nhập')
        self.nav_query.set('')
        if self.nodes:
            node=next(iter(self.nodes)); self.menu.selection_set(node)
            self.menu_rebuilding=True
            try:self.show_form(self.nodes[node])
            finally:self.menu_rebuilding=False

    def filter_navigation(self):
        if not hasattr(self,'menu'): return
        query=self.normalized(self.nav_query.get().strip())
        for group_index,(parent,children) in enumerate(self.nav_layout):
            found=False
            for index,node in enumerate(children):
                item=self.nodes[node]
                if not query or query in self.normalized(item[0]+' '+self.menu.item(node,'text')):
                    self.menu.move(node,parent,index); found=True
                else: self.menu.detach(node)
            if found: self.menu.move(parent,'',group_index)
            else: self.menu.detach(parent)

    def select(self,event=None):
        selected=self.menu.selection()
        if selected and selected[0] in self.nodes and not self.busy: self.show_form(self.nodes[selected[0]])

    def show_form(self,item):
        self.current=item; self.heading.configure(text=item[0]); self.inputs={}
        for w in self.form.winfo_children(): w.destroy()
        for i,(key,title,kind,optional) in enumerate(item[2]):
            ttk.Label(self.form,text=title,style='Surface.TLabel').grid(row=i,column=0,sticky='w')
            widget=tk.Text(self.form,height=3) if kind=='guests' else ttk.Entry(self.form,show='*' if kind=='password' else '')
            widget.grid(row=i,column=1,sticky='ew'); self.inputs[key]=widget
        self.form.columnconfigure(1,weight=1)

    def work(self,fn,callback):
        if self.busy: return
        self.busy=True; self.toggle(); self.result_status.set('Đang xử lý…')
        def worker():
            try: self.events.put((callback,fn(),None))
            except Exception as e: self.events.put((callback,None,str(e)))
        threading.Thread(target=worker,daemon=True).start()

    def toggle(self):
        for w in (self.submit,self.connect_button,self.disconnect_button): w.configure(state='disabled' if self.busy else 'normal')
        for w in self.inputs.values():
            if isinstance(w,ttk.Combobox):w.configure(state='disabled' if self.busy else 'readonly')
            else:w.configure(state='disabled' if self.busy else 'normal')

    def poll(self):
        try:
            while True:
                callback,result,error=self.events.get_nowait(); self.busy=False; self.toggle()
                if error:
                    self.result_status.set(error); self.refresh_connection(); messagebox.showerror('Không thành công',error)
                else: callback(result)
        except queue.Empty: pass
        self.after(80,self.poll)

    def refresh_connection(self):
        self.status.set('● Đã kết nối máy chủ' if self.controller.client else '● Chưa kết nối máy chủ')
        self.status_label.configure(style='Connected.Status.TLabel' if self.controller.client else 'Status.TLabel')
        self.connection_toggle.configure(text='● Đã kết nối' if self.controller.client else 'Thiết lập kết nối')
        if self.controller.client:
            self.connection_panel.pack_forget()
        elif not self.connection_panel.winfo_manager():
            self.connection_panel.pack(fill='x',before=self.workspace)
        if not self.controller.client: self.clear_results(); self.build_menu()

    def connect(self):
        try:
            host=self.host.get().strip(); port=int(self.port.get()); assert host and 1<=port<=65535
        except (ValueError,AssertionError): messagebox.showerror('Thông tin kết nối','IP/host và cổng 1–65535 phải hợp lệ.'); return
        self.work(lambda:self.controller.connect(host,port),lambda _:self.connected())

    def connected(self):
        self.clear_results(); self.build_menu(); self.refresh_connection(); self.result_status.set('Kết nối thành công. Hãy đăng nhập hoặc tìm kiếm.')

    def disconnect(self):
        self.work(self.controller.disconnect,lambda _:self.disconnected())

    def disconnected(self):
        self.refresh_connection(); self.result_status.set('Đã ngắt kết nối.')

    def submit_request(self):
        if not self.current: return
        _,action,fields=self.current
        try:
            values={k:(w.get('1.0','end') if isinstance(w,tk.Text) else w.get()) for k,w in self.inputs.items()}
            data=parse_fields(fields,values)
        except ValueError as e: messagebox.showerror('Dữ liệu chưa hợp lệ',str(e)); return
        self.work(lambda:self.controller.request(action,data),lambda response:self.receive(action,response))

    def clear_results(self):
        self.table.delete(*self.table.get_children()); self.table['columns']=(); self.output.configure(state='normal'); self.output.delete('1.0','end'); self.output.configure(state='disabled')

    def receive(self,action,response):
        self.clear_results(); self.result_status.set(('Thành công: ' if response.get('success') else 'Thất bại: ')+str(response.get('message','')))
        data=response.get('data')
        if action in ('AUTH_LOGIN','AUTH_LOGOUT') and response.get('success'):
            self.build_menu(); return
        self.output.configure(state='normal'); self.output.insert('1.0',json.dumps(data,ensure_ascii=False,indent=2,default=str)); self.output.configure(state='disabled')
        rows=data if isinstance(data,list) else next((v for v in data.values() if isinstance(v,list) and v and isinstance(v[0],dict)),[data]) if isinstance(data,dict) else []
        rows=[r for r in rows if isinstance(r,dict)]
        if rows:
            keys=list(dict.fromkeys(k for r in rows for k in r)); columns=[f'c{i}' for i in range(len(keys))]; self.table['columns']=columns
            for col,key in zip(columns,keys): self.table.heading(col,text=key); self.table.column(col,width=150,minwidth=90,stretch=False)
            for r in rows: self.table.insert('','end',values=[str(r.get(k,'')) for k in keys])
            self.tabs.select(0)
        else: self.tabs.select(1)

    def close_app(self):
        if self.busy: messagebox.showinfo('Đang xử lý','Hãy chờ thao tác hiện tại hoàn tất.'); return
        self.controller.disconnect(); self.destroy()
