# Kiến trúc triển khai

```mermaid
flowchart LR
  subgraph CLIENT[Client Python - MVC]
    V[View Console] --> C[Controller]
    C --> M[Model / Session]
    C --> N[TCP Client]
  end
  N <-->|TCP + JSON Lines| S[TCP Server]
  subgraph SERVER[Server Python]
    S --> R[Router + Permission]
    R --> SC[Module Controller]
    SC --> SV[Service nghiệp vụ]
    SV --> DB[Database access]
  end
  DB <--> MYSQL[(MySQL)]
```

## Quy tắc
- Client chỉ giao tiếp với Server, không truy cập MySQL.
- Mỗi kết nối TCP được xử lý trong một thread.
- Một yêu cầu TCP là một dòng JSON kết thúc bằng `\\n`.
- `request_id` dùng để ghép phản hồi với yêu cầu.
- Kiểm tra quyền luôn thực hiện tại Server, không dựa vào việc ẩn menu ở Client.
- Tạo đơn đặt phòng khóa dòng Homestay trong transaction (`SELECT ... FOR UPDATE`) trước khi kiểm tra trùng lịch.
