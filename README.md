# Quản Lý Kho Dược Phẩm (Pharmaceutical Inventory Management System)

Bài tập lớn môn Lập trình với Python, Chủ đề 09, **Nhóm 09**, Học viện Công nghệ Bưu chính Viễn thông.

Đây là ứng dụng dòng lệnh (Console CLI) quản lý kho dược phẩm. Ứng dụng được viết theo lập trình hướng đối tượng (OOP) và kiến trúc phân lớp: Models → Services → UI. Chương trình chỉ dùng thư viện chuẩn của Python, không cần cài thêm gì.

## 1. Cách chạy

Yêu cầu Python 3.10 trở lên.

```bash
python main.py                 # Chạy chương trình. Lần chạy đầu tự tạo dữ liệu mẫu trong data/
python main.py --reset-data    # Tạo lại dữ liệu mẫu (nên chạy trước buổi demo)
python Nhom_9_Code.py          # Bản gộp một file theo yêu cầu nộp bài, chạy độc lập
python -m unittest discover -s tests -v   # Chạy 53 test case tự động
python tools/build_single_file.py         # Gộp lại Nhom_9_Code.py sau khi sửa code
```

Mẹo khi dùng:

- Ở bất kỳ ô nhập nào, gõ `q` để huỷ thao tác và quay về menu.
- `Ctrl+C` sẽ lưu dữ liệu rồi thoát an toàn.

Hạn dùng trong dữ liệu mẫu được tính **theo ngày chạy**. Vì vậy sau khi `--reset-data`, kho luôn có đủ các trường hợp để demo: thuốc hết hạn, thuốc cận date, thuốc tồn thấp, thuốc hết hàng.

## 2. Chức năng

| #   | Chức năng                    | Điểm nổi bật                                                                                                                                                                             |
| --- | ------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 1   | Thêm mới dược phẩm        | Chặn trùng mã, kiểm tra ngày `YYYY-MM-DD`, số lượng và giá > 0, không nhận thuốc đã hết hạn. Tự ghi giao dịch nhập                                                     |
| 2   | Cập nhật thông tin          | Enter để giữ nguyên trường cũ. Cập nhật **nguyên tử**: có một trường sai thì không trường nào bị đổi                                                            |
| 3   | Xoá thuốc                    | Hiện thông tin và xác nhận Y/N. Cảnh báo nếu còn tồn hoặc đã có giao dịch. Lịch sử giao dịch vẫn được giữ                                                             |
| 4   | Hiển thị danh sách          | Bảng căn cột, hỗ trợ tiếng Việt, phân trang, có màu theo mức rủi ro. Xử lý danh sách rỗng                                                                                    |
| 5   | Sắp xếp đa tiêu chí       | Theo hạn dùng, tồn kho, đơn giá, giá trị tồn, tên, mã; tăng hoặc giảm dần. Dùng Merge Sort tự cài đặt, ổn định                                                        |
| 6   | Tìm kiếm                     | Theo mã (chính xác), theo tên hoặc số lô (gần đúng, **không cần gõ dấu**)                                                                                                |
| 7   | Nghiệp vụ kho                | Nhập kho theo lô có nhà cung cấp. Xuất kho **chặn thuốc hết hạn**, **chặn xuất vượt tồn**, **thuốc kê đơn bắt buộc có mã đơn**. Tự ghi lịch sử |
| 8   | Lọc nâng cao                 | Theo trạng thái: hết hạn, cận date trong N ngày, còn hạn. Theo loại: kê đơn hoặc OTC                                                                                            |
| 9   | Thống kê và báo cáo       | Thuốc hết hạn, thuốc cận date 30 ngày, thuốc tồn thấp, giá trị kho theo nhóm ETC/OTC, giá trị đang nằm trong thuốc hết hạn                                                |
| 10  | Menu an toàn                  | Nhập sai thì được nhập lại, không crash. Có thể huỷ bằng `q`, lưu khi thoát                                                                                                  |
| MR1 | Nhà cung cấp và lưu JSON   | Tự nạp khi khởi động, tự lưu sau mỗi giao dịch. Ghi file an toàn (atomic). File JSON hỏng không làm crash chương trình                                                       |
| MR2 | Cảnh báo và xuất báo cáo | Gắn nhãn rủi ro cho từng lô (Hết hạn, Cận date, Hết hàng, Tồn thấp, Bình thường). Xuất báo cáo `.txt` và `.csv` (mở được bằng Excel)                             |

