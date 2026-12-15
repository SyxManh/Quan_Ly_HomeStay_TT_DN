class AppError(Exception):
    def __init__(self, message, code='ERROR'):
        super().__init__(message)
        self.code=code

def require(data, *keys):
    missing = [k for k in keys if data.get(k) is None or data.get(k) == ""]
    if missing:
        raise AppError("Thiếu thông tin: " + ", ".join(missing))

def ok(data=None, message="Thành công"):
    return {"success": True, "message": message, "data": data}

def fail(message, code="ERROR"):
    return {"success": False, "message": message, "code": code, "data": None}
