import streamlit as st
import os
import hashlib
import secrets
from datetime import datetime, date

from database import (create_table, add_item, get_items, search_items,
                      get_item_by_id, verify_item_owner,
                      update_item_by_owner, delete_item_by_owner,update_item_status_by_owner,
                      report_item, count_recent_posts, SCHOOLS)
from image_upload import save_uploaded_image
from ai_model import get_image_embedding
from matching import find_matches
from admin import show_admin_page
from moderation import check_text

# ==============================
# 1. CONFIGURATION
# ==============================

st.set_page_config(
    page_title="LOSTMATCH AI",
    page_icon="🔍",
    layout="wide"
)

# Chống spam: một người đăng quá số bài này trong khoảng thời gian này
# thì bài mới phải chờ Admin duyệt.
SPAM_MAX_POSTS = 3
SPAM_WINDOW_MINUTES = 10

REPORT_REASONS = [
    "Spam / quảng cáo",
    "Lừa đảo",
    "Thông tin sai sự thật",
    "Nội dung không phù hợp",
    "Lý do khác",
]

ALL_SCHOOLS = "ALL"
SCHOOL_CODES = list(SCHOOLS.keys())

# ==============================
# 2. DATABASE
# ==============================

os.makedirs("images", exist_ok=True)

# Khởi tạo bảng bằng module database.py
create_table()


@st.cache_data(show_spinner=False)
def _cached_image_embedding(image_path, modified_at):
    """Tạo embedding ảnh một lần và dùng lại trong phiên Streamlit."""
    return get_image_embedding(image_path)


def _to_matching_post(item):
    """Chuyển một dòng SQLite thành cấu trúc mà matching.py sử dụng."""
    image_embedding = None
    image_path = item[7]

    if image_path and os.path.exists(image_path):
        image_embedding = _cached_image_embedding(
            image_path,
            os.path.getmtime(image_path)
        )

    return {
        "id": item[0],
        "type": "lost" if item[1] == "Mất đồ" else "found",
        "name": item[2],
        "description": item[3],
        "location": item[4],
        "time": item[5],
        "image_embedding": image_embedding,
    }


# ==============================
# 3. SAVE ITEM
# ==============================


def save_item(item_type, item_name, description,
              location, item_date, contact,
              uploaded_file, school=""):

    # Kiểm tra nội dung trước khi lưu
    moderation_result = check_text(
        item_name,
        description
    )

    status = moderation_result["status"]
    moderation_reason = moderation_result["reason"]

    # Chống spam: đăng quá nhiều bài trong thời gian ngắn thì chờ Admin duyệt
    if status == "approved" and count_recent_posts(
        contact, SPAM_WINDOW_MINUTES
    ) >= SPAM_MAX_POSTS:
        status = "pending"
        moderation_reason = (
            "Đăng nhiều bài trong thời gian ngắn, chờ Admin kiểm tra."
        )

    image_path = ""
    management_code = secrets.token_urlsafe(18)
    owner_token_hash = hashlib.sha256(management_code.encode("utf-8")).hexdigest()

    if uploaded_file is not None:
        image_info = save_uploaded_image(
            uploaded_file,
            upload_dir="images"
        )
        image_path = image_info["image_path"]

    try:
        item_id = add_item(
            item_type,
            item_name,
            description,
            location,
            item_date,
            contact,
            image_path,
            school,
            status,
            moderation_reason,
            owner_token_hash
        )
        return {
            "id": item_id,
            "status": status,
            "reason": moderation_reason,
            "management_code": management_code
        }

    except Exception:
        if image_path and os.path.exists(image_path):
            os.remove(image_path)
        raise

# ==============================
# 5. CUSTOM CSS
# ==============================

st.markdown("""
<style>
.main {
    background-color: #F7F9FC;
}

.title {
    font-size: 38px;
    font-weight: bold;
    color: #234E70;
}

.subtitle {
    color: #64748B;
    font-size: 17px;
}

div.stButton > button {
    background-color: #234E70;
    color: white;
    border-radius: 8px;
    border: none;
    padding: 10px 20px;
}

div.stButton > button:hover {
    background-color: #3675A5;
    color: white;
}
</style>
""", unsafe_allow_html=True)


# ==============================
# 6. SIDEBAR MENU
# ==============================


st.sidebar.title("🔍 LOSTMATCH AI")
st.sidebar.caption("Campus Lost & Found System")

# Chọn khu vực trường: các tin được phân loại theo trường
st.sidebar.subheader("🏫 Khu vực trường")


def _school_label(code):
    if code == ALL_SCHOOLS:
        return "Tất cả các trường"
    return SCHOOLS.get(code, code)


