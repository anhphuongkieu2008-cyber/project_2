"""
LOSTMATCH AI - IMAGE UPLOAD MODULE

Chức năng:
- Kiểm tra định dạng và dung lượng ảnh tải lên.
- Xác minh nội dung file thực sự là ảnh.
- Lưu ảnh với tên duy nhất vào thư mục images.
- Trả về đường dẫn tương đối để lưu vào database.
"""

from pathlib import Path
from uuid import uuid4
from io import BytesIO

from PIL import Image, UnidentifiedImageError


ALLOWED_FORMATS = {
    "JPEG": ".jpg",
    "PNG": ".png",
}
MAX_IMAGE_SIZE_MB = 5


def save_uploaded_image(uploaded_file, upload_dir="images",
                        max_size_mb=MAX_IMAGE_SIZE_MB):
    """
    Lưu ảnh được tải lên từ Streamlit.

    Args:
        uploaded_file: Đối tượng UploadedFile của Streamlit.
        upload_dir: Thư mục lưu ảnh.
        max_size_mb: Dung lượng tối đa (MB).

    Returns:
        Đường dẫn tương đối của ảnh; chuỗi rỗng nếu không có ảnh.

    Raises:
        ValueError: Nếu ảnh sai định dạng, vượt dung lượng hoặc bị lỗi.
        OSError: Nếu không thể tạo thư mục hoặc ghi file.
    """
    if uploaded_file is None:
        return ""

    image_bytes = uploaded_file.getvalue()

    if not image_bytes:
        raise ValueError("File ảnh đang trống.")

    max_bytes = max_size_mb * 1024 * 1024
    if len(image_bytes) > max_bytes:
        raise ValueError(
            f"Ảnh vượt quá {max_size_mb} MB. "
            "Vui lòng chọn ảnh có dung lượng nhỏ hơn."
        )

    try:
        # Kiểm tra nội dung ảnh, không chỉ dựa vào phần mở rộng tên file.
        with Image.open(BytesIO(image_bytes)) as image:
            image_format = image.format
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ValueError("File tải lên không phải ảnh hợp lệ.")

    if image_format not in ALLOWED_FORMATS:
        raise ValueError("Chỉ chấp nhận ảnh định dạng JPG hoặc PNG.")

    directory = Path(upload_dir)
    directory.mkdir(parents=True, exist_ok=True)

    # Dùng UUID để tránh trùng tên khi nhiều người tải ảnh lên.
    filename = f"{uuid4().hex}{ALLOWED_FORMATS[image_format]}"
    image_path = directory / filename
    image_path.write_bytes(image_bytes)

    return image_path.as_posix()
