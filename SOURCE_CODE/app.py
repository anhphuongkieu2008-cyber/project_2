
import streamlit as st
import sqlite3
import os
from datetime import datetime, date

# ==============================
# 1. CONFIGURATION
# ==============================

st.set_page_config(
    page_title="LOSTMATCH AI",
    page_icon="🔍",
    layout="wide"
)

# ==============================
# 2. DATABASE
# ==============================

os.makedirs("images", exist_ok=True)

def connect_db():
    return sqlite3.connect("lostmatch.db")

def create_table():
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            item_type TEXT,
            item_name TEXT,
            description TEXT,
            location TEXT,
            item_date TEXT,
            contact TEXT,
            image_path TEXT,
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()

create_table()


# ==============================
# 3. SAVE ITEM
# ==============================

def save_item(item_type, item_name, description,
              location, item_date, contact, uploaded_file):

    image_path = ""

    if uploaded_file is not None:
        filename = datetime.now().strftime("%Y%m%d%H%M%S%f")
        extension = os.path.splitext(uploaded_file.name)[1]

        image_path = f"images/{filename}{extension}"

        with open(image_path, "wb") as file:
            file.write(uploaded_file.getbuffer())

    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO items (
            item_type, item_name, description,
            location, item_date, contact,
            image_path, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        item_type,
        item_name,
        description,
        location,
        str(item_date),
        contact,
        image_path,
        datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    ))

    conn.commit()
    conn.close()


# ==============================
# 4. GET ITEMS
# ==============================

def get_items(item_type=None):
    conn = connect_db()
    cursor = conn.cursor()

    if item_type:
        cursor.execute("""
            SELECT * FROM items
            WHERE item_type = ?
            ORDER BY id DESC
        """, (item_type,))
    else:
        cursor.execute("""
            SELECT * FROM items
            ORDER BY id DESC
        """)

    items = cursor.fetchall()
    conn.close()

    return items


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

page = st.sidebar.radio(
    "MENU",
    [
        "Trang chủ",
        "Tìm đồ thất lạc",
        "Báo mất đồ",
        "Báo nhặt được",
        "AI Matching"
    ]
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
        if st.button("Báo mất đồ", key="home_lost"):
            st.session_state["page"] = "Báo mất đồ"
            st.rerun()

    with col2:
        st.success("### 📦 Bạn nhặt được đồ?")
        st.write("Đăng tin để giúp chủ nhân tìm lại đồ vật.")
        if st.button("Báo nhặt được", key="home_found"):
            st.session_state["page"] = "Báo nhặt được"
            st.rerun()

    st.divider()

    all_items = get_items()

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
            type=["png", "jpg", "jpeg"]
        )

        submitted = st.form_submit_button("Đăng tin mất đồ")

        if submitted:

            if not item_name or not description or not location or not contact:
                st.error("Vui lòng điền đầy đủ các thông tin bắt buộc!")

            else:
                save_item(
                    "Mất đồ",
                    item_name,
                    description,
                    location,
                    item_date,
                    contact,
                    uploaded_file
                )

                st.success("Đăng tin mất đồ thành công!")
                st.rerun()


# ==============================
# 9. FOUND ITEM FORM
# ==============================

elif page == "Báo nhặt được":

    st.title("📦 Báo nhặt được đồ")

    st.write("Hãy chia sẻ thông tin món đồ bạn đã nhặt được.")

    with st.form("found_form"):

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
            type=["png", "jpg", "jpeg"]
        )

        submitted = st.form_submit_button("Đăng tin nhặt được")

        if submitted:

            if not item_name or not description or not location or not contact:
                st.error("Vui lòng điền đầy đủ các thông tin bắt buộc!")

            else:
                save_item(
                    "Nhặt được",
                    item_name,
                    description,
                    location,
                    item_date,
                    contact,
                    uploaded_file
                )

                st.success("Đăng tin nhặt được thành công!")
                st.rerun()


# ==============================
# 10. SEARCH LOST ITEMS
# ==============================

elif page == "Tìm đồ thất lạc":

    st.title("🔎 Danh sách đồ thất lạc")

    search = st.text_input(
        "Tìm kiếm đồ vật",
        placeholder="Nhập tên đồ vật cần tìm..."
    )

    filter_type = st.selectbox(
        "Loại tin đăng",
        ["Tất cả", "Mất đồ", "Nhặt được"]
    )

    if filter_type == "Tất cả":
        items = get_items()
    else:
        items = get_items(filter_type)

    if search:
        items = [
            item for item in items
            if search.lower() in item[2].lower()
            or search.lower() in item[3].lower()
        ]

    if not items:
        st.warning("Chưa tìm thấy tin đăng phù hợp.")

    else:
        for item in items:

            with st.container(border=True):

                col1, col2 = st.columns([1, 2])

                with col1:
                    if item[8] and os.path.exists(item[8]):
                        st.image(item[8], use_container_width=True)
                    else:
                        st.write("📷 Chưa có hình ảnh")

                with col2:
                    st.subheader(item[2])

                    if item[1] == "Mất đồ":
                        st.error("🔴 Báo mất đồ")
                    else:
                        st.success("🟢 Nhặt được")

                    st.write("**Mô tả:**", item[3])
                    st.write("**Địa điểm:**", item[4])
                    st.write("**Ngày:**", item[5])
                    st.write("**Liên hệ:**", item[6])


# ==============================
# 11. AI MATCHING PAGE
# ==============================

elif page == "AI Matching":

    st.title("🤖 AI MATCHING")

    st.write("""
    Hệ thống AI sẽ phân tích và so sánh các thông tin
    về đồ vật bị mất và đồ vật được nhặt.

    Các tiêu chí dự kiến bao gồm:

    - Độ tương đồng hình ảnh.
    - Màu sắc và đặc điểm đồ vật.
    - Tên và mô tả đồ vật.
    - Địa điểm và thời gian.
    """)

    st.info(
        "Chức năng này sẽ được kết nối với mô hình AI "
        "và thuật toán Matching do các thành viên khác phát triển."
    )

    if st.button("Xem dữ liệu hiện có"):
        items = get_items()

        st.write(f"Tổng số tin đăng: {len(items)}")

        for item in items:
            st.write(
                f"- {item[2]} | {item[1]} | {item[4]}"
            )


# ==============================
# 12. FOOTER
# ==============================

st.sidebar.divider()
st.sidebar.caption("© 2026 LOSTMATCH AI")
st.sidebar.caption("Developed by LOSTMATCH Team")
