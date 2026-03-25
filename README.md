# ASN Scanner iOS-style App

## Chức năng chính
- Upload nhiều PDF Delivery Note
- Parse dữ liệu thành bảng review/edit
- Chỉnh sửa trực tiếp trước khi export
- Packing Master lưu riêng, không cần import mỗi lần
- Packing đơn theo: `Item | Rev | Qty`
- Packing mã đôi theo: `Item A | Rev A | Item B | Rev B | Qty`
- Xuất 1 file Excel cho tất cả đơn
- Tên file lấy theo ETA sớm nhất: `ASN_YYYY-MM-DD.xlsx`

## Chạy local
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Triển khai để dùng trên iPhone
- Deploy folder này lên Streamlit Cloud hoặc server nội bộ
- Mở bằng Safari trên iPhone

## Packing Master
### Single Packing import
Cột cần có:
- `Item`
- `Rev`
- `Qty`

### Pair Packing import
Cột cần có:
- `Item A`
- `Rev A`
- `Item B`
- `Rev B`
- `Qty`

## Rule chính
- GP được nhận diện từ `Line No` bắt đầu bằng `GP` / `GP JOB`
- HEADER: mỗi ASN chỉ 1 dòng
- LINES: gộp theo `ASN No + Item No + Rev`
- Các cột `PO / SO / Invoice / Line No` được nối unique
- Sau khi gộp mới tính packing/cartons
- Pair logic:
  - `(Qty A + Qty B) / 2` để ra số bộ
  - chia theo `Qty` trong Pair Master để ra thùng chẵn
  - nếu còn lẻ, cả 2 mã vẫn chung 1 thùng
- Nếu chưa có packing thì `Note = No Packing`

## Icon app
- App đã được gắn icon tùy chỉnh: `app_icon.png`
- Streamlit dùng icon này cho tab trình duyệt và header của app.

- Sheet LINES summary `CPT / OP / GP` được tính bằng cách cộng `Total Cartons` theo `Line No`: `C2 -> CPT`, `C1 -> OP`, `GP JOB / GP -> GP`
