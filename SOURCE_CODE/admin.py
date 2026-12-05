import streamlit as st
import os
from database import get_items, update_item_status


def show_admin_page():

    st.title("🛡️ Admin Dashboard")
    st.write("Quản lý và kiểm duyệt bài đăng")

    # Lấy các bài đăng đang chờ duyệt
    pending_items = get_items(status="pending")

    st.subheader(f"Bài đăng đang chờ duyệt: {len(pending_items)}")

    if not pending_items:
        st.success("Không có bài đăng nào đang chờ duyệt.")
        return

    for item in pending_items:

        item_id = item[0]
        item_type = item[1]
        item_name = item[2]
        description = item[3]
        location = item[4]
        item_date = item[5]
        contact = item[6]
        image_path = item[7]
        school = item[9]

        with st.expander(f"{item_name} - ID: {item_id}"):

            st.write("**Loại bài đăng:**", item_type)
            st.write("**Mô tả:**", description)
            st.write("**Địa điểm:**", location)
            st.write("**Ngày:**", item_date)
            st.write("**Liên hệ:**", contact)
            st.write("**Trường:**", school)

            if image_path and image_path != "None":
                if os.path.exists(image_path):
                    st.image(image_path, width=250)

            col1, col2 = st.columns(2)

            with col1:
                if st.button("✅ Duyệt bài", key=f"approve_{item_id}"):
                    update_item_status(item_id, "approved")
                    st.success("Đã duyệt bài!")
                    st.rerun()

            with col2:
                if st.button("❌ Từ chối", key=f"reject_{item_id}"):
                    update_item_status(
                        item_id,
                        "rejected",
                        "Bài đăng không đáp ứng quy định."
                    )
                    st.warning("Đã từ chối bài!")
                    st.rerun()