## 3. Thiết kế hướng đối tượng

- **Trừu tượng**: `Medicine(ABC)` khai báo các phương thức trừu tượng `get_medicine_type()`, `get_type_label()`, `requires_prescription()`, `get_extra_info()`.
- **Kế thừa**: `PrescriptionMedicine` và `OTCMedicine` kế thừa `Medicine`.
- **Đóng gói**: thuộc tính để ở dạng `_protected`, chỉ truy cập qua `@property` và setter có kiểm tra dữ liệu. Mã thuốc và giao dịch là chỉ đọc.
- **Đa hình**: phương thức `display_info()`, `to_dict()` và luật xuất kho (`requires_prescription()`) cho kết quả khác nhau tuỳ loại thuốc. Hàm `Medicine.from_dict()` là factory, dựng đúng lớp con khi đọc dữ liệu từ JSON.

## 4. Cấu trúc thư mục và phân công

```text
├── models/
│   ├── medicine.py             # [Đào Duy Tâm]    Medicine (ABC), PrescriptionMedicine, OTCMedicine
│   ├── supplier.py             # [Bùi Tuấn Hưng]  Supplier
│   └── transaction.py          # [Bùi Tuấn Hưng]  MedicineTransaction (bất biến)
├── services/
│   ├── storage_service.py      # [Bùi Tuấn Hưng]  Đọc / ghi JSON (Mở rộng 1)
│   ├── inventory_service.py    # [Hoàng Duy Giáp] CRUD, nhập kho theo lô, nhà cung cấp
│   │                           # [Đặng Duy Khánh] Xuất kho an toàn, lịch sử giao dịch
│   ├── search_sort_service.py  # [Bùi Đức Hùng]   Tìm kiếm, lọc, Merge Sort đa tiêu chí
│   └── statistic_service.py    # [Hồ Thế Tân]     Thống kê, phân loại rủi ro, xuất báo cáo (Mở rộng 2)
├── ui/
│   ├── console_view.py         # [Hồ Thế Tân]     Bảng, màu sắc, phân trang
│   └── menu_handler.py         # [Hồ Thế Tân]     Vòng lặp menu, nhập liệu an toàn
├── utils/
│   ├── validators.py           # [Hồ Thế Tân]     Kiểm tra dữ liệu dùng chung
│   ├── exceptions.py           #                  Ngoại lệ nghiệp vụ
│   └── sample_data.py          # [Đào Duy Tâm]    Bộ dữ liệu mẫu
├── data/                       # medicines.json, suppliers.json, transactions.json
├── tests/test_cases.py         # [Bùi Đức Hùng]   53 test case (TC01 đến TC53)
├── tools/build_single_file.py  # Gộp thành Nhom_9_Code.py
├── Nhom_9_Code.py              # File gộp để nộp bài (sinh tự động, không sửa tay)
└── main.py                     # Điểm khởi chạy
```

## 5. Quy trình làm việc với Git

1. Từ nhánh `develop`, tạo nhánh `feature/<tên-chức-năng>`.
2. Commit, sau đó mở Pull Request vào `develop`.
3. Trước khi tạo PR, chạy `python -m unittest discover -s tests` và `python tools/build_single_file.py`.

GitHub Actions sẽ tự chạy test trên Windows và Linux với Python 3.10 và 3.13.
