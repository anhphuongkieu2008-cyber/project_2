"""Trang quản trị bài đăng LOSTMATCH AI."""

from pathlib import Path

import streamlit as st

from database import (
    SCHOOLS,
    delete_item,
    dismiss_reports,
    get_items,
    get_reported_items,
    get_reports,
    update_item_status,
)


def _remove_uploaded_image(image_path):
    """Chỉ xóa ảnh nằm trong thư mục images của ứng dụng."""
    if not image_path:
        return

    images_dir = (Path(__file__).resolve().parent / "images").resolve()
    candidate = Path(image_path)
    if not candidate.is_absolute():
        candidate = (Path.cwd() / candidate).resolve()
    else:
        candidate = candidate.resolve()

    try:
        candidate.relative_to(images_dir)
    except ValueError:
        # Không xóa file nằm ngoài thư mục ảnh của ứng dụng.
        return

    if candidate.is_file():
        candidate.unlink()


def _school_name(code):
    return SCHOOLS.get(code, code or "Chưa rõ")


def _show_reports(item_id):
    """Hiện danh sách báo cáo vi phạm của một bài đăng."""
    reports = get_reports(item_id)
    if reports:
        st.write("**Các báo cáo vi phạm:**")
        for reason, created_at in reports:
            st.write(f"- {created_at}: {reason or 'Không có lý do'}")


