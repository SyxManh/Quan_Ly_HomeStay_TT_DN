from server.modules.report import service

def handle(action,ctx,data):
    if action=="MANAGER_REPORT_SEND":
        return service.send(ctx,data)
    raise ValueError("Action báo cáo không hợp lệ")
