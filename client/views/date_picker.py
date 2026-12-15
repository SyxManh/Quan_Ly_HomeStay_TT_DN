"""Small keyboard-friendly date picker that writes the existing ISO date field."""
import calendar
from datetime import date
import tkinter as tk
from tkinter import ttk
from common.ui_theme import COLORS as C


class DatePicker(tk.Toplevel):
    def __init__(self, entry):
        super().__init__(entry.winfo_toplevel())
        self.previous_grab=self.grab_current()
        self.entry = entry
        try: self.selected = date.fromisoformat(entry.get().strip())
        except ValueError: self.selected = date.today()
        self.year, self.month = self.selected.year, self.selected.month
        self.title('Chọn ngày'); self.configure(bg='white'); self.resizable(False, False)
        self.transient(entry.winfo_toplevel())
        self.protocol('WM_DELETE_WINDOW', self.destroy)
        self.bind('<Escape>', lambda _: self.destroy())
        header=ttk.Frame(self,style='Surface.TFrame',padding=12); header.pack(fill='x')
        ttk.Button(header,text='‹',width=3,command=lambda:self.change(-1)).pack(side='left')
        self.caption=ttk.Label(header,style='Surface.TLabel',anchor='center'); self.caption.pack(side='left',fill='x',expand=True,padx=10)
        ttk.Button(header,text='›',width=3,command=lambda:self.change(1)).pack(side='right')
        self.grid_frame=ttk.Frame(self,style='Surface.TFrame',padding=(12,0,12,12)); self.grid_frame.pack()
        ttk.Button(self,text='Chọn hôm nay',command=lambda:self.choose(date.today()),style='Quiet.TButton').pack(pady=(0,10))
        self.render()
        self.update_idletasks()
        x=min(entry.winfo_rootx(),self.winfo_screenwidth()-self.winfo_reqwidth()-12)
        y=min(entry.winfo_rooty()+entry.winfo_height()+5,self.winfo_screenheight()-self.winfo_reqheight()-50)
        self.geometry(f'+{max(0,x)}+{max(0,y)}')
        self.grab_set(); self.focus_set()

    def change(self, offset):
        index=self.year*12+self.month-1+offset
        self.year,self.month=divmod(index,12);self.month+=1
        self.render()

    def render(self):
        self.caption.configure(text=f'Tháng {self.month} · {self.year}')
        for widget in self.grid_frame.winfo_children():widget.destroy()
        for col,title in enumerate(('T2','T3','T4','T5','T6','T7','CN')):
            ttk.Label(self.grid_frame,text=title,style='SurfaceMuted.TLabel',anchor='center').grid(row=0,column=col,pady=(4,7))
        for row,week in enumerate(calendar.monthcalendar(self.year,self.month),1):
            for col,day in enumerate(week):
                if day:
                    value=date(self.year,self.month,day)
                    ttk.Button(self.grid_frame,text=str(day),width=3,
                               style='Primary.TButton' if value==self.selected else 'TButton',
                               command=lambda d=value:self.choose(d)).grid(row=row,column=col,padx=1,pady=1)

    def choose(self, value):
        self.entry.delete(0,'end'); self.entry.insert(0,value.isoformat())
        self.entry.event_generate('<<DatePicked>>')
        self.destroy()

    def destroy(self):
        previous=self.previous_grab
        super().destroy()
        if previous:
            try:
                if previous.winfo_exists():previous.grab_set()
            except tk.TclError:pass