def show_admin_page():
    st.title("🛡️ Admin Dashboard")

    # Không dùng tài khoản/mật khẩu mặc định trong ứng dụng công khai.
    try:
        admin_username = st.secrets["ADMIN_USERNAME"]
        admin_password = st.secrets["ADMIN_PASSWORD"]
    except Exception:
        st.error(
            "Chưa cấu hình tài khoản Admin. "
            "Hãy thêm ADMIN_USERNAME và ADMIN_PASSWORD trong "
            "Streamlit Cloud → App settings → Secrets."
        )
        return

    if not st.session_state.get("admin_logged_in", False):
        st.subheader("Đăng nhập Admin")
        username = st.text_input("Tên đăng nhập", key="admin_username_input")
        password = st.text_input(
            "Mật khẩu", type="password", key="admin_password_input"
        )

        if st.button("Đăng nhập", key="admin_login"):
            if username == admin_username and password == admin_password:
                st.session_state["admin_logged_in"] = True
                st.success("Đăng nhập thành công!")
                st.rerun()
            else:
                st.error("Tên đăng nhập hoặc mật khẩu không đúng.")
        return

    col1, col2 = st.columns([3, 1])
    with col1:
        st.write("Quản lý, kiểm duyệt và xóa bài đăng.")
    with col2:
        if st.button("Đăng xuất", key="admin_logout"):
            st.session_state["admin_logged_in"] = False
            st.rerun()

    # ------------------------------------------------------------
    # Khu vực kiểm duyệt bài đang chờ (spam / bị báo cáo nhiều lần).
    # ------------------------------------------------------------
    pending_items = get_items(status="pending")
    st.subheader(f"Bài đăng đang chờ duyệt: {len(pending_items)}")

    if not pending_items:
        st.success("Không có bài đăng nào đang chờ duyệt.")

    for item in pending_items:
        item_id = item[0]
        report_count = item[12] or 0
        title = f"{item[2]} — ID: {item_id}"
        if report_count:
            title += f" — 🚩 {report_count} báo cáo"

        with st.expander(title):
            st.write("**Loại bài đăng:**", item[1])
            st.write("**Mô tả:**", item[3])
            st.write("**Địa điểm:**", item[4])
            st.write("**Ngày:**", item[5])
            st.write("**Liên hệ:**", item[6])
            st.write("**Trường:**", _school_name(item[9]))
            if item[11]:
                st.warning(f"Lý do chờ duyệt: {item[11]}")
            _show_reports(item_id)

            image_path = item[7]
            if image_path:
                image_file = Path(image_path)
                if not image_file.is_absolute():
                    image_file = Path.cwd() / image_file
                if image_file.is_file():
                    st.image(str(image_file), width=250)

            approve_col, reject_col = st.columns(2)
            with approve_col:
                if st.button("✅ Duyệt bài", key=f"approve_{item_id}"):
                    # Duyệt bài và xóa luôn các báo cáo cũ của bài này.
                    dismiss_reports(item_id)
                    st.success("Đã duyệt bài!")
                    st.rerun()
            with reject_col:
                if st.button("❌ Từ chối", key=f"reject_{item_id}"):
                    update_item_status(
                        item_id,
                        "rejected",
                        "Bài đăng không đáp ứng quy định."
                    )
                    st.warning("Đã từ chối bài!")
                    st.rerun()

    # ------------------------------------------------------------
    # Khu vực bài bị báo cáo nhưng chưa bị ẩn (chưa đủ số lần báo cáo).
    # ------------------------------------------------------------
    st.divider()
    reported_items = get_reported_items(status="approved")
    st.subheader(f"Bài bị báo cáo vi phạm (đang hiển thị): {len(reported_items)}")

    if not reported_items:
        st.success("Không có bài đăng nào bị báo cáo.")

    for item in reported_items:
        item_id = item[0]
        with st.expander(f"{item[2]} — ID: {item_id} — 🚩 {item[12]} báo cáo"):
            st.write("**Loại bài đăng:**", item[1])
            st.write("**Mô tả:**", item[3])
            st.write("**Địa điểm:**", item[4])
            st.write("**Liên hệ:**", item[6])
            st.write("**Trường:**", _school_name(item[9]))
            _show_reports(item_id)

            keep_col, remove_col = st.columns(2)
            with keep_col:
                if st.button("✅ Bỏ qua báo cáo", key=f"dismiss_{item_id}"):
                    dismiss_reports(item_id)
                    st.success("Đã bỏ qua báo cáo, bài vẫn hiển thị.")
                    st.rerun()
            with remove_col:
                if st.button("❌ Từ chối bài", key=f"reject_reported_{item_id}"):
                    update_item_status(
                        item_id,
                        "rejected",
                        "Bài đăng bị báo cáo vi phạm."
                    )
                    st.warning("Đã từ chối bài!")
                    st.rerun()

    # ------------------------------------------------------------
    # Khu vực quản lý tất cả bài đăng, bao gồm đã duyệt và bị từ chối.
    # ------------------------------------------------------------
    st.divider()
    all_items = get_items(status=None)
    st.subheader(f"Quản lý tất cả bài đăng: {len(all_items)}")
    st.caption(
        "Chỉ Admin đã đăng nhập mới có thể xóa. "
        "Hãy kiểm tra ID và nội dung trước khi xác nhận."
    )

    if not all_items:
        st.info("Chưa có bài đăng nào.")
        return

    status_labels = {
        "pending": "Đang chờ duyệt",
        "approved": "Đã duyệt",
        "rejected": "Đã từ chối",
    }

    for item in all_items:
        item_id = item[0]
        status = item[10] if len(item) > 10 else "unknown"
        label = status_labels.get(status, status)

        with st.expander(f"{item[2]} — ID: {item_id} — {label}"):
            st.write("**Loại bài đăng:**", item[1])
            st.write("**Mô tả:**", item[3])
            st.write("**Địa điểm:**", item[4])
            st.write("**Ngày:**", item[5])
            st.write("**Liên hệ:**", item[6])
            st.write("**Trường:**", _school_name(item[9]))

            confirm = st.checkbox(
                f"Tôi xác nhận muốn xóa bài đăng ID {item_id}",
                key=f"confirm_delete_{item_id}"
            )
            if st.button(
                "🗑️ Xóa bài đăng",
                key=f"delete_item_{item_id}",
                type="secondary",
                disabled=not confirm
            ):
                try:
                    deleted = delete_item(item_id)
                    if deleted:
                        try:
                            _remove_uploaded_image(item[7])
                        except OSError:
                            st.warning(
                                "Bài đăng đã xóa nhưng ảnh cũ không thể "
                                "xóa khỏi thư mục lưu trữ."
                            )
                        st.success(f"Đã xóa bài đăng ID {item_id}.")
                        st.rerun()
                    else:
                        st.error("Không tìm thấy bài đăng này.")
                except Exception as error:
                    st.error(f"Không thể xóa bài đăng: {error}")
