"""A focused revenue overview; all values come from scoped Server reports."""
import tkinter as tk
from tkinter import ttk
from common.ui_theme import COLORS as C, RoundedPanel
from client.views.presentation import display


class AnalyticsView(ttk.Frame):
    def __init__(self,master):
        super().__init__(master)
        self.data=None
        self.canvas=tk.Canvas(self,bg=C['bg'],highlightthickness=0)
        self.canvas.pack(side='left',fill='both',expand=True)
        scroll=ttk.Scrollbar(self,command=self.canvas.yview);scroll.pack(side='right',fill='y')
        self.canvas.configure(yscrollcommand=scroll.set)
        self.body=ttk.Frame(self.canvas,padding=(0,12,10,12))
        self.window=self.canvas.create_window(0,0,window=self.body,anchor='nw')
        self.body.bind('<Configure>',lambda _:self.canvas.configure(scrollregion=self.canvas.bbox('all')))
        self.canvas.bind('<Configure>',lambda e:self.canvas.itemconfigure(self.window,width=e.width))

    def render(self,data):
        position=self.canvas.yview()[0]
        self.data=data
        for w in self.body.winfo_children():w.destroy()
        period=data.get('period',{})
        span=f"{period.get('from') or 'Từ đầu'} → {period.get('to') or 'hiện tại'}"
        ttk.Label(self.body,text='TỔNG QUAN THU VÀ ĐẶT PHÒNG',foreground=C['green'],
                  font=(self.winfo_toplevel().ui_font,11,'bold')).pack(anchor='w')
        ttk.Label(self.body,text=span+' · Chỉ tính giao dịch thành công, trừ tiền hoàn.',
                  style='Muted.TLabel',wraplength=650).pack(anchor='w',pady=(4,12))
        metrics=ttk.Frame(self.body);metrics.pack(fill='x')
        panels=[]
        for i,(key,title) in enumerate((('totalRevenue','THU RÒNG'),('deposits','ĐÃ THU CỌC'),
                                         ('remaining','ĐÃ THU CÒN LẠI'),('refunds','ĐÃ HOÀN'))):
            panel=RoundedPanel(metrics,padding=12,width=190)
            panels.append(panel)
            panel.grid(row=i//2,column=i%2,sticky='nsew',padx=(0,10),pady=(0,10))
            metrics.columnconfigure(i%2,weight=1,uniform='report')
            tk.Label(panel.body,text=title,bg='white',fg=C['muted'],anchor='w',font=(self.winfo_toplevel().ui_font,9,'bold')).pack(fill='x')
            tk.Label(panel.body,text=display('amount',data.get(key,0)),bg='white',fg=C['green'],anchor='w',
                     font=(self.winfo_toplevel().ui_font,20,'bold')).pack(fill='x',pady=(6,1))
        def reflow(event):
            columns=4 if event.width>=950 else 2
            for col in range(4):metrics.columnconfigure(col,weight=1 if col<columns else 0,uniform='report' if col<columns else '')
            for index,panel in enumerate(panels):panel.grid(row=index//columns,column=index%columns)
        metrics.bind('<Configure>',reflow)
        counts=f"{data.get('totalBookings',0)} đơn trong kỳ · {data.get('assignedHomestays',0)} chỗ nghỉ trong phạm vi · {data.get('approvedHomestays',0)} đã duyệt"
        if 'users' in data:counts+=f" · {data['users']} tài khoản"
        ttk.Label(self.body,text=counts,wraplength=850).pack(anchor='w',pady=(0,12))
        ttk.Label(self.body,text='Thu ròng theo tháng',font=(self.winfo_toplevel().ui_font,12,'bold')).pack(anchor='w')
        cp=data.get('chartPeriod',{})
        ttk.Label(self.body,text=f"{cp.get('from','')} → {cp.get('to','')} · Tối đa 12 tháng; vẫn áp dụng bộ lọc báo cáo.",
                  style='Muted.TLabel',wraplength=800).pack(anchor='w',pady=(3,8))
        chart=tk.Canvas(self.body,height=245,bg='white',highlightthickness=1,highlightbackground=C['line'])
        chart.pack(fill='x')
        chart.bind('<Configure>',lambda e:self.draw_chart(chart,data.get('monthlyRevenue',[]),e.width))
        self.draw_chart(chart,data.get('monthlyRevenue',[]),850)
        statuses=data.get('bookingStatuses',[])
        if statuses:
            ttk.Label(self.body,text='Trạng thái đơn trong kỳ',font=(self.winfo_toplevel().ui_font,12,'bold')).pack(anchor='w',pady=(16,8))
            for row in statuses:
                line=ttk.Frame(self.body);line.pack(fill='x',pady=3)
                ttk.Label(line,text=display('booking_status',row['booking_status']),width=24).pack(side='left')
                ttk.Label(line,text=str(row['count'])+' đơn').pack(side='right')
                ttk.Progressbar(line,maximum=max(1,data['totalBookings']),value=row['count']).pack(side='left',fill='x',expand=True,padx=12)
        else:
            ttk.Label(self.body,text='Chưa có đơn trong khoảng ngày đã chọn.',style='Muted.TLabel').pack(anchor='w',pady=12)
        ttk.Label(self.body,text='Đơn tính theo ngày tạo đơn; thu tính theo ngày giao dịch. Chỗ nghỉ và tài khoản là số hiện tại.\n'+
                  'Đây là thu ròng từ sổ giao dịch của đồ án, chưa phải lợi nhuận. Cập nhật: '+str(data.get('generatedAt','')),
                  style='Muted.TLabel',wraplength=850).pack(anchor='w',pady=(12,0))
        self.body.update_idletasks();self.canvas.yview_moveto(position)

    def draw_chart(self,chart,rows,width):
        chart.delete('all')
        left,right,top,bottom=85,max(110,width-20),30,200
        values=[float(r.get('netRevenue',0)) for r in rows]
        low=min([0]+values);high=max([0]+values)
        if low==high:high=1
        def y(v):return bottom-(v-low)/(high-low)*(bottom-top)
        chart.create_text(left,14,text='Thu ròng (đ)',anchor='w',fill=C['muted'])
        for value in (low,0,high):
            yy=y(value)
            chart.create_line(left,yy,right,yy,fill=C['line'])
            chart.create_text(left-8,yy,text=f'{value:,.0f}'.replace(',','.'),anchor='e',fill=C['muted'])
        step=(right-left)/max(1,len(rows))
        for i,(row,value) in enumerate(zip(rows,values)):
            x=left+step*(i+.5)
            chart.create_rectangle(x-step*.28,min(y(0),y(value)),x+step*.28,max(y(0),y(value)),
                                   fill=C['green'] if value>=0 else C['error'],outline='')
            chart.create_text(x,bottom+16,text=str(row['month'])[2:],fill=C['muted'],font=(self.winfo_toplevel().ui_font,8))
        if not any(values):
            chart.create_text((left+right)/2,110,text='Chưa có thu ròng trong khoảng hiển thị',fill=C['muted'])
        chart.create_text(right,236,text='Tháng giao dịch (năm-tháng)',anchor='e',fill=C['muted'])

    def clear(self):
        self.data=None
        for w in self.body.winfo_children():w.destroy()
