"""
Vòng lặp menu và xử lý tương tác người dùng (người phụ trách: Hồ Thế Tân).

Nguyên tắc chống crash:
- Mọi input đều được kiểm tra; nhập sai thì báo lỗi và cho nhập lại, không thoát chương trình.
- Ở bất kỳ ô nhập nào, gõ 'q' để huỷ thao tác và quay lại menu chính.
- Ký tự không đọc được (sai bảng mã) chỉ bị báo lỗi và yêu cầu nhập lại.
- Lỗi ngoài dự kiến cũng được bắt ở vòng lặp chính: báo lỗi, giữ chương trình chạy tiếp.
- Ctrl+C / Ctrl+D (Ctrl+Z trên Windows) -> lưu dữ liệu rồi thoát an toàn.
- Lỗi nghiệp vụ (PharmacyError) và lỗi dữ liệu (ValueError) được bắt ở từng chức năng.
"""

import os
from datetime import datetime

from models.medicine import NEAR_EXPIRY_DAYS, OTCMedicine, PrescriptionMedicine
from models.supplier import Supplier
from services.search_sort_service import SORT_CRITERIA, SearchSortService
from services.statistic_service import DEFAULT_LOW_STOCK, StatisticService
from ui.console_view import Color, ConsoleView
from utils.exceptions import PharmacyError
from utils.validators import (
    validate_date,
    validate_non_empty,
    validate_non_negative_int,
    validate_phone,
    validate_positive_float,
    validate_positive_int,
    validate_yes_no,
)

CANCEL_WORDS = ("q",)
CLEAR = object()


class CancelInput(Exception):
    """Người dùng gõ 'q' để huỷ thao tác hiện tại."""


