"""
LOSTMATCH AI - DATABASE MODULE

Chuc nang:
1. Ket noi SQLite
2. Tao bang luu thong tin do vat
3. Them do vat
4. Lay danh sach do vat
5. Tim kiem do vat
6. Cap nhat thong tin do vat
7. Xoa do vat
8. Bao cao vi pham (reports) va chong spam dang bai
"""

import sqlite3
import unicodedata
import hashlib
import hmac
from datetime import datetime, timedelta
from contextlib import contextmanager


# =====================================
# 1. DATABASE CONFIGURATION
# =====================================

DB_NAME = "lostmatch.db"

VALID_ITEM_TYPES = ("Mất đồ", "Nhặt được")

# Mã trường (lưu trong database) -> tên hiển thị
SCHOOLS = {
    "HCMUS": "Đại học Khoa học Tự nhiên - ĐHQG TP.HCM",
    "HCMUT": "Đại học Bách khoa - ĐHQG TP.HCM",
    "UIT": "Đại học Công nghệ Thông tin - ĐHQG TP.HCM",
    "UEH": "Đại học Kinh tế TP.HCM",
    "HCMUE": "Đại học Sư phạm TP.HCM",
    "Khác": "Trường khác",
}

# Bài bị báo cáo từ số lần này trở lên sẽ tự ẩn, chờ Admin duyệt
REPORT_THRESHOLD = 3


# =====================================
# 2. CONNECT TO DATABASE
# =====================================

def connect_db():
    return sqlite3.connect(DB_NAME)


@contextmanager
def db_connection():

    conn = connect_db()

    try:
        yield conn
        conn.commit()

    except Exception:
        conn.rollback()
        raise

    finally:
        conn.close()


# =====================================
# 3. CREATE DATABASE TABLE
# =====================================

def create_table():
    """Tạo bảng items, reports và tự bổ sung các cột mới cho database cũ."""
    with db_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_type TEXT,
                item_name TEXT,
                description TEXT,
                location TEXT,
                item_date TEXT,
                contact TEXT,
                image_path TEXT,
                created_at TEXT,
                school TEXT NOT NULL DEFAULT '',
                status TEXT NOT NULL DEFAULT 'pending',
                moderation_reason TEXT DEFAULT '',
                report_count INTEGER DEFAULT 0,
                owner_token_hash TEXT NOT NULL DEFAULT ''
            )
        """)

        columns = {
            row[1]
            for row in conn.execute("PRAGMA table_info(items)").fetchall()
        }
        new_columns = {
            "school": "TEXT NOT NULL DEFAULT ''",
            "status": "TEXT NOT NULL DEFAULT 'pending'",
            "moderation_reason": "TEXT DEFAULT ''",
            "report_count": "INTEGER DEFAULT 0",
            "owner_token_hash": "TEXT NOT NULL DEFAULT ''",
            "item_status": "TEXT DEFAULT 'Chưa tìm thấy'",
        }
        for column, definition in new_columns.items():
            if column not in columns:
                conn.execute(
                    f"ALTER TABLE items ADD COLUMN {column} {definition}"
                )

        # Bảng lưu từng báo cáo vi phạm
        conn.execute("""
            CREATE TABLE IF NOT EXISTS reports (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_id INTEGER NOT NULL,
                reason TEXT DEFAULT '',
                created_at TEXT
            )
        """)


# =====================================
# 4. ADD NEW ITEM
# =====================================


def add_item(item_type, item_name, description,
             location, item_date, contact,
             image_path="", school="",
             status="pending", moderation_reason="", owner_token_hash=""):

    if item_type not in VALID_ITEM_TYPES:
        raise ValueError(
            "item_type phải là 'Mất đồ' hoặc 'Nhặt được'."
        )

    if not all(
        str(value).strip()
        for value in (
            item_name,
            description,
            location,
            contact
        )
    ):
        raise ValueError(
            "Tên, mô tả, địa điểm và liên hệ không được trống."
        )

    if status not in ("pending", "approved", "rejected"):
        raise ValueError("Trạng thái kiểm duyệt không hợp lệ.")

    with db_connection() as conn:

        cursor = conn.execute("""
            INSERT INTO items (
                item_type,
                item_name,
                description,
                location,
                item_date,
                contact,
                image_path,
                created_at,
                school,
                status,
                moderation_reason,
                owner_token_hash
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item_type,
            item_name.strip(),
            description.strip(),
            location.strip(),
            str(item_date),
            contact.strip(),
            str(image_path or ""),
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            str(school or "").strip(),
            status,
            moderation_reason,
            owner_token_hash
        ))

        return cursor.lastrowid

# =====================================
# 5. GET ALL ITEMS
# =====================================

