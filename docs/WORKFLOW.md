# Workflow nghiệp vụ chính

```mermaid
flowchart TD
  A[Khách tìm kiếm Homestay] --> B[Chọn ngày và tạo đơn]
  B --> C[WAITING_DEPOSIT]
  C --> D[Khách đặt cọc]
  D --> E[PENDING_APPROVAL]
  E --> F{Lễ tân duyệt?}
  F -->|Không| G[REJECTED + ghi nhận hoàn cọc]
  F -->|Có| H[APPROVED]
  H --> I[Khách khai báo đủ thông tin]
  I --> J{Từ 2 khách?}
  J -->|Có| K[Gửi khai báo tạm trú]
  J -->|Không| L[Check-in]
  K --> L
  L --> M[Nhập CCCD và xác minh ngay trong Check-in]
  M --> N[CHECKED_IN]
  N --> O[Yêu cầu dịch vụ phòng nếu có]
  O --> P[Thanh toán phần còn lại]
  P --> Q[Check-out + ghi nhận tình trạng phòng]
  Q --> R[COMPLETED]
  R --> S[Khách đánh giá]
```

Bài đăng Homestay:

```mermaid
flowchart TD
  A[Chủ nhà tạo bài đăng] --> B[PENDING]
  B --> C[Quản lý xem xét]
  C -->|Duyệt| D[APPROVED - hiển thị tìm kiếm]
  C -->|Yêu cầu chỉnh sửa + lý do| E[NEEDS_REVISION]
  E --> F[Chủ nhà cập nhật]
  F --> B
```
