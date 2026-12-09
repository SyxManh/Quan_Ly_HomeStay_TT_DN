from server.modules.auth import service

def handle(action, ctx, data, token=None):
    if action == "AUTH_REGISTER":
        return service.register(data, "CUSTOMER")
    if action == "AUTH_REGISTER_HOST":
        return service.register(data, "HOST")
    if action == "AUTH_LOGIN":
        return service.login(data)
    if action == "AUTH_LOGOUT":
        return service.logout(token)
    if action == "AUTH_UPDATE_PROFILE":
        return service.update_profile(ctx, data)
    if action == "AUTH_CHANGE_PASSWORD":
        return service.change_password(ctx, data)
    raise ValueError("Action tài khoản không hợp lệ")
