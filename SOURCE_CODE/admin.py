"""Trang quản trị bài đăng LOSTMATCH AI."""

from pathlib import Path

import streamlit as st

from database import delete_item, get_items, update_item_status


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

    # Khu vực kiểm duyệt bài đang chờ.
    pending_items = get_items(status="pending")
    st.subheader(f"Bài đăng đang chờ duyệt: {len(pending_items)}")

    if not pending_items:
        st.success("Không có bài đăng nào đang chờ duyệt.")

    for item in pending_items:
        item_id = item[0]
        with st.expander(f"{item[2]} — ID: {item_id}"):
            st.write("**Loại bài đăng:**", item[1])
            st.write("**Mô tả:**", item[3])
            st.write("**Địa điểm:**", item[4])
            st.write("**Ngày:**", item[5])
            st.write("**Liên hệ:**", item[6])
            st.write("**Trường:**", item[9])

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
                    update_item_status(item_id, "approved")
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

    # Khu vực quản lý tất cả bài đăng, bao gồm đã duyệt và bị từ chối.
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
            st.write("**Trường:**", item[9])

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