def get_items(item_type=None, school=None, status="approved"):

    with db_connection() as conn:

        sql = "SELECT * FROM items WHERE 1=1"
        params = []

        if item_type is not None:
            sql += " AND item_type = ?"
            params.append(item_type)

        if school:
            sql += " AND school = ?"
            params.append(school)

        if status is not None:
            sql += " AND status = ?"
            params.append(status)

        sql += " ORDER BY id DESC"

        cursor = conn.execute(sql, params)

        return cursor.fetchall()

# =====================================
# 6. GET ITEM BY ID
# =====================================

def get_item_by_id(item_id):

    with db_connection() as conn:

        cursor = conn.execute("""
            SELECT *
            FROM items
            WHERE id = ?
        """, (item_id,))

        return cursor.fetchone()


# =====================================
# 7. SEARCH ITEMS
# =====================================

def _normalize_search_text(value):
    """
    Chuẩn hóa văn bản để tìm kiếm không phân biệt chữ hoa/chữ thường,
    kể cả với tiếng Việt có dấu.
    """
    return unicodedata.normalize("NFC", str(value or "")).casefold()



def search_items(keyword="", item_type=None, school=None, status="approved"):
    sql = "SELECT * FROM items WHERE 1=1"
    params = []

    if item_type is not None:
        sql += " AND item_type = ?"
        params.append(item_type)

    if school:
        sql += " AND school = ?"
        params.append(school)

    if status is not None:
        sql += " AND status = ?"
        params.append(status)

    sql += " ORDER BY id DESC"

    with db_connection() as conn:
        cursor = conn.execute(sql, params)
        items = cursor.fetchall()

    search_text = _normalize_search_text(keyword.strip())

    if not search_text:
        return items

    matched_items = []

    for item in items:
        item_name = _normalize_search_text(item[2])
        description = _normalize_search_text(item[3])

        if search_text in item_name or search_text in description:
            matched_items.append(item)

    return matched_items
# =====================================
# 8. UPDATE ITEM
# =====================================

def update_item(
    item_id,
    *,
    item_type=None,
    item_name=None,
    description=None,
    location=None,
    item_date=None,
    contact=None,
    image_path=None,
    school=None
):

    fields = {
        "item_type": item_type,
        "item_name": item_name,
        "description": description,
        "location": location,
        "item_date": item_date,
        "contact": contact,
        "image_path": image_path,
        "school": school
    }

    changes = {
        name: value
        for name, value in fields.items()
        if value is not None
    }

    if not changes:
        return False

    if (
        "item_type" in changes
        and changes["item_type"] not in VALID_ITEM_TYPES
    ):
        raise ValueError(
            "item_type phải là 'Mất đồ' hoặc 'Nhặt được'."
        )

    for name in (
        "item_name",
        "description",
        "location",
        "contact"
    ):

        if name in changes:
            if not str(changes[name]).strip():
                raise ValueError(
                    f"{name} không được trống."
                )

    for name, value in list(changes.items()):
        changes[name] = str(value)

    assignments = ", ".join(
        f"{name} = ?"
        for name in changes
    )

    sql = f"""
        UPDATE items
        SET {assignments}
        WHERE id = ?
    """

    with db_connection() as conn:

        cursor = conn.execute(
            sql,
            [*changes.values(), item_id]
        )

        return cursor.rowcount > 0


# =====================================
# 9. DELETE ITEM
# =====================================

def delete_item(item_id):

    with db_connection() as conn:

        cursor = conn.execute("""
            DELETE FROM items
            WHERE id = ?
        """, (item_id,))

        deleted = cursor.rowcount > 0
        if deleted:
            conn.execute("DELETE FROM reports WHERE item_id = ?", (item_id,))

        return deleted



def update_item_status(item_id, status, moderation_reason=""):
    """Cập nhật trạng thái kiểm duyệt của một bài đăng."""
    valid_statuses = ("pending", "approved", "rejected")
    if status not in valid_statuses:
        raise ValueError("Trạng thái không hợp lệ.")

    with db_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE items
            SET status = ?, moderation_reason = ?
            WHERE id = ?
            """,
            (status, moderation_reason, item_id)
        )
        return cursor.rowcount > 0


# =====================================
# 10. OWNER-ONLY POST MANAGEMENT
# =====================================

def _hash_owner_token(owner_token):
    return hashlib.sha256(str(owner_token).encode("utf-8")).hexdigest()


def verify_item_owner(item_id, owner_token):
    """Xác thực mã quản lý riêng của chủ bài đăng."""
    if not owner_token:
        return False
    item = get_item_by_id(item_id)
    if not item or len(item) <= 13 or not item[13]:
        return False
    supplied_hash = _hash_owner_token(owner_token)
    return hmac.compare_digest(str(item[13]), supplied_hash)


def update_item_by_owner(item_id, owner_token, *, item_name,
                         description, location, item_date, contact):
    """Chỉ cập nhật bài đăng nếu mã quản lý khớp; nội dung sửa chờ Admin duyệt."""
    if not owner_token:
        return False
    token_hash = _hash_owner_token(owner_token)
    with db_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE items
            SET item_name = ?, description = ?, location = ?,
                item_date = ?, contact = ?, status = 'pending',
                moderation_reason = 'Bài đăng đã chỉnh sửa, chờ Admin duyệt.'
            WHERE id = ? AND owner_token_hash = ?
            """,
            (item_name.strip(), description.strip(), location.strip(),
             str(item_date), contact.strip(), item_id, token_hash)
        )
        return cursor.rowcount > 0


