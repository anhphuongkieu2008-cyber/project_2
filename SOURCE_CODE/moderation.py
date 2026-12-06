"""
moderation.py - Kiểm duyệt tự động & phát hiện spam cho LOSTMATCH AI

check_text(item_name, description) trả về:
    {"status": "approved" | "pending", "reason": "..."}
- approved: hiện ngay.
- pending : bị ẩn, chờ Admin duyệt (reason cho Admin biết vì sao).
"""
import re
import unicodedata

# Từ khóa nghi spam (viết có dấu hay không dấu đều bắt được)
BLOCKED_WORDS = [
    "spam",
    "quảng cáo",
    "lừa đảo",
    "bán hàng",
    "tuyển dụng",
    "tuyển cộng tác viên",
    "kiếm tiền",
    "vay tiền",
    "cá độ",
    "click vào",
    "inbox để",
]

URL_PATTERN = re.compile(
    r"(https?://|www\.|\b[a-z0-9-]+\.(com|net|org|vn|xyz|top|info|site|online)\b)"
)
REPEATED_CHAR_PATTERN = re.compile(r"(.)\1{4,}")  # vd: "aaaaa", "!!!!!"


def _normalize(text):
    """Chữ thường, bỏ dấu tiếng Việt để so khớp từ khóa."""
    text = str(text or "").lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join(text.split())


def _pending(reason):
    return {"status": "pending", "reason": reason}


def check_text(item_name, description):
    raw_text = f"{item_name} {description}".strip()
    text = _normalize(raw_text)

    # 1. Từ khóa spam
    for word in BLOCKED_WORDS:
        if _normalize(word) in text:
            return _pending("Nội dung cần Admin kiểm tra.")

    # 2. Có đường link
    if URL_PATTERN.search(text):
        return _pending("Nội dung chứa đường link, nghi quảng cáo.")

    # 3. Lặp ký tự bất thường
    if REPEATED_CHAR_PATTERN.search(raw_text):
        return _pending("Nội dung lặp ký tự bất thường.")

    # 4. Lặp một từ quá nhiều lần
    words = text.split()
    if len(words) >= 6:
        most_common = max(words.count(w) for w in set(words))
        if most_common / len(words) > 0.5:
            return _pending("Nội dung lặp từ quá nhiều.")

    # 5. Viết hoa gần hết
    letters = [c for c in raw_text if c.isalpha()]
    if len(letters) >= 15:
        upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
        if upper_ratio > 0.7:
            return _pending("Nội dung viết hoa quá nhiều.")

    # 6. Quá ngắn
    if len(raw_text) < 10:
        return _pending("Nội dung quá ngắn.")

    return {"status": "approved", "reason": ""}