selected_school = st.sidebar.selectbox(
    "Xem tin theo trường:",
    [ALL_SCHOOLS] + SCHOOL_CODES,
    format_func=_school_label,
    key="selected_school"
)

# None = không lọc theo trường
school_filter = None if selected_school == ALL_SCHOOLS else selected_school


def _school_default_index():
    """Form đăng tin mặc định chọn đúng trường đang xem ở sidebar."""
    return SCHOOL_CODES.index(school_filter) if school_filter in SCHOOLS else 0


st.sidebar.divider()


def _set_page(target):
    """Update the sidebar radio selection before Streamlit reruns the app."""
    st.session_state["page"] = target


page = st.sidebar.radio(
    "MENU",
    [
        "Trang chủ",
        "Tìm đồ thất lạc",
        "Báo mất đồ",
        "Báo nhặt được",
        "AI Matching",
        "Admin",
        "Quản lý bài đăng của tôi"
    ],
    key="page"
)

st.sidebar.divider()
st.sidebar.info(
    "Hệ thống hỗ trợ sinh viên "
    "tìm kiếm và kết nối đồ vật thất lạc "
    "trong phạm vi trường học."
)
# ==============================
# 7. HOME PAGE
# ==============================

if page == "Trang chủ":

    st.markdown(
        '<p class="title">LOSTMATCH AI</p>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<p class="subtitle">Tìm lại đồ thất lạc dễ dàng hơn '
        'nhờ trí tuệ nhân tạo.</p>',
        unsafe_allow_html=True
    )

    st.divider()

    st.subheader("Chào mừng đến với LOSTMATCH AI!")

    st.write("""
    LOSTMATCH AI là ứng dụng hỗ trợ sinh viên tìm kiếm
    đồ vật bị thất lạc trong phạm vi trường học.

    Hệ thống giúp kết nối người mất đồ với người nhặt được
    thông qua thông tin mô tả, hình ảnh và công nghệ AI.
    """)

    col1, col2 = st.columns(2)

    with col1:
        st.info("### 🔎 Bạn bị mất đồ?")
        st.write("Đăng thông tin món đồ bạn đang tìm kiếm.")
        st.button(
            "Báo mất đồ",
            key="home_lost",
            on_click=_set_page,
            args=("Báo mất đồ",)
        )

    with col2:
        st.success("### 📦 Bạn nhặt được đồ?")
        st.write("Đăng tin để giúp chủ nhân tìm lại đồ vật.")
        st.button(
            "Báo nhặt được",
            key="home_found",
            on_click=_set_page,
            args=("Báo nhặt được",)
        )

    st.divider()

    st.caption(f"Khu vực đang xem: {_school_label(selected_school)}")

    all_items = get_items(school=school_filter)

    lost_count = sum(1 for item in all_items if item[1] == "Mất đồ")
    found_count = sum(1 for item in all_items if item[1] == "Nhặt được")

    col1, col2, col3 = st.columns(3)

    col1.metric("Tổng tin đăng", len(all_items))
    col2.metric("Tin báo mất", lost_count)
    col3.metric("Tin nhặt được", found_count)


# ==============================
# 8. LOST ITEM FORM
# ==============================

elif page == "Báo mất đồ":

    st.title("📝 Báo mất đồ")
    st.write("Điền thông tin bên dưới để đăng tin tìm đồ thất lạc.")

    with st.form("lost_form"):
        school = st.selectbox(
            "Trường học *",
            SCHOOL_CODES,
            index=_school_default_index(),
            format_func=_school_label,
            key="lost_school"
        )
        item_name = st.text_input("Tên đồ vật *")
        description = st.text_area(
            "Mô tả đặc điểm đồ vật *",
            placeholder="Ví dụ: Bình nước màu trắng, có hình dán..."
        )
        location = st.text_input(
            "Địa điểm bị mất *",
            placeholder="Ví dụ: Thư viện, phòng học A..."
        )
        item_date = st.date_input(
            "Ngày bị mất",
            value=date.today(),
            max_value=date.today()
        )
        contact = st.text_input(
            "Thông tin liên hệ *",
            placeholder="Email hoặc số điện thoại"
        )
        uploaded_file = st.file_uploader(
            "Tải ảnh đồ vật",
            type=["png", "jpg", "jpeg", "webp"],
            key="lost_image"
        )
        submitted = st.form_submit_button("Đăng tin mất đồ")

    if submitted:
        if not all([item_name.strip(), description.strip(), location.strip(), contact.strip()]):
            st.error("Vui lòng điền đầy đủ các thông tin bắt buộc!")
        else:
            try:
                result = save_item(
                    "Mất đồ",
                    item_name,
                    description,
                    location,
                    item_date,
                    contact,
                    uploaded_file,
                    school
                )
                st.success("Đã gửi tin đăng thành công! Mã bài đăng: " + str(result["id"]))
                st.warning("Hãy lưu mã quản lý dưới đây. Mã chỉ hiển thị một lần; người có mã này có thể sửa hoặc xóa bài đăng.")
                st.code(result["management_code"])
                if result["status"] == "pending":
                    st.info("Tin đăng đang chờ Admin kiểm duyệt.")
                else:
                    st.success("Tin đăng đã được duyệt và hiển thị.")
            except Exception as error:
                st.error(f"Không thể đăng tin: {error}")


