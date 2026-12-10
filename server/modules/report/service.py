from server.database.connection import execute
from server.core.errors import AppError, require, ok
from server.modules.common import can_access_homestay

def send(ctx,data):
    require(data,"homestayId","kind","content")
    h=can_access_homestay(ctx,data["homestayId"])
    rid,_=execute("INSERT INTO reports(homestay_id,kind,content,from_id) VALUES(%s,%s,%s,%s)",
                  (h["id"],data["kind"],data["content"],ctx["user"]["id"]))
    return ok({"reportId":rid},"Đã gửi báo cáo cho Chủ nhà")
