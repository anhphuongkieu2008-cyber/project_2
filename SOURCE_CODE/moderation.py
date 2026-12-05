
import re


# Các từ khóa cần kiểm tra
BLOCKED_WORDS = [
    "spam",
    "quảng cáo",
    "lừa đảo"
]


def check_text(item_name, description):

    text = f"{item_name} {description}".lower()

    # Kiểm tra nội dung có từ khóa không phù hợp
    for word in BLOCKED_WORDS:
        if word in text:
            return {
                "status": "pending",
                "reason": "Nội dung cần Admin kiểm tra."
            }

    # Kiểm tra nội dung quá ngắn
    if len(text.strip()) < 10:
        return {
            "status": "pending",
            "reason": "Nội dung quá ngắn."
        }

    return {
        "status": "approved",
        "reason": ""
    }