# ==============================
# 9. FOUND ITEM FORM
# ==============================

elif page == "Báo nhặt được":

    st.title("📦 Báo nhặt được đồ")
    st.write("Hãy chia sẻ thông tin món đồ bạn đã nhặt được.")

    with st.form("found_form"):
        school = st.selectbox(
            "Trường học *",
            SCHOOL_CODES,
            index=_school_default_index(),
            format_func=_school_label,
            key="found_school"
        )
        item_name = st.text_input("Tên đồ vật *")
        description = st.text_area(
            "Mô tả đặc điểm đồ vật *",
            placeholder="Ví dụ: Ví màu đen, có khóa kéo..."
        )
        location = st.text_input(
            "Địa điểm nhặt được *",
            placeholder="Ví dụ: Căn tin, sân trường..."
        )
        item_date = st.date_input(
            "Ngày nhặt được",
            value=date.today(),
            max_value=date.today()
        )
        contact = st.text_input(
            "Thông tin liên hệ *",
            placeholder="Email hoặc số điện thoại"
        )
        uploaded_file = st.file_uploader(
            "Tải ảnh đồ vật",
            type=["png", "jpg", "jpeg", "webp"],
            key="found_image"
        )
        submitted = st.form_submit_button("Đăng tin nhặt được")

    if submitted:
        if not all([item_name.strip(), description.strip(), location.strip(), contact.strip()]):
            st.error("Vui lòng điền đầy đủ các thông tin bắt buộc!")
        else:
            try:
                result = save_item(
                    "Nhặt được",
                    item_name,
                    description,
                    location,
                    item_date,
                    contact,
                    uploaded_file,
                    school
                )
                st.success("Đã gửi tin đăng thành công! Mã bài đăng: " + str(result["id"]))
                st.warning("Hãy lưu mã quản lý dưới đây. Mã chỉ hiển thị một lần; người có mã này có thể sửa hoặc xóa bài đăng.")
                st.code(result["management_code"])
                if result["status"] == "pending":
                    st.info("Tin đăng đang chờ Admin kiểm duyệt.")
                else:
                    st.success("Tin đăng đã được duyệt và hiển thị.")
            except Exception as error:
                st.error(f"Không thể đăng tin: {error}")


# ==============================
# 10. SEARCH LOST ITEMS
# ==============================

elif page == "Tìm đồ thất lạc":

    st.title("🔎 Danh sách đồ thất lạc")
    st.caption(f"Khu vực đang xem: {_school_label(selected_school)} "
               "(đổi ở menu bên trái)")

    search = st.text_input(
        "Tìm kiếm đồ vật",
        placeholder="Nhập tên đồ vật cần tìm..."
    )

    filter_type = st.selectbox(
        "Loại tin đăng",
        ["Tất cả", "Mất đồ", "Nhặt được"]
    )

    # Dùng search_items() từ database.py: tìm tiếng Việt + lọc theo trường
    item_type = None if filter_type == "Tất cả" else filter_type
    items = search_items(search, item_type, school_filter)

    if not items:
        st.warning("Chưa tìm thấy tin đăng phù hợp.")

    else:
        for item in items:

            with st.container(border=True):

                col1, col2 = st.columns([1, 2])

                with col1:
                    if item[7] and os.path.exists(item[7]):
                        st.image(item[7], use_container_width=True)
                    else:
                        st.write("📷 Chưa có hình ảnh")

                with col2:
                    st.subheader(item[2])

                    if item[1] == "Mất đồ":
                        st.error("🔴 Báo mất đồ")
                    else:
                        st.success("🟢 Nhặt được")

                    st.write("**Trường:**", _school_label(item[9]) if item[9] else "Chưa rõ")
                    st.write("**Mô tả:**", item[3])
                    st.write("**Địa điểm:**", item[4])
                    st.write("**Ngày:**", item[5])
                    st.write("**Liên hệ:**", item[6])
                    st.write("**Tình trạng:**", item[14] or "Chưa tìm thấy")

                    # Báo cáo vi phạm
                    with st.expander("🚩 Báo cáo vi phạm"):
                        report_reason = st.selectbox(
                            "Lý do báo cáo",
                            REPORT_REASONS,
                            key=f"report_reason_{item[0]}"
                        )
                        report_detail = st.text_input(
                            "Chi tiết thêm (không bắt buộc)",
                            key=f"report_detail_{item[0]}"
                        )
                        if st.button("Gửi báo cáo", key=f"report_btn_{item[0]}"):
                            reported_ids = st.session_state.setdefault(
                                "reported_ids", set()
                            )
                            if item[0] in reported_ids:
                                st.info("Bạn đã báo cáo bài đăng này rồi.")
                            else:
                                reason_text = report_reason
                                if report_detail.strip():
                                    reason_text += f": {report_detail.strip()}"
                                report_result = report_item(item[0], reason_text)
                                reported_ids.add(item[0])
                                if report_result is None:
                                    st.error("Không tìm thấy bài đăng này.")
                                elif report_result["hidden"]:
                                    st.success(
                                        "Cảm ơn bạn! Bài đăng đã bị ẩn để "
                                        "Admin kiểm tra."
                                    )
                                else:
                                    st.success(
                                        "Cảm ơn bạn! Báo cáo đã được gửi tới Admin."
                                    )



