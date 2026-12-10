import os
import queue
import threading
import logging
import tkinter as tk
from tkinter import ttk, messagebox

class QueueLog(logging.Handler):
    def __init__(self, events):
        super().__init__(); self.events=events
    def emit(self, record):
        self.events.put(('log',self.format(record)))

class ServerView(tk.Tk):
    def __init__(self):
        super().__init__(); self.title('F5 Homestay • Server'); self.geometry('980x650'); self.minsize(760,480)
        self.configure(bg='#f3f6f9')
        self.events=queue.Queue(); self.server=None; self.busy=False; self.peers=set(); self.requests=0; self.closing=False
        self.protocol('WM_DELETE_WINDOW',self.close_app)
        style=ttk.Style(self); style.theme_use('clam')
        style.configure('TFrame',background='#f3f6f9')
        style.configure('TLabel',background='#f3f6f9',foreground='#243746',font=('Segoe UI',10))
        style.configure('TButton',padding=(11,7),font=('Segoe UI',10))
        style.configure('Primary.TButton',background='#176b5b',foreground='white',padding=(13,8),font=('Segoe UI',10,'bold'))
        style.map('Primary.TButton',background=[('active','#125747'),('disabled','#aebdb9')],foreground=[('disabled','#eef3f2')])
        style.configure('Danger.TButton',foreground='#9d3e37')
        style.configure('TEntry',padding=6)
        style.configure('Treeview',rowheight=30,font=('Segoe UI',10),background='white',fieldbackground='white',foreground='#243746')
        style.configure('Treeview.Heading',background='#e5edf2',foreground='#29465a',font=('Segoe UI',9,'bold'),padding=7)
        head=tk.Frame(self,bg='#12304b'); head.pack(fill='x')
        tk.Label(head,text='F5  |  SERVER HOMESTAY',font=('Segoe UI',23,'bold'),fg='white',bg='#12304b').pack(anchor='w',padx=24,pady=(14,0))
        tk.Label(head,text='TRUNG TÂM ĐIỀU KHIỂN  •  TCP SOCKET / MYSQL',fg='#b5d8ed',bg='#12304b').pack(anchor='w',padx=25,pady=(3,14))
        bar=ttk.Frame(self,padding=12); bar.pack(fill='x')
        ttk.Label(bar,text='Địa chỉ lắng nghe').pack(side='left'); self.host=ttk.Entry(bar,width=17); self.host.insert(0,os.getenv('SERVER_HOST','127.0.0.1')); self.host.pack(side='left',padx=6)
        ttk.Label(bar,text='Port').pack(side='left'); self.port=ttk.Entry(bar,width=7); self.port.insert(0,os.getenv('SERVER_PORT','6000')); self.port.pack(side='left',padx=6)
        self.start=ttk.Button(bar,text='Khởi động Server',command=self.start_server,style='Primary.TButton'); self.start.pack(side='left',padx=6)
        self.stop=ttk.Button(bar,text='Dừng Server',command=self.stop_server,state='disabled',style='Danger.TButton'); self.stop.pack(side='left')
        self.db=ttk.Button(bar,text='Kiểm tra MySQL',command=self.check_db); self.db.pack(side='right')
        cards=ttk.Frame(self,padding=(12,0)); cards.pack(fill='x')
        self.state=tk.StringVar(value='Đã dừng'); self.dbstate=tk.StringVar(value='Chưa kiểm tra'); self.count=tk.StringVar(value='0'); self.total=tk.StringVar(value='0')
        for i,(label,var) in enumerate([('TRẠNG THÁI SERVER',self.state),('KẾT NỐI MYSQL',self.dbstate),('CLIENT ĐANG KẾT NỐI',self.count),('YÊU CẦU ĐÃ XỬ LÝ',self.total)]):
            frame=tk.Frame(cards,bg='#e8f0f7',padx=14,pady=12); frame.grid(row=0,column=i,sticky='nsew',padx=4); cards.columnconfigure(i,weight=1)
            tk.Label(frame,text=label,font=('Segoe UI',9,'bold'),bg='#e8f0f7',fg='#49677c').pack(anchor='w'); tk.Label(frame,textvariable=var,font=('Segoe UI',18,'bold'),bg='#e8f0f7',fg='#12304b').pack(anchor='w')
        self.endpoint=tk.StringVar(value='TCP socket: chưa khởi động')
        ttk.Label(self,textvariable=self.endpoint,wraplength=920,padding=12).pack(fill='x')
        pane=ttk.Panedwindow(self,orient='horizontal'); pane.pack(fill='both',expand=True,padx=12,pady=12)
        left=ttk.Frame(pane,padding=6); pane.add(left,weight=1); ttk.Label(left,text='CLIENT ĐANG HOẠT ĐỘNG',font=('Segoe UI',11,'bold')).pack(anchor='w',pady=5); self.clients=tk.Listbox(left,font=('Segoe UI',10),bg='white',fg='#29465a',selectbackground='#d6ebe4',selectforeground='#12304b',borderwidth=0,highlightthickness=1,highlightbackground='#d6e0e7'); self.clients.pack(fill='both',expand=True)
        self.refresh_clients()
        right=ttk.Frame(pane,padding=6); pane.add(right,weight=3); ttk.Label(right,text='NHẬT KÝ SERVER',font=('Segoe UI',11,'bold')).pack(anchor='w',pady=5); ttk.Button(right,text='Xóa nhật ký hiển thị',command=self.clear_log).pack(anchor='e'); box=ttk.Frame(right); box.pack(fill='both',expand=True); self.log=tk.Text(box,bg='#14283a',fg='#e0edf5',font=('Consolas',10),wrap='word',state='disabled'); self.log.pack(side='left',fill='both',expand=True); sb=ttk.Scrollbar(box,command=self.log.yview); sb.pack(side='right',fill='y'); self.log.configure(yscrollcommand=sb.set)
        ttk.Label(self,text='TCP/JSON Lines • Nhật ký: nhận → xử lý → trả kết quả; không ghi mật khẩu, token hoặc CCCD',padding=10).pack(fill='x')
        self.handler=QueueLog(self.events); self.handler.setFormatter(logging.Formatter('%(asctime)s | %(levelname)s | %(message)s')); logging.getLogger().addHandler(self.handler); logging.getLogger().setLevel(logging.INFO)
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
