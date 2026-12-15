import os
import queue
import threading
import logging
import tkinter as tk
from tkinter import ttk, messagebox
from common.ui_theme import COLORS as C, apply_theme, RoundedPanel

class QueueLog(logging.Handler):
    def __init__(self, events):
        super().__init__(); self.events=events
    def emit(self, record):
        self.events.put(('log',self.format(record)))

class ServerView(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('F5 Stay • Máy chủ')
        self.geometry(f'{min(1180,self.winfo_screenwidth()-70)}x{min(800,self.winfo_screenheight()-80)}'); self.minsize(900,650)
        self.configure(bg=C['bg'])
        self.events=queue.Queue(); self.server=None; self.busy=False; self.peers=set(); self.requests=0; self.closing=False
        self.protocol('WM_DELETE_WINDOW',self.close_app)
        apply_theme(self); f=self.ui_font
        self.state=tk.StringVar(value='Đã dừng'); self.dbstate=tk.StringVar(value='Chưa kiểm tra')
        self.count=tk.StringVar(value='0'); self.total=tk.StringVar(value='0')
        header=tk.Frame(self,bg='white',padx=28,pady=20);header.pack(fill='x')
        tk.Label(header,text='F5 STAY',bg=C['nav'],fg='#e1efb6',font=(f,14,'bold'),padx=14,pady=10).pack(side='left',padx=(0,18))
        titles=tk.Frame(header,bg='white');titles.pack(side='left')
        tk.Label(titles,text='Trung tâm vận hành',font=(f,23,'bold'),bg='white',fg=C['ink']).pack(anchor='w')
        tk.Label(titles,text='Theo dõi kết nối, dữ liệu và hoạt động của hệ thống lưu trú.',bg='white',fg=C['muted'],font=(f,10)).pack(anchor='w',pady=(4,0))
        tk.Label(header,text='MÁY CHỦ',bg=C['soft'],fg=C['green'],font=(f,9,'bold'),padx=12,pady=6).pack(side='right')
        content=ttk.Frame(self,padding=(26,20,26,0));content.pack(fill='both',expand=True)
        metrics=ttk.Frame(content);metrics.pack(fill='x',pady=(0,16))
        for i,(caption,var,note) in enumerate([
            ('TRẠNG THÁI',self.state,'Dịch vụ TCP của ứng dụng'),
            ('CƠ SỞ DỮ LIỆU',self.dbstate,'Kết nối MySQL'),
            ('CLIENT TRỰC TUYẾN',self.count,'Phiên đang kết nối'),
            ('YÊU CẦU ĐÃ XỬ LÝ',self.total,'Trong lần khởi động này')]):
            surface=RoundedPanel(metrics,padding=16,width=240);surface.grid(row=0,column=i,sticky='nsew',padx=(0,10) if i<3 else 0)
            metrics.columnconfigure(i,weight=1,uniform='metrics')
            card=surface.body
            tk.Label(card,text=caption,font=(f,8,'bold'),bg='white',fg=C['muted'],anchor='w').pack(fill='x')
            tk.Label(card,textvariable=var,font=(f,18,'bold'),bg='white',fg=C['green'],anchor='w').pack(fill='x',pady=(7,5))
            tk.Label(card,text=note,font=(f,8),bg='white',fg=C['muted'],anchor='w').pack(fill='x')
        connection=tk.Frame(content,bg='white',highlightthickness=1,highlightbackground=C['line'],padx=16,pady=13)
        connection.pack(fill='x')
        ttk.Label(connection,text='Địa chỉ',style='SurfaceMuted.TLabel').pack(side='left')
        self.host=ttk.Entry(connection,width=16);self.host.insert(0,os.getenv('SERVER_HOST','127.0.0.1'));self.host.pack(side='left',padx=(8,15))
        ttk.Label(connection,text='Cổng',style='SurfaceMuted.TLabel').pack(side='left')
        self.port=ttk.Entry(connection,width=7);self.port.insert(0,os.getenv('SERVER_PORT','6000'));self.port.pack(side='left',padx=8)
        self.start=ttk.Button(connection,text='Khởi động máy chủ',command=self.start_server,style='Primary.TButton');self.start.pack(side='left',padx=(8,7))
        self.stop=ttk.Button(connection,text='Dừng máy chủ',command=self.stop_server,state='disabled',style='Danger.TButton');self.stop.pack(side='left')
        self.db=ttk.Button(connection,text='Kiểm tra MySQL',command=self.check_db);self.db.pack(side='right')
        self.endpoint=tk.StringVar(value='Máy chủ chưa khởi động. Client sẽ kết nối theo địa chỉ và cổng được thiết lập ở trên.')
        ttk.Label(content,textvariable=self.endpoint,style='Muted.TLabel',wraplength=1050).pack(fill='x',pady=(10,14))
        pane=ttk.Panedwindow(content,orient='horizontal');pane.pack(fill='both',expand=True)
        left=ttk.Frame(pane,style='Surface.TFrame',padding=16);pane.add(left,weight=1)
        ttk.Label(left,text='Thiết bị đang kết nối',style='Surface.TLabel',font=(f,12,'bold')).pack(anchor='w',pady=(0,4))
        ttk.Label(left,text='Các phiên làm việc với máy chủ',style='SurfaceMuted.TLabel',font=(f,8)).pack(anchor='w',pady=(0,15))
        self.clients=tk.Listbox(left,font=(f,10),bg='white',fg=C['text'],selectbackground=C['soft'],
            selectforeground=C['ink'],relief='flat',highlightthickness=0,width=25)
        self.clients.pack(fill='both',expand=True);self.refresh_clients()
        right=ttk.Frame(pane,style='Surface.TFrame',padding=16);pane.add(right,weight=3)
        toolbar=ttk.Frame(right,style='Surface.TFrame');toolbar.pack(fill='x',pady=(0,10))
        ttk.Label(toolbar,text='Nhật ký hoạt động',style='Surface.TLabel',font=(f,12,'bold')).pack(side='left')
        ttk.Button(toolbar,text='Xóa hiển thị',command=self.clear_log,style='Quiet.TButton').pack(side='right')
        box=ttk.Frame(right,style='Surface.TFrame');box.pack(fill='both',expand=True)
        self.log=tk.Text(box,bg='#183b32',fg='#d3e8d6',font=('Consolas',10),wrap='word',state='disabled',
            relief='flat',padx=14,pady=12,spacing3=4,highlightthickness=0)
        self.log.pack(side='left',fill='both',expand=True)
        sb=ttk.Scrollbar(box,command=self.log.yview);sb.pack(side='right',fill='y');self.log.configure(yscrollcommand=sb.set)
        ttk.Label(self,text='F5 Stay  ·  TCP / JSON Lines  ·  Nhật ký không ghi mật khẩu, token hoặc CCCD',style='Muted.TLabel',padding=(28,12),font=(f,9)).pack(fill='x')
        self.handler=QueueLog(self.events);self.handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s'))
        logging.getLogger().addHandler(self.handler);logging.getLogger().setLevel(logging.INFO)
        self.after(80,self.poll)

    def update_buttons(self):
        self.start.configure(state='disabled' if self.busy or self.server else 'normal'); self.stop.configure(state='normal' if self.server and not self.busy else 'disabled'); self.db.configure(state='disabled' if self.busy else 'normal')
        for entry in (self.host,self.port): entry.configure(state='disabled' if self.busy or self.server else 'normal')
    def work(self,fn,kind):
        self.busy=True; self.update_buttons()
        def worker():
            try: self.events.put((kind,fn()))
            except Exception as e: self.events.put(('error',str(e)))
        threading.Thread(target=worker,daemon=True).start()
    def check_db(self):
        def check():
            from server.database.connection import fetch_one
            fetch_one('SELECT 1 AS connected'); return True
        self.work(check,'db')
    def start_server(self):
        try:
            host=self.host.get().strip(); port=int(self.port.get()); assert host and 1<=port<=65535
        except (ValueError,AssertionError): messagebox.showerror('Lỗi','Địa chỉ và cổng không hợp lệ.'); return
        self.state.set('Đang khởi động'); self.requests=0; self.total.set('0')
        def start():
            from server.database.connection import fetch_one
            from server.network.tcp_server import ThreadedTCPServer, ClientHandler, describe_listener
            fetch_one('SELECT 1 AS connected')
            self.events.put(('db_ok',True))
            events=self.events
            class ObservedHandler(ClientHandler):
                def setup(self):
                    super().setup(); self.peer=f'{self.client_address[0]}:{self.client_address[1]}'
                    with self.server.connections_lock: self.server.connections.add(self.request)
                    events.put(('join',self.peer))
                def finish(self):
                    try: super().finish()
                    finally:
                        with self.server.connections_lock: self.server.connections.discard(self.request)
                        events.put(('leave',self.peer))
                def on_request_processed(self): events.put(('request',None))
            srv=ThreadedTCPServer((host,port),ObservedHandler); srv.connections=set(); srv.connections_lock=threading.Lock()
            threading.Thread(target=srv.serve_forever,daemon=True).start()
            logging.info('Đang lắng nghe | %s',describe_listener(srv.server_address))
            return srv
        self.work(start,'started')
    def stop_server(self):
        srv=self.server
        if not srv: return
        self.state.set('Đang dừng')
        def stop():
            import socket
            srv.shutdown()
            with srv.connections_lock: connections=list(srv.connections)
            for conn in connections:
                try: conn.shutdown(socket.SHUT_RDWR)
                except OSError: pass
            srv.server_close(); logging.info('Server đã dừng'); return None
        self.work(stop,'stopped')
    def clear_log(self):
        self.log.configure(state='normal'); self.log.delete('1.0','end'); self.log.configure(state='disabled')
    def append(self,text):
        self.log.configure(state='normal'); self.log.insert('end',text+'\n'); self.log.see('end'); self.log.configure(state='disabled')
    def poll(self):
        try:
            while True:
                kind,value=self.events.get_nowait()
                if kind=='log': self.append(value); continue
                if kind in ('join','leave'):
                    if kind=='join': self.peers.add(value)
                    else: self.peers.discard(value)
                    self.refresh_clients(); self.count.set(str(len(self.peers))); continue
                if kind=='request': self.requests+=1; self.total.set(str(self.requests)); continue
                if kind=='db_ok': self.dbstate.set('Đã kết nối'); continue
                self.busy=False
                if kind=='started':
                    from server.network.tcp_server import describe_listener
                    self.server=value; self.state.set('Đang lắng nghe'); self.endpoint.set(describe_listener(value.server_address))
                elif kind=='stopped':
                    self.server=None; self.state.set('Đã dừng'); self.endpoint.set('TCP socket: đã dừng'); self.peers.clear(); self.refresh_clients(); self.count.set('0')
                    if self.closing: self.destroy(); return
                elif kind=='db': self.dbstate.set('Đã kết nối')
                elif kind=='error':
                    self.state.set('Đang lắng nghe' if self.server else 'Đã dừng'); self.dbstate.set('Kiểm tra cấu hình'); self.append('Lỗi: '+value); messagebox.showerror('Lỗi Server',value)
                self.update_buttons()
        except queue.Empty: pass
        self.after(80,self.poll)
    def refresh_clients(self):
        self.clients.delete(0,'end')
        if self.peers:
            for peer in sorted(self.peers): self.clients.insert('end',peer)
        else:
            self.clients.insert('end','Chưa có Client kết nối')
            self.clients.itemconfigure(0,fg='#8394a0')
    def close_app(self):
        if self.busy: messagebox.showinfo('Đang xử lý','Hãy chờ thao tác hoàn tất.'); return
        if self.server: self.closing=True; self.stop_server()
        else: self.destroy()
    def destroy(self):
        logging.getLogger().removeHandler(self.handler); super().destroy()