# ==============================
# 10. MANAGE OWN POSTS
# ==============================

elif page == "Quản lý bài đăng của tôi":
    st.title("📝 Quản lý bài đăng của tôi")
    st.write("Nhập ID bài đăng và mã quản lý đã được cấp khi đăng tin.")

    with st.form("load_owned_post"):
        post_id_input = st.number_input("ID bài đăng", min_value=1, step=1)
        owner_code_input = st.text_input("Mã quản lý", type="password")
        load_post = st.form_submit_button("Tải bài đăng")

    if load_post:
        if verify_item_owner(int(post_id_input), owner_code_input):
            st.session_state["owned_post_id"] = int(post_id_input)
            st.session_state["owned_post_code"] = owner_code_input
            st.success("Đã xác minh quyền quản lý bài đăng.")
        else:
            st.error("ID hoặc mã quản lý không đúng. Bạn chỉ có thể quản lý bài đăng của mình.")

    owned_id = st.session_state.get("owned_post_id")
    owned_code = st.session_state.get("owned_post_code")

    if owned_id and owned_code and verify_item_owner(owned_id, owned_code):
        owned_item = get_item_by_id(owned_id)
        if owned_item:
            st.divider()
            st.subheader(f"Đang quản lý: {owned_item[2]} (ID: {owned_id})")
            status = st.selectbox(
                "Tình trạng tìm kiếm:",
                ["Chưa tìm thấy", "Đã tìm thấy"],
                index=0 if owned_item[14] == "Chưa tìm thấy" else 1
            )

            if st.button("Cập nhật tình trạng"):
                if update_item_status_by_owner(
                    owned_id, owned_code, status
                ):
                    st.success("Cập nhật thành công!")
                    st.rerun()
            with st.form("edit_owned_post"):
                edited_name = st.text_input("Tên đồ vật", value=owned_item[2])
                edited_description = st.text_area("Mô tả", value=owned_item[3])
                edited_location = st.text_input("Địa điểm", value=owned_item[4])
                try:
                    edited_date_default = date.fromisoformat(str(owned_item[5])[:10])
                except (TypeError, ValueError):
                    edited_date_default = date.today()
                edited_date = st.date_input("Ngày đăng/mất/nhặt", value=edited_date_default)
                edited_contact = st.text_input("Thông tin liên hệ", value=owned_item[6])
                save_changes = st.form_submit_button("Lưu chỉnh sửa")

            if save_changes:
                if not all([edited_name.strip(), edited_description.strip(),
                            edited_location.strip(), edited_contact.strip()]):
                    st.error("Vui lòng không để trống các trường bắt buộc.")
                elif update_item_by_owner(
                    owned_id, owned_code,
                    item_name=edited_name,
                    description=edited_description,
                    location=edited_location,
                    item_date=edited_date,
                    contact=edited_contact
                ):
                    st.success("Đã cập nhật bài đăng. Bài sẽ chuyển về trạng thái chờ Admin duyệt.")
                    st.rerun()
                else:
                    st.error("Không thể cập nhật bài đăng. Hãy xác minh lại mã quản lý.")

            st.divider()
            st.subheader("Xóa bài đăng")
            confirm_delete = st.checkbox(
                "Tôi xác nhận muốn xóa vĩnh viễn bài đăng này.",
                key=f"owner_confirm_delete_{owned_id}"
            )
            if st.button("🗑️ Xóa bài đăng của tôi", disabled=not confirm_delete,
                         key=f"owner_delete_{owned_id}"):
                image_path = owned_item[7]
                if delete_item_by_owner(owned_id, owned_code):
                    if image_path:
                        images_root = os.path.realpath("images")
                        candidate = os.path.realpath(image_path)
                        if os.path.commonpath([images_root, candidate]) == images_root and os.path.isfile(candidate):
                            try:
                                os.remove(candidate)
                            except OSError:
                                st.warning("Bài đã xóa nhưng ảnh lưu trữ chưa xóa được.")
                    st.session_state.pop("owned_post_id", None)
                    st.session_state.pop("owned_post_code", None)
                    st.success("Đã xóa bài đăng của bạn.")
                    st.rerun()
                else:
                    st.error("Không thể xóa bài đăng. Mã quản lý không hợp lệ.")