def delete_item_by_owner(item_id, owner_token):
    """Chỉ xóa bài đăng nếu mã quản lý khớp với chủ bài đăng."""
    if not owner_token:
        return False
    token_hash = _hash_owner_token(owner_token)
    with db_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM items WHERE id = ? AND owner_token_hash = ?",
            (item_id, token_hash)
        )
        deleted = cursor.rowcount > 0
        if deleted:
            conn.execute("DELETE FROM reports WHERE item_id = ?", (item_id,))
        return deleted


# =====================================
# 11. REPORT VIOLATIONS (BÁO CÁO VI PHẠM)
# =====================================

def report_item(item_id, reason=""):
    """
    Ghi nhận một báo cáo vi phạm cho bài đăng.
    Nếu bài bị báo cáo từ REPORT_THRESHOLD lần trở lên, bài tự động bị ẩn
    (chuyển sang 'pending') để Admin kiểm tra.

    Trả về {"report_count": số báo cáo, "hidden": True/False},
    hoặc None nếu không tìm thấy bài.
    """
    with db_connection() as conn:
        row = conn.execute(
            "SELECT status FROM items WHERE id = ?", (item_id,)
        ).fetchone()
        if row is None:
            return None

        conn.execute(
            "INSERT INTO reports (item_id, reason, created_at) VALUES (?, ?, ?)",
            (item_id, str(reason or "").strip(),
             datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        )
        conn.execute(
            "UPDATE items SET report_count = COALESCE(report_count, 0) + 1 "
            "WHERE id = ?",
            (item_id,)
        )
        count = conn.execute(
            "SELECT report_count FROM items WHERE id = ?", (item_id,)
        ).fetchone()[0]

        hidden = False
        if count >= REPORT_THRESHOLD and row[0] == "approved":
            conn.execute(
                "UPDATE items SET status = 'pending', moderation_reason = ? "
                "WHERE id = ?",
                ("Bị báo cáo vi phạm nhiều lần, chờ Admin kiểm tra.", item_id)
            )
            hidden = True

        return {"report_count": count, "hidden": hidden}


def get_reports(item_id):
    """Danh sách báo cáo của một bài: [(lý do, thời gian), ...] mới nhất trước."""
    with db_connection() as conn:
        cursor = conn.execute(
            "SELECT reason, created_at FROM reports "
            "WHERE item_id = ? ORDER BY id DESC",
            (item_id,)
        )
        return cursor.fetchall()


def get_reported_items(status="approved"):
    """Các bài có ít nhất 1 báo cáo, nhiều báo cáo nhất lên đầu."""
    sql = "SELECT * FROM items WHERE report_count > 0"
    params = []
    if status is not None:
        sql += " AND status = ?"
        params.append(status)
    sql += " ORDER BY report_count DESC, id DESC"

    with db_connection() as conn:
        return conn.execute(sql, params).fetchall()


def dismiss_reports(item_id):
    """Admin bỏ qua báo cáo: xóa báo cáo, đặt lại số đếm và duyệt bài."""
    with db_connection() as conn:
        conn.execute("DELETE FROM reports WHERE item_id = ?", (item_id,))
        cursor = conn.execute(
            "UPDATE items SET report_count = 0, status = 'approved', "
            "moderation_reason = '' WHERE id = ?",
            (item_id,)
        )
        return cursor.rowcount > 0


# =====================================
# 12. ANTI-SPAM: ĐẾM BÀI ĐĂNG GẦN ĐÂY
# =====================================

def count_recent_posts(contact, minutes=10):
    """Số bài mà cùng một thông tin liên hệ đã đăng trong N phút gần nhất."""
    cutoff = (datetime.now() - timedelta(minutes=minutes)).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    with db_connection() as conn:
        row = conn.execute(
            "SELECT COUNT(*) FROM items "
            "WHERE lower(contact) = ? AND created_at >= ?",
            (str(contact or "").strip().lower(), cutoff)
        ).fetchone()
        return row[0]


# =====================================
# 13. RUN DATABASE INITIALIZATION
# =====================================

if __name__ == "__main__":

    create_table()

    print("Database đã sẵn sàng:", DB_NAME)
def update_item_status_by_owner(item_id, owner_token, item_status):
    if item_status not in ["Chưa tìm thấy", "Đã tìm thấy"]:
        return False

    token_hash = _hash_owner_token(owner_token)

    with db_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE items
            SET item_status = ?
            WHERE id = ? AND owner_token_hash = ?
            """,
            (item_status, item_id, token_hash)
        )
        return cursor.rowcount > 0