class MenuHandler:

    def __init__(self, inventory, report_dir: str = "reports", input_func=input):
        self.inventory = inventory
        self.report_dir = report_dir
        self._input = input_func
        self.actions = {
            "1": self.add_medicine,
            "2": self.update_medicine,
            "3": self.delete_medicine,
            "4": self.list_medicines,
            "5": self.sort_medicines,
            "6": self.search_medicines,
            "7": self.import_stock,
            "8": self.export_stock,
            "9": self.show_statistics,
            "10": self.export_report,
            "11": self.manage_suppliers,
            "12": self.show_transactions,
        }

    # TIỆN ÍCH NHẬP LIỆU

    def read(self, prompt: str) -> str:
        while True:
            try:
                return self._input(prompt)
            except UnicodeDecodeError:
                ConsoleView.error("Dữ liệu nhập chứa ký tự không hợp lệ, vui lòng nhập lại.")

    def ask(self, prompt: str, validator=None, default=None, allow_empty: bool = False):

        hint = f" [{default}]" if default not in (None, "") else ""
        while True:
            raw = self.read(f"{prompt}{hint}: ").strip()
            if raw.lower() in CANCEL_WORDS:
                raise CancelInput()
            if raw == "":
                if default is not None:
                    return default
                if allow_empty:
                    return ""
            try:
                return validator(raw) if validator else validate_non_empty(raw, "Giá trị")
            except ValueError as e:
                ConsoleView.error(str(e))

    def ask_choice(self, prompt: str, options: dict, default: str = None) -> str:
  
        for key, label in options.items():
            print(f"   {key}. {label}")

        def check(value):
            if value not in options:
                raise ValueError(f"Vui lòng chọn một trong: {', '.join(options)}")
            return value

        return self.ask(prompt, check, default=default)

    def confirm(self, prompt: str) -> bool:
        return self.ask(f"{prompt} (Y/N)", validate_yes_no)

    def ask_existing_medicine(self, prompt: str = "Nhập mã thuốc"):
        def check(value):
            medicine = self.inventory.find_by_id(value)
            if medicine is None:
                raise ValueError(f"Không tìm thấy thuốc có mã '{value.upper()}'.")
            return medicine
        return self.ask(prompt, check)

    def ask_supplier_id(self, prompt: str = "Mã nhà cung cấp (Enter để bỏ qua)", default=None,
                        allow_clear: bool = False):

        def check(value):
            if allow_clear and value == "-":
                return CLEAR
            supplier = self.inventory.find_supplier(value)
            if supplier is None:
                ids = ", ".join(s.supplier_id for s in self.inventory.suppliers) or "chưa có"
                raise ValueError(f"Không có nhà cung cấp '{value.upper()}'. Các mã hiện có: {ids}.")
            return supplier.supplier_id
        if allow_clear:
            value = self.ask(prompt, check, allow_empty=True)
            if value is CLEAR:
                return ""
            return None if value == "" else value
        return self.ask(prompt, check, default=default, allow_empty=True)

    def pause(self):
        self.read(Color.paint("\nNhấn Enter để quay lại menu...", Color.GRAY))

    def paginate(self, medicines: list, title: str = "", **risk_options):
        page = 1
        pages = ConsoleView.total_pages(len(medicines))
        while True:
            ConsoleView.display_medicines(medicines, page, title=title, **risk_options)
            if pages <= 1:
                return
            raw = self.read("[n] trang sau, [p] trang trước, [số] tới trang, Enter để thoát: ").strip().lower()
            if raw == "n" and page < pages:
                page += 1
            elif raw == "p" and page > 1:
                page -= 1
            elif raw.isascii() and raw.isdecimal() and 1 <= int(raw) <= pages:
                page = int(raw)
            elif raw in ("", *CANCEL_WORDS):
                return
            else:
                ConsoleView.warning("Lựa chọn trang không hợp lệ.")

    # VÒNG LẶP CHÍNH

    def run(self):
        while True:
            ConsoleView.show_menu()
            try:
                choice = self.read("Vui lòng nhập lựa chọn (0-12): ").strip()
            except (KeyboardInterrupt, EOFError):
                print()
                self.exit_program()
                return
            if choice == "0":
                self.exit_program()
                return
            action = self.actions.get(choice)
            if action is None:
                ConsoleView.error("Lựa chọn không hợp lệ, vui lòng chọn lại từ 0 đến 12!")
                continue
            try:
                action()
            except CancelInput:
                ConsoleView.warning("Đã huỷ thao tác, quay lại menu chính.")
            except (KeyboardInterrupt, EOFError):
                print()
                self.exit_program()
                return
            except (PharmacyError, ValueError) as e:
                ConsoleView.error(str(e))
            except OSError as e:
                ConsoleView.error(f"Lỗi đọc / ghi file: {e}. Thao tác đã được huỷ, dữ liệu giữ nguyên.")
            except Exception as e:
                ConsoleView.error(f"Lỗi ngoài dự kiến ({type(e).__name__}: {e}). Thao tác đã được huỷ.")

    def exit_program(self):
        try:
            self.inventory.save_data()
            ConsoleView.success("Đã lưu toàn bộ dữ liệu.")
        except OSError as e:
            ConsoleView.error(f"Không lưu được dữ liệu: {e}")
        print(">> Cảm ơn bạn đã sử dụng hệ thống. Tạm biệt!")

    # 1. THÊM MỚI

    def add_medicine(self):
        ConsoleView.title("1. THÊM MỚI DƯỢC PHẨM")
        ConsoleView.info("(Gõ q ở bất kỳ bước nào để huỷ)")
        kind = self.ask_choice("Chọn loại thuốc", {"1": "Thuốc kê đơn (ETC)", "2": "Thuốc không kê đơn (OTC)"})

        def new_id(value):
            value = validate_non_empty(value, "Mã thuốc").upper()
            if self.inventory.exists(value):
                raise ValueError(f"Mã thuốc '{value}' đã tồn tại, vui lòng nhập mã khác!")
            return value

        medicine_id = self.ask("Mã thuốc", new_id)
        old_history = self.inventory.count_transactions(medicine_id)
        if old_history:
            ConsoleView.warning(f"Mã {medicine_id} từng được dùng ({old_history} giao dịch cũ); "
                                f"lịch sử cũ sẽ hiển thị chung với thuốc mới.")
        name = self.ask("Tên thuốc", lambda v: validate_non_empty(v, "Tên thuốc"))
        batch = self.ask("Số lô", lambda v: validate_non_empty(v, "Số lô").upper())
        expiry = self.ask("Hạn sử dụng (YYYY-MM-DD)", validate_date)
        quantity = self.ask("Số lượng nhập", lambda v: validate_positive_int(v, "Số lượng"))
        price = self.ask("Đơn giá (VNĐ)", lambda v: validate_positive_float(v, "Đơn giá"))
        supplier_id = self.ask_supplier_id()

        if kind == "1":
            license_ = self.ask("Giấy phép / chuyên khoa bác sĩ kê đơn (Enter để bỏ qua)", allow_empty=True,
                                validator=str)
            medicine = PrescriptionMedicine(medicine_id, name, batch, expiry, quantity, price,
                                            doctor_license=license_, supplier_id=supplier_id)
        else:
            note = self.ask("Hướng dẫn sử dụng (Enter để bỏ qua)", allow_empty=True, validator=str)
            group = self.ask("Đối tượng sử dụng (Enter để bỏ qua)", allow_empty=True, validator=str)
            medicine = OTCMedicine(medicine_id, name, batch, expiry, quantity, price,
                                   usage_note=note, target_group=group, supplier_id=supplier_id)

        ConsoleView.display_medicine_detail(medicine)
        if self.confirm("Xác nhận thêm thuốc này vào kho?"):
            self.inventory.add_medicine(medicine)
            ConsoleView.success(f"Đã thêm thuốc {medicine.medicine_id} và ghi nhận giao dịch nhập kho.")
        else:
            ConsoleView.warning("Đã huỷ thêm mới.")
        self.pause()

    # 2. CẬP NHẬT

    FIELD_PROMPTS = {
        "medicine_name": ("Tên thuốc", lambda v: validate_non_empty(v, "Tên thuốc")),
        "expiry_date": ("Hạn sử dụng (YYYY-MM-DD)", validate_date),
        "unit_price": ("Đơn giá", lambda v: validate_positive_float(v, "Đơn giá")),
        "doctor_license": ("Giấy phép bác sĩ (gõ - để xoá)", str),
        "usage_note": ("Hướng dẫn sử dụng (gõ - để xoá)", str),
        "target_group": ("Đối tượng sử dụng (gõ - để xoá)", str),
    }

    OPTIONAL_FIELDS = ("doctor_license", "usage_note", "target_group")

    def update_medicine(self):
        ConsoleView.title("2. CẬP NHẬT THÔNG TIN DƯỢC PHẨM")
        medicine = self.ask_existing_medicine()
        ConsoleView.display_medicine_detail(medicine)
        ConsoleView.info("Nhập giá trị mới cho từng trường; nhấn Enter để GIỮ NGUYÊN. "
                         "(Số lượng và số lô chỉ thay đổi qua Nhập / Xuất kho)")
        changes = {}
        for field in self.inventory.updatable_fields(medicine):
            current = getattr(medicine, field)
            if field == "supplier_id":
                value = self.ask_supplier_id(f"Mã nhà cung cấp [{current or 'trống'}] (Enter giữ nguyên, - để xoá)",
                                             allow_clear=True)
                if value is None:       
                    continue
                if value != current:
                    changes[field] = value
                continue
            label, validator = self.FIELD_PROMPTS[field]
            optional = field in self.OPTIONAL_FIELDS
            shown = f"{current:,.0f}" if isinstance(current, float) else current
            raw = self.ask(f"{label} [{shown}]", allow_empty=True,
                           validator=(lambda v, f=validator, opt=optional: CLEAR if opt and v == "-" else f(v)))
            if raw == "":                
                continue
            value = "" if raw is CLEAR else raw
            if value != current:
                changes[field] = value
        if not changes:
            ConsoleView.warning("Không có thay đổi nào.")
            self.pause()
            return
        print("\nCác thay đổi:")
        for field, value in changes.items():
            print(f"  - {field}: {getattr(medicine, field)!r} -> {value!r}")
        if self.confirm("Xác nhận cập nhật?"):
            self.inventory.update_medicine(medicine.medicine_id, **changes)
            ConsoleView.success("Cập nhật thành công!")
            ConsoleView.display_medicine_detail(medicine)
        else:
            ConsoleView.warning("Đã huỷ cập nhật.")
        self.pause()

    # 3. XOÁ

    def delete_medicine(self):
        ConsoleView.title("3. XÓA DƯỢC PHẨM")
        medicine = self.ask_existing_medicine()
        ConsoleView.display_medicine_detail(medicine)
        if medicine.quantity > 0:
            ConsoleView.warning(f"Thuốc này vẫn còn {medicine.quantity} đơn vị trong kho!")
        history = self.inventory.count_transactions(medicine.medicine_id)
        if history:
            ConsoleView.warning(f"Thuốc có {history} giao dịch trong lịch sử; lịch sử vẫn được giữ lại sau khi xoá.")
        if self.confirm(f"Bạn chắc chắn muốn xoá thuốc {medicine.medicine_id}?"):
            self.inventory.delete_medicine(medicine.medicine_id)
            ConsoleView.success(f"Đã xoá thuốc {medicine.medicine_id}.")
        else:
            ConsoleView.warning("Đã huỷ xoá.")
        self.pause()

    # 4, 5, 6. HIỂN THỊ / SẮP XẾP / TÌM KIẾM

    def list_medicines(self):
        ConsoleView.title("4. DANH SÁCH DƯỢC PHẨM")
        self.paginate(self.inventory.medicines)
        self.pause()

    def sort_medicines(self):
        ConsoleView.title("5. SẮP XẾP DƯỢC PHẨM")
        keys = list(SORT_CRITERIA)
        options = {str(i): SearchSortService.criterion_label(k) for i, k in enumerate(keys, start=1)}
        criterion = keys[int(self.ask_choice("Chọn tiêu chí sắp xếp", options)) - 1]
        order = self.ask_choice("Chọn thứ tự", {"1": "Tăng dần", "2": "Giảm dần"}, default="1")
        result = SearchSortService.sort_medicines(self.inventory.medicines, criterion, reverse=(order == "2"))
        direction = "giảm dần" if order == "2" else "tăng dần"
        self.paginate(result, f"Kết quả sắp xếp theo {SearchSortService.criterion_label(criterion)} ({direction}):")
        self.pause()

    def search_medicines(self):
        ConsoleView.title("6. TÌM KIẾM & LỌC DƯỢC PHẨM")
        choice = self.ask_choice("Chọn cách tìm", {
            "1": "Theo mã thuốc (chính xác)",
            "2": "Theo tên thuốc (gần đúng, không cần dấu)",
            "3": "Theo số lô (gần đúng)",
            "4": "Tìm tổng hợp (mã / tên / số lô)",
            "5": "Lọc theo trạng thái hạn dùng",
            "6": "Lọc theo loại thuốc (Kê đơn / OTC)",
        })
        meds = self.inventory.medicines
        risk_options = {}
        if choice in ("1", "2", "3", "4"):
            keyword = self.ask("Nhập từ khoá")
            func = {"1": SearchSortService.search_by_id, "2": SearchSortService.search_by_name,
                    "3": SearchSortService.search_by_batch, "4": SearchSortService.search}[choice]
            result = func(meds, keyword)
            title = f"Kết quả tìm '{keyword}': {len(result)} thuốc"
        elif choice == "5":
            status = self.ask_choice("Trạng thái", {"1": "Đã hết hạn", "2": "Cận date",
                                                    "3": "Còn hạn (an toàn)", "4": "Chưa hết hạn (gồm cận date)"})
            days = NEAR_EXPIRY_DAYS
            if status in ("2", "3"):
                days = self.ask("Số ngày cảnh báo cận date", lambda v: validate_positive_int(v, "Số ngày"),
                                default=NEAR_EXPIRY_DAYS)
            key = {"1": "expired", "2": "near_expiry", "3": "valid", "4": "not_expired"}[status]
            result = SearchSortService.filter_by_status(meds, key, days)
            title = f"Kết quả lọc: {len(result)} thuốc"
            risk_options = {"days": days}
        else:
            kind = self.ask_choice("Loại thuốc", {"1": "Kê đơn (ETC)", "2": "Không kê đơn (OTC)"})
            result = SearchSortService.filter_by_type(meds, "Prescription" if kind == "1" else "OTC")
            title = f"Kết quả lọc: {len(result)} thuốc"
        if not result:
            ConsoleView.warning("Không tìm thấy dược phẩm nào phù hợp.")
        elif len(result) == 1:
            ConsoleView.display_medicine_detail(result[0])
        else:
            self.paginate(result, title, **risk_options)
        self.pause()

    # 7. NHẬP KHO

    def import_stock(self):
        ConsoleView.title("7. NHẬP KHO THEO LÔ")
        medicine = self.ask_existing_medicine()
        ConsoleView.display_medicine_detail(medicine)
        quantity = self.ask("Số lượng nhập", lambda v: validate_positive_int(v, "Số lượng nhập"))
        batch = self.ask("Số lô nhập", lambda v: validate_non_empty(v, "Số lô").upper(),
                         default=medicine.batch_number)
        expiry = ""
        if batch != medicine.batch_number:
            if medicine.quantity > 0:
                ConsoleView.warning(f"Lô hiện tại {medicine.batch_number} vẫn còn {medicine.quantity} đơn vị. "
                                    f"Lô mới cần được thêm thành mã thuốc riêng (chức năng 1).")
                self.pause()
                return
            expiry = self.ask("Hạn sử dụng của lô mới (YYYY-MM-DD)", validate_date)
        supplier_id = self.ask_supplier_id(default=medicine.supplier_id or None)
        note = self.ask("Ghi chú (Enter để bỏ qua)", allow_empty=True, validator=str)
        transaction = self.inventory.import_medicine(medicine.medicine_id, quantity, batch_number=batch,
                                                     supplier_id=supplier_id, expiry_date=expiry, note=note)
        ConsoleView.success(f"Nhập kho thành công! Mã giao dịch {transaction.transaction_id}. "
                            f"Tồn mới: {medicine.quantity}.")
        self.pause()

    # 8. XUẤT KHO AN TOÀN

    def export_stock(self):
        ConsoleView.title("8. XUẤT KHO AN TOÀN")
        medicine = self.ask_existing_medicine()
        ConsoleView.display_medicine_detail(medicine)
        if medicine.is_expired():
            # Báo chặn ngay, không bắt người dùng nhập tiếp các bước vô ích
            ConsoleView.error(f"CHẶN XUẤT: Thuốc đã hết hạn từ {medicine.expiry_date}. Khoá xuất kho!")
            self.pause()
            return
        if medicine.quantity == 0:
            ConsoleView.error("CHẶN XUẤT: Thuốc đã hết hàng trong kho.")
            self.pause()
            return
        if medicine.is_near_expiry():
            ConsoleView.warning(f"Lưu ý: thuốc chỉ còn {medicine.days_until_expiry()} ngày sử dụng.")
        prescription = ""
        if medicine.requires_prescription():
            prescription = self.ask("Thuốc kê đơn - nhập mã đơn thuốc",
                                    lambda v: validate_non_empty(v, "Mã đơn thuốc"))

        def check_quantity(value):
            qty = validate_positive_int(value, "Số lượng xuất")
            if qty > medicine.quantity:
                raise ValueError(f"CHẶN XUẤT: Số lượng xuất ({qty}) vượt quá tồn kho hiện tại ({medicine.quantity}).")
            return qty

        quantity = self.ask(f"Số lượng xuất (tồn hiện tại {medicine.quantity})", check_quantity)
        note = self.ask("Ghi chú / nơi nhận (Enter để bỏ qua)", allow_empty=True, validator=str)
        if not self.confirm(f"Xác nhận xuất {quantity} đơn vị {medicine.medicine_name}?"):
            ConsoleView.warning("Đã huỷ xuất kho.")
            self.pause()
            return
        transaction = self.inventory.export_medicine(medicine.medicine_id, quantity, prescription, note)
        ConsoleView.success(f"Xuất kho thành công! Mã giao dịch {transaction.transaction_id}. "
                            f"Tồn còn lại: {medicine.quantity}.")
        self.pause()

    # 9, 10. THỐNG KÊ & BÁO CÁO

    def show_statistics(self):
        ConsoleView.title("9. THỐNG KÊ & CẢNH BÁO")
        meds = self.inventory.medicines
        days = self.ask("Số ngày cảnh báo cận date", lambda v: validate_positive_int(v, "Số ngày"),
                        default=NEAR_EXPIRY_DAYS)
        threshold = self.ask("Ngưỡng tồn kho thấp", lambda v: validate_non_negative_int(v, "Ngưỡng"),
                             default=DEFAULT_LOW_STOCK)
        ConsoleView.display_statistics(StatisticService.calculate_total_value(meds),
                                       StatisticService.risk_summary(meds, days, threshold))
        options = {"page_size": len(meds) or 1, "days": days, "threshold": threshold}
        ConsoleView.display_medicines(StatisticService.get_expired_medicines(meds),
                                      title="3) Thuốc ĐÃ HẾT HẠN:", **options)
        ConsoleView.display_medicines(StatisticService.get_near_expiry_medicines(meds, days),
                                      title=f"4) Thuốc CẬN DATE (trong {days} ngày):", **options)
        ConsoleView.display_medicines(StatisticService.get_low_stock_medicines(meds, threshold),
                                      title=f"5) Thuốc TỒN KHO THẤP (dưới {threshold}):", **options)
        self.pause()

    def export_report(self):
        ConsoleView.title("10. XUẤT BÁO CÁO KIỂM KÊ")
        kind = self.ask_choice("Định dạng", {"1": "Văn bản (.txt)", "2": "Bảng tính (.csv)", "3": "Cả hai"},
                               default="3")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        base = os.path.join(self.report_dir, f"Bao_cao_kho_{stamp}")
        if kind in ("1", "3"):
            path = StatisticService.export_report_txt(self.inventory.medicines, base + ".txt")
            ConsoleView.success(f"Đã xuất báo cáo: {path}")
        if kind in ("2", "3"):
            path = StatisticService.export_report_csv(self.inventory.medicines, base + ".csv")
            ConsoleView.success(f"Đã xuất báo cáo: {path}")
        self.pause()

    # 11. NHÀ CUNG CẤP

    def manage_suppliers(self):
        ConsoleView.title("11. QUẢN LÝ NHÀ CUNG CẤP")
        ConsoleView.display_suppliers(self.inventory.suppliers)
        choice = self.ask_choice("Chọn thao tác", {"1": "Thêm nhà cung cấp", "2": "Xoá nhà cung cấp",
                                                    "3": "Quay lại"}, default="3")
        if choice == "1":
            def new_id(value):
                value = validate_non_empty(value, "Mã nhà cung cấp").upper()
                if self.inventory.find_supplier(value):
                    raise ValueError(f"Mã nhà cung cấp '{value}' đã tồn tại!")
                return value
            supplier = Supplier(self.ask("Mã nhà cung cấp", new_id),
                                self.ask("Tên nhà cung cấp", lambda v: validate_non_empty(v, "Tên nhà cung cấp")),
                                self.ask("Số điện thoại (Enter để bỏ qua)", validate_phone, allow_empty=True),
                                self.ask("Địa chỉ (Enter để bỏ qua)", str, allow_empty=True))
            self.inventory.add_supplier(supplier)
            ConsoleView.success(f"Đã thêm nhà cung cấp {supplier.supplier_id}.")
        elif choice == "2":
            supplier_id = self.ask("Mã nhà cung cấp cần xoá")
            supplier = self.inventory.get_supplier(supplier_id)
            in_use = [m.medicine_id for m in self.inventory.medicines if m.supplier_id == supplier.supplier_id]
            if in_use:
                ConsoleView.error(f"Không thể xoá: nhà cung cấp đang gắn với thuốc {', '.join(in_use)}.")
            elif self.confirm(f"Xoá nhà cung cấp {supplier.supplier_name}?"):
                self.inventory.delete_supplier(supplier.supplier_id)
                ConsoleView.success("Đã xoá nhà cung cấp.")
        else:
            return
        self.pause()

    # 12. LỊCH SỬ GIAO DỊCH

    def show_transactions(self):
        ConsoleView.title("12. LỊCH SỬ GIAO DỊCH")
        medicine_id = self.ask("Mã thuốc (Enter = tất cả)", str, allow_empty=True)
        kind = self.ask_choice("Loại giao dịch", {"1": "Tất cả", "2": "Chỉ NHẬP", "3": "Chỉ XUẤT"}, default="1")
        ttype = {"1": "", "2": "IMPORT", "3": "EXPORT"}[kind]
        ConsoleView.display_transactions(self.inventory.get_transactions(medicine_id, ttype))
        self.pause()
