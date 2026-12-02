"""
matching.py - LostMatch AI
"""
import math
import unicodedata
from datetime import datetime
from difflib import SequenceMatcher

import numpy as np

# ---------------------------------------------------------------- Cấu hình
WEIGHTS = {"image": 0.35, "text": 0.25, "color": 0.15, "location": 0.15, "time": 0.10}
MIN_SCORE = 0.30          # dưới ngưỡng này thì không hiển thị
TIME_DECAY_DAYS = 7       # nhặt được càng lâu sau lúc mất, điểm càng giảm
TIME_TOLERANCE_DAYS = 1/12 # cho phép sai lệch giờ giấc nhỏ

STOPWORDS = {"cua", "toi", "bi", "mot", "cai", "la", "va", "o", "tai", "co", "da",
             "the", "nay", "do", "rat", "hoi", "khi", "trong", "ben", "mau"}

# Nhóm màu: 
COLOR_GROUPS = {
    "red": ["do", "do tuoi", "do do", "red"],
    "blue": ["xanh duong", "xanh bien", "xanh da troi", "xanh navy", "navy", "blue"],
    "green": ["xanh la", "xanh la cay", "xanh luc", "xanh reu", "green"],
    "black": ["den", "black"],
    "white": ["trang", "kem", "white"],
    "yellow": ["vang", "yellow"],
    "pink": ["hong", "pink"],
    "purple": ["tim", "purple"],
    "orange": ["cam", "orange"],
    "brown": ["nau", "brown"],
    "gray": ["xam", "ghi", "bac", "gray", "grey", "silver"],
}
COLOR_LOOKUP = {alias: canon for canon, aliases in COLOR_GROUPS.items() for alias in aliases}


# ---------------------------------------------------------------- Tiện ích
def normalize(text) -> str:
    """Chữ thường, bỏ dấu tiếng Việt, bỏ ký tự thừa."""
    if not text:
        return ""
    text = str(text).lower().replace("đ", "d")
    text = unicodedata.normalize("NFD", text)
    text = "".join(c for c in text if unicodedata.category(c) != "Mn")
    return " ".join("".join(c if c.isalnum() else " " for c in text).split())


def tokens(text) -> set:
    return {t for t in normalize(text).split() if t not in STOPWORDS}


def dice(a: set, b: set) -> float:
    return 2 * len(a & b) / (len(a) + len(b)) if a and b else 0.0


def parse_time(value):
    if isinstance(value, datetime):
        return value
    if not value:
        return None
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d", "%d/%m/%Y %H:%M", "%d/%m/%Y"):
        try:
            return datetime.strptime(str(value), fmt)
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------- Từng điểm thành phần (0..1)
def image_score(emb_a, emb_b):
    """Cosine similarity giữa 2 vector đặc trưng (từ module AI của My).
    Trả None nếu thiếu ảnh. Cosine thường nằm trong 0.4-1.0 nên rescale về 0..1.
    -> Cần chỉnh số 0.4 cho đúng với mô hình My chọn."""
    if emb_a is None or emb_b is None:
        return None
    a, b = np.asarray(emb_a, dtype=float).ravel(), np.asarray(emb_b, dtype=float).ravel()
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return None
    cos = float(np.dot(a, b) / denom)
    return float(np.clip((cos - 0.4) / 0.6, 0.0, 1.0))


def text_score(a, b):
    """So khớp tên đồ vật (trọng số cao) + mô tả."""
    name_a, name_b = normalize(a.get("name")), normalize(b.get("name"))
    name_sim = max(SequenceMatcher(None, name_a, name_b).ratio(),
                   dice(tokens(name_a), tokens(name_b))) if name_a and name_b else 0.0
    desc_sim = dice(tokens(a.get("name", "") + " " + a.get("description", "")),
                    tokens(b.get("name", "") + " " + b.get("description", "")))
    return 0.6 * name_sim + 0.4 * desc_sim


def color_score(a, b):
    ca, cb = normalize(a.get("color")), normalize(b.get("color"))
    if not ca or not cb:
        return 0.5                      # thiếu thông tin: trung tính
    ga, gb = COLOR_LOOKUP.get(ca, ca), COLOR_LOOKUP.get(cb, cb)
    return 1.0 if ga == gb else 0.0


def location_score(a, b):
    la, lb = normalize(a.get("location")), normalize(b.get("location"))
    if not la or not lb:
        return 0.5
    if la == lb:
        return 1.0
    return max(SequenceMatcher(None, la, lb).ratio(), dice(set(la.split()), set(lb.split())))


def time_score(lost, found):
    """Đồ chỉ có thể được nhặt SAU khi mất. Càng gần thời điểm mất, điểm càng cao."""
    t_lost, t_found = parse_time(lost.get("time")), parse_time(found.get("time"))
    if not t_lost or not t_found:
        return 0.5
    delta = (t_found - t_lost).total_seconds() / 86400
    if delta < -TIME_TOLERANCE_DAYS:
        return 0.0
    return math.exp(-max(delta, 0) / TIME_DECAY_DAYS)


# ---------------------------------------------------------------- So khớp chính
def compare_posts(lost, found):
    """So khớp 1 bài mất với 1 bài nhặt. Trả về dict điểm tổng + chi tiết."""
    # Loại ngay nếu khác loại đồ 
    cat_a, cat_b = normalize(lost.get("category")), normalize(found.get("category"))
    if cat_a and cat_b and cat_a != cat_b:
        return {"score": 0.0, "breakdown": {}, "reason": "Khác loại đồ vật"}

    scores = {
        "image": image_score(lost.get("image_embedding"), found.get("image_embedding")),
        "text": text_score(lost, found),
        "color": color_score(lost, found),
        "location": location_score(lost, found),
        "time": time_score(lost, found),
    }
    # Thiếu ảnh -> chia lại trọng số cho các thành phần còn lại
    used = {k: w for k, w in WEIGHTS.items() if scores[k] is not None}
    total_w = sum(used.values())
    final = sum(scores[k] * w for k, w in used.items()) / total_w

    # Nếu thời gian bất khả thi (nhặt trước khi mất) thì phạt nặng
    if scores["time"] == 0.0:
        final *= 0.3

    return {"score": round(final, 4),
            "breakdown": {k: (None if v is None else round(v, 3)) for k, v in scores.items()},
            "reason": explain(scores)}


def explain(scores) -> str:
    """Giải thích ngắn gọn cho người dùng vì sao đề xuất."""
    labels = {"image": "hình ảnh giống", "text": "mô tả khớp", "color": "cùng màu",
              "location": "địa điểm gần nhau", "time": "thời gian hợp lý"}
    good = [labels[k] for k, v in scores.items() if v is not None and v >= 0.7]
    return "Khớp ở: " + ", ".join(good) if good else "Độ tương đồng thấp"


def find_matches(query_post, candidates, top_k=10, min_score=MIN_SCORE):
    """
    query_post: bài đăng vừa tạo (lost hoặc found).
    candidates: list bài đăng từ database (Mai) - hàm tự lọc lấy loại đối lập.
    Trả về list kết quả đã sắp xếp giảm dần theo điểm.
    """
    target = "found" if query_post.get("type") == "lost" else "lost"
    results = []
    for c in candidates:
        if c.get("type") != target or c.get("id") == query_post.get("id"):
            continue
        lost, found = (query_post, c) if target == "found" else (c, query_post)
        r = compare_posts(lost, found)
        if r["score"] >= min_score:
            results.append({"post": c, **r})
    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_k]
