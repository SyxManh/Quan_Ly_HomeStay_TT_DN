from server.modules.service import service

def handle(action,ctx,data):
    if action=="SERVICE_REQUEST_CREATE": return service.request_service(ctx,data)
    if action=="SERVICE_REQUEST_LIST": return service.list_requests(ctx,data)
    if action=="SERVICE_REQUEST_UPDATE": return service.update_request(ctx,data)
    raise ValueError("Action dịch vụ không hợp lệ")