# ==============================
# 11. AI MATCHING PAGE
# ==============================

elif page == "AI Matching":

    st.title("🤖 AI MATCHING")

    st.write(
        "Chọn một tin báo mất hoặc báo nhặt được. "
        "Hệ thống sẽ tìm các tin thuộc nhóm đối lập có khả năng trùng khớp."
    )
    st.caption(f"Khu vực đang xem: {_school_label(selected_school)}")

    # Chỉ đối chiếu các tin trong cùng khu vực trường đang chọn
    all_items = get_items(school=school_filter)
    lost_items = [item for item in all_items if item[1] == "Mất đồ"]
    found_items = [item for item in all_items if item[1] == "Nhặt được"]

    if not lost_items or not found_items:
        st.info(
            "Cần có ít nhất một tin báo mất và một tin báo nhặt được "
            "thì hệ thống mới có thể tìm kết quả đối chiếu."
        )
    else:
        selectable_items = lost_items + found_items
        labels = {
            f"#{item[0]} · {item[2]} · {item[1]} · {item[5]}": item
            for item in selectable_items
        }

        selected_label = st.selectbox(
            "Chọn tin đăng cần tìm đối chiếu",
            list(labels.keys())
        )

        if st.button("🔍 Tìm tin có khả năng trùng khớp", key="run_ai_matching"):
            selected_item = labels[selected_label]
            opposite_items = (
                found_items if selected_item[1] == "Mất đồ" else lost_items
            )

            try:
                with st.spinner(
                    "Đang phân tích hình ảnh và so sánh thông tin..."
                ):
                    query_post = _to_matching_post(selected_item)
                    candidates = [
                        _to_matching_post(item)
                        for item in opposite_items
                    ]
                    matches = find_matches(query_post, candidates)

                if not matches:
                    st.warning(
                        "Chưa tìm thấy tin đăng đủ mức độ tương đồng. "
                        "Bạn có thể kiểm tra lại mô tả hoặc hình ảnh."
                    )
                else:
                    st.success(f"Tìm thấy {len(matches)} kết quả có khả năng phù hợp.")

                    for index, result in enumerate(matches, start=1):
                        matched_item = result["post"]
                        score_percent = round(result["score"] * 100)

                        with st.container(border=True):
                            st.subheader(f"{index}. {matched_item['name']}")
                            st.metric(
                                "Điểm tương đồng tham khảo",
                                f"{score_percent}%"
                            )
                            st.write(
                                "**Loại tin:**",
                                "Báo mất đồ" if matched_item["type"] == "lost"
                                else "Báo nhặt được"
                            )
                            st.write("**Mô tả:**", matched_item["description"])
                            st.write("**Địa điểm:**", matched_item["location"])
                            st.write("**Ngày:**", matched_item["time"])
                            st.write("**Lý do gợi ý:**", result["reason"])

                            matched_row = next(
                                item for item in opposite_items
                                if item[0] == matched_item["id"]
                            )
                            matched_image = matched_row[7]
                            if matched_image and os.path.exists(matched_image):
                                st.image(
                                    matched_image,
                                    caption="Ảnh trong tin đăng",
                                    width=220
                                )

                            st.caption(
                                "Điểm số chỉ là gợi ý tự động, "
                                "không xác nhận chắc chắn hai tin nói về cùng một món đồ."
                            )

            except Exception as error:
                st.error(f"Không thể thực hiện AI Matching: {error}")
elif page == "Admin":
    show_admin_page()


# 12. FOOTER
# ==============================

st.sidebar.divider()
st.sidebar.caption("© 2026 LOSTMATCH AI")
st.sidebar.caption("Developed by LOSTMATCH Team")
