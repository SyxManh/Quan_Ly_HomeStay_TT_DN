try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from server.views.gui_view import ServerView
if __name__ == '__main__':
    ServerView().mainloop()
