try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass
from client.views.guided_view import ClientView
if __name__ == '__main__':
    ClientView().mainloop()
