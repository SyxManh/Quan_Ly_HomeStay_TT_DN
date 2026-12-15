"""Shared desktop design tokens; independent of networking and business rules."""
import tkinter as tk
from tkinter import ttk, font as tkfont

COLORS = {
    'bg': '#f4f6f2', 'surface': '#ffffff', 'ink': '#183b32',
    'text': '#253c36', 'muted': '#718078', 'line': '#e0e8df',
    'green': '#246b50', 'green_hover': '#19533d', 'soft': '#e8f1e6',
    'nav': '#153d32', 'nav_hover': '#214e3f', 'nav_text': '#d7e7dc',
    'gold': '#b18a4f', 'error': '#a7473f', 'error_bg': '#fff0ec',
}


def apply_theme(root):
    families = set(tkfont.families(root))
    family = next((f for f in ('Segoe UI', 'Noto Sans', 'DejaVu Sans') if f in families), 'TkDefaultFont')
    root.ui_font = family
    root.option_add('*Font', (family, 10))
    root.option_add('*TCombobox*Listbox.font', (family, 10))
    root.option_add('*TCombobox*Listbox.background', COLORS['surface'])
    root.option_add('*TCombobox*Listbox.selectBackground', COLORS['soft'])
    root.option_add('*TCombobox*Listbox.selectForeground', COLORS['ink'])
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('.', font=(family, 10))
    style.configure('TFrame', background=COLORS['bg'])
    style.configure('Surface.TFrame', background=COLORS['surface'])
    style.configure('TLabel', background=COLORS['bg'], foreground=COLORS['text'])
    style.configure('Surface.TLabel', background=COLORS['surface'], foreground=COLORS['text'])
    style.configure('Muted.TLabel', foreground=COLORS['muted'])
    style.configure('SurfaceMuted.TLabel', background=COLORS['surface'], foreground=COLORS['muted'])
    style.configure('Title.TLabel', font=(family, 24, 'bold'), foreground=COLORS['ink'])
    style.configure('TButton', padding=(13, 8), background='white', foreground=COLORS['ink'],
                    bordercolor=COLORS['line'], lightcolor='white', darkcolor='white', relief='flat')
    style.map('TButton', background=[('active', COLORS['soft']), ('disabled', '#edf0eb')],
              foreground=[('disabled', '#a2ada5')])
    style.configure('Primary.TButton', background=COLORS['green'], foreground='white',
                    bordercolor=COLORS['green'], font=(family, 10, 'bold'))
    style.map('Primary.TButton', background=[('active', COLORS['green_hover']), ('disabled', '#a6baaa')],
              foreground=[('disabled', '#f7faf6'), ('!disabled', 'white')])
    style.configure('Quiet.TButton', background=COLORS['bg'], bordercolor=COLORS['bg'],
                    foreground=COLORS['green'], padding=(10, 6))
    style.configure('Danger.TButton', foreground=COLORS['error'])
    style.configure('TEntry', padding=(10, 8), fieldbackground='white', foreground=COLORS['ink'],
                    bordercolor=COLORS['line'], lightcolor='white', darkcolor='white')
    style.map('TEntry', bordercolor=[('focus', COLORS['green'])])
    style.configure('TCombobox', padding=(9, 7), foreground=COLORS['ink'],
                    fieldbackground='white', background='white', bordercolor=COLORS['line'], arrowsize=12)
    style.map('TCombobox', fieldbackground=[('readonly', 'white')],
              selectbackground=[('readonly', 'white')], selectforeground=[('readonly', COLORS['ink'])])
    style.configure('Treeview', rowheight=36, font=(family, 10), background='white',
                    fieldbackground='white', foreground=COLORS['text'], borderwidth=0)
    style.configure('Treeview.Heading', background='#edf2e9', foreground='#617262',
                    font=(family, 9, 'bold'), padding=(12, 11), relief='flat', borderwidth=0)
    style.map('Treeview', background=[('selected', '#dfeddf')], foreground=[('selected', COLORS['ink'])])
    style.configure('Navigation.Treeview', background=COLORS['nav'], fieldbackground=COLORS['nav'],
                    foreground=COLORS['nav_text'], rowheight=34, borderwidth=0, font=(family, 10),
                    bordercolor=COLORS['nav'], lightcolor=COLORS['nav'], darkcolor=COLORS['nav'])
    style.layout('Navigation.Treeview', [('Treeview.treearea', {'sticky':'nswe'})])
    style.map('Navigation.Treeview', background=[('selected', '#32634d')], foreground=[('selected', '#ffffff')])
    style.configure('TNotebook', background=COLORS['bg'], borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure('TNotebook.Tab', background=COLORS['bg'], foreground=COLORS['muted'],
                    padding=(17, 10), font=(family, 10), borderwidth=0)
    style.map('TNotebook.Tab', background=[('selected', 'white')],
              foreground=[('selected', COLORS['green'])], font=[('selected', (family, 10, 'bold'))])
    style.configure('Vertical.TScrollbar', background='#d6e1d3', troughcolor=COLORS['bg'],
                    borderwidth=0, arrowsize=11, width=10)
    style.configure('Horizontal.TScrollbar', background='#d6e1d3', troughcolor=COLORS['bg'],
                    borderwidth=0, arrowsize=11, width=10)
    style.configure('Status.TLabel', background='#edf2e9', foreground=COLORS['muted'], font=(family, 9))
    style.configure('Connected.Status.TLabel', background='#edf2e9', foreground=COLORS['green'], font=(family, 9))
    return style


def initials(name):
    words = str(name or 'Khách').split()
    return ''.join(w[0] for w in words[-2:]).upper() or 'KH'


class RoundedPanel(tk.Canvas):
    """A resizable surface for room cards, using native Tk drawing."""
    def __init__(self, master, padding=16, **kwargs):
        super().__init__(master, bg=COLORS['bg'], highlightthickness=0, **kwargs)
        self.padding = padding
        self.body = tk.Frame(self, bg='white')
        self.window = self.create_window(padding, padding, window=self.body, anchor='nw')
        self.body.bind('<Configure>', self._body_size)
        self.bind('<Configure>', self._size)

    def _body_size(self, _=None):
        needed = self.body.winfo_reqheight() + 2*self.padding
        if self.winfo_reqheight() != needed:
            self.configure(height=needed)
        self._outline()

    def _size(self, event):
        self.itemconfigure(self.window, width=max(1, event.width-2*self.padding))
        self._outline()

    def _outline(self):
        self.delete('outline')
        w = max(1, self.winfo_width())-1
        h = max(1, self.winfo_reqheight())-1
        r = 14
        self.create_polygon(r, 1, w-r, 1, w, 1, w, r, w, h-r, w, h, w-r, h,
                            r, h, 1, h, 1, h-r, 1, r, 1, 1,
                            smooth=True, splinesteps=24, fill='white', outline=COLORS['line'], tags='outline')
        self.tag_lower('outline')
