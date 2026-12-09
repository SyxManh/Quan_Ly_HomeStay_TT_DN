import os
import json
import queue
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from client.controllers.app_controller import MENUS, PUBLIC_MENU, ROLE_NAMES, F, P
from client.controllers.gui_controller import GuiController, parse_fields

class ClientView(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('F5 Homestay • Client')
        self.geometry('1180x780'); self.minsize(850,600)
        self.configure(bg='#f3f6f9')
        self.controller = GuiController(); self.events = queue.Queue(); self.busy = False
        self.current = None; self.inputs = {}; self.nodes = {}
        self.protocol('WM_DELETE_WINDOW', self.close_app)
        style = ttk.Style(self); style.theme_use('clam')
        style.configure('TFrame', background='#f3f6f9')
        style.configure('TLabel', background='#f3f6f9', foreground='#243746', font=('Segoe UI',10))
        style.configure('TButton', padding=(11,7), font=('Segoe UI',10))
        style.configure('Primary.TButton', background='#176b5b', foreground='white', padding=(13,8), font=('Segoe UI',10,'bold'))
        style.map('Primary.TButton', background=[('active','#125747'),('disabled','#aebdb9')], foreground=[('disabled','#eef3f2')])
        style.configure('TEntry', padding=6)
        style.configure('Treeview', rowheight=31, font=('Segoe UI',10), background='white', fieldbackground='white', foreground='#243746')
        style.configure('Treeview.Heading', background='#e5edf2', foreground='#29465a', font=('Segoe UI',9,'bold'), padding=7)
        style.map('Treeview', background=[('selected','#d6ebe4')], foreground=[('selected','#12304b')])
        style.configure('TNotebook', background='#f3f6f9', borderwidth=0)
        style.configure('TNotebook.Tab', padding=(13,8), font=('Segoe UI',10))
        style.map('TNotebook.Tab', background=[('selected','white'),('!selected','#e5edf2')], foreground=[('selected','#176b5b')])
        style.configure('Status.TLabel', background='#e5edf2', foreground='#52697a', font=('Segoe UI',9,'bold'))
        style.configure('Connected.Status.TLabel', background='#e3f2ec', foreground='#176b5b', font=('Segoe UI',9,'bold'))
        head = tk.Frame(self,bg='#12304b',height=82); head.pack(fill='x'); head.pack_propagate(False)
        tk.Label(head,text='F5  |  HOMESTAY ĐÀ NẴNG',font=('Segoe UI',22,'bold'),bg='#12304b',fg='white').pack(anchor='w',padx=24,pady=(12,0))
        tk.Label(head,text='CLIENT DESKTOP  /  TCP SOCKET  /  MYSQL',bg='#12304b',fg='#b5d8ed',font=('Segoe UI',10)).pack(anchor='w',padx=26)
        bar=ttk.Frame(self,padding=10); bar.pack(fill='x')
        ttk.Label(bar,text='IP Server').pack(side='left'); self.host=ttk.Entry(bar,width=19); self.host.insert(0,os.getenv('SERVER_HOST','127.0.0.1')); self.host.pack(side='left',padx=6)
        ttk.Label(bar,text='Port').pack(side='left'); self.port=ttk.Entry(bar,width=7); self.port.insert(0,os.getenv('SERVER_PORT','6000')); self.port.pack(side='left',padx=6)
        self.connect_button=ttk.Button(bar,text='Kết nối',command=self.connect,style='Primary.TButton'); self.connect_button.pack(side='left',padx=5)
        self.disconnect_button=ttk.Button(bar,text='Ngắt kết nối',command=self.disconnect); self.disconnect_button.pack(side='left')
        self.identity=tk.StringVar(value='Chưa đăng nhập'); ttk.Label(bar,textvariable=self.identity).pack(side='right',padx=8)
        body=ttk.Panedwindow(self,orient='horizontal'); body.pack(fill='both',expand=True,padx=12,pady=(0,10))
        left=ttk.Frame(body,padding=8); body.add(left,weight=1)
        ttk.Label(left,text='CHỨC NĂNG',font=('Segoe UI',12,'bold')).pack(anchor='w',pady=(0,8))
        self.menu=ttk.Treeview(left,show='tree',selectmode='browse'); self.menu.pack(side='left',fill='both',expand=True)
        sb=ttk.Scrollbar(left,command=self.menu.yview); sb.pack(side='right',fill='y'); self.menu.configure(yscrollcommand=sb.set); self.menu.bind('<<TreeviewSelect>>',self.select)
        right=ttk.Frame(body,padding=12); body.add(right,weight=3)
        self.heading=ttk.Label(right,text='Đăng nhập',font=('Segoe UI',18,'bold')); self.heading.pack(anchor='w',pady=(0,8))
        formwrap=ttk.Frame(right); formwrap.pack(fill='both',expand=True)
        self.canvas=tk.Canvas(formwrap,height=235,highlightthickness=0,bg='#eef3f8'); self.canvas.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(formwrap,command=self.canvas.yview); scroll.pack(side='right',fill='y'); self.canvas.configure(yscrollcommand=scroll.set)
        self.form=ttk.Frame(self.canvas,padding=8); window=self.canvas.create_window((0,0),window=self.form,anchor='nw'); self.form.bind('<Configure>',lambda e:self.canvas.configure(scrollregion=self.canvas.bbox('all'))); self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(window,width=e.width))
        self.submit=ttk.Button(right,text='Thực hiện',command=self.submit_request,style='Primary.TButton'); self.submit.pack(anchor='w',pady=8)
        self.result_status=tk.StringVar(value='Kết nối Server để bắt đầu.'); ttk.Label(right,textvariable=self.result_status,wraplength=650).pack(anchor='w',pady=4)
        self.tabs=ttk.Notebook(right); self.tabs.pack(fill='both',expand=True)
        tab=ttk.Frame(self.tabs); self.tabs.add(tab,text='Bảng dữ liệu'); self.table=ttk.Treeview(tab,show='headings',height=8); self.table.grid(row=0,column=0,sticky='nsew'); sy=ttk.Scrollbar(tab,command=self.table.yview); sy.grid(row=0,column=1,sticky='ns'); sx=ttk.Scrollbar(tab,orient='horizontal',command=self.table.xview); sx.grid(row=1,column=0,sticky='ew'); self.table.configure(yscrollcommand=sy.set,xscrollcommand=sx.set); tab.rowconfigure(0,weight=1); tab.columnconfigure(0,weight=1)
        raw=ttk.Frame(self.tabs); self.tabs.add(raw,text='Chi tiết kết quả'); self.output=tk.Text(raw,height=10,wrap='word',font=('Consolas',10),state='disabled'); self.output.pack(side='left',fill='both',expand=True); rs=ttk.Scrollbar(raw,command=self.output.yview); rs.pack(side='right',fill='y'); self.output.configure(yscrollcommand=rs.set)
        self.status=tk.StringVar(value='● Chưa kết nối')
        self.status_label=ttk.Label(self,textvariable=self.status,padding=(14,9),style='Status.TLabel'); self.status_label.pack(fill='x')
        self.build_menu(); self.after(80,self.poll)

    def build_menu(self):
        self.menu.delete(*self.menu.get_children()); self.nodes={}
        session=self.controller.session
        groups=MENUS.get(session.role,[]) if session else [('Truy cập', [('Đăng nhập','AUTH_LOGIN',[F('account','Email hoặc số điện thoại'),P('password','Mật khẩu')])]+PUBLIC_MENU)]
        if session: groups=groups+[('Phiên làm việc',[('Đăng xuất','AUTH_LOGOUT',[])])]
        for label,items in groups:
            parent=self.menu.insert('','end',text=label,open=True)
            for item in items:
                node=self.menu.insert(parent,'end',text=item[0]); self.nodes[node]=item
        self.identity.set(f"{session.user.get('fullName','')} • {ROLE_NAMES.get(session.role,session.role)}" if session else 'Chưa đăng nhập')
        if self.nodes:
            node=next(iter(self.nodes)); self.menu.selection_set(node); self.show_form(self.nodes[node])

    def select(self,event=None):
        selected=self.menu.selection()
        if selected and selected[0] in self.nodes and not self.busy: self.show_form(self.nodes[selected[0]])

    def show_form(self,item):
        self.current=item; self.heading.configure(text=item[0]); self.inputs={}
        for w in self.form.winfo_children(): w.destroy()
        self.form.columnconfigure(1,weight=1)
        for i,(key,label,kind,optional) in enumerate(item[2]):
            ttk.Label(self.form,text=label+(' (tùy chọn)' if optional else ' *'),wraplength=230).grid(row=i,column=0,sticky='w',padx=(0,12),pady=5)
            if kind=='guests':
                w=tk.Text(self.form,height=4,wrap='word'); ttk.Label(self.form,text='Mỗi dòng: Họ tên | CCCD',foreground='#49677c').grid(row=i,column=2,sticky='w')
            else: w=ttk.Entry(self.form,show='*' if kind=='password' else '')
            w.grid(row=i,column=1,sticky='ew',pady=5); self.inputs[key]=w
        if not item[2]: ttk.Label(self.form,text='Chức năng này không cần nhập thêm dữ liệu.').grid(row=0,column=0,sticky='w')
        self.canvas.yview_moveto(0)

    def work(self,fn,callback):
        if self.busy: return
        self.busy=True; self.toggle(); self.result_status.set('Đang xử lý…')
        def worker():
            try: self.events.put((callback,fn(),None))
            except Exception as e: self.events.put((callback,None,str(e)))
        threading.Thread(target=worker,daemon=True).start()

    def toggle(self):
        for w in (self.submit,self.connect_button,self.disconnect_button): w.configure(state='disabled' if self.busy else 'normal')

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
        self.status.set('● Đã kết nối TCP' if self.controller.client else '● Chưa kết nối')
        self.status_label.configure(style='Connected.Status.TLabel' if self.controller.client else 'Status.TLabel')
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
