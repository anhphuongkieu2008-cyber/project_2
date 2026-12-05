

"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional, TypedDict

import streamlit as st
from PIL import Image, UnidentifiedImageError


ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "webp"}
MAX_FILE_SIZE_MB = 10


class ImageInfo(TypedDict):
    image_path: str
    original_filename: str
    saved_filename: str


def _is_allowed_extension(filename: str) -> bool:
    """Kiểm tra phần mở rộng của tên file."""
    suffix = Path(filename).suffix.lower().lstrip(".")
    return suffix in ALLOWED_EXTENSIONS


def save_uploaded_image(
    uploaded_file,
    upload_dir: str = "uploads",
    max_size_mb: int = MAX_FILE_SIZE_MB,
) -> ImageInfo:
    """
    Kiểm tra và lưu ảnh đã tải lên.

    Trả về dict gồm đường dẫn ảnh, tên file gốc và tên file đã lưu.
    Ném ValueError nếu file không hợp lệ.
    """
    if uploaded_file is None:
        raise ValueError("Chưa có ảnh được chọn.")

    original_filename = Path(uploaded_file.name).name

    if not _is_allowed_extension(original_filename):
        raise ValueError("Chỉ chấp nhận ảnh JPG, JPEG, PNG hoặc WEBP.")

    file_bytes = uploaded_file.getvalue()
    max_size_bytes = max_size_mb * 1024 * 1024

    if not file_bytes:
        raise ValueError("File ảnh đang trống.")

    if len(file_bytes) > max_size_bytes:
        raise ValueError(f"Ảnh không được vượt quá {max_size_mb} MB.")

    # Kiểm tra nội dung thật của file, tránh chỉ dựa vào đuôi file.
    try:
        from io import BytesIO

        with Image.open(BytesIO(file_bytes)) as image:
            image.verify()
    except (UnidentifiedImageError, OSError, ValueError):
        raise ValueError("File tải lên không phải ảnh hợp lệ hoặc ảnh bị lỗi.")

    suffix = Path(original_filename).suffix.lower()
    saved_filename = f"{uuid.uuid4().hex}{suffix}"

    destination_dir = Path(upload_dir)
    destination_dir.mkdir(parents=True, exist_ok=True)

    destination = destination_dir / saved_filename
    destination.write_bytes(file_bytes)

    return {
        "image_path": destination.as_posix(),
        "original_filename": original_filename,
        "saved_filename": saved_filename,
    }


def display_image_upload(
    label: str = "Chọn ảnh đồ vật",
    upload_dir: str = "uploads",
    key: str = "lostmatch_image",
    required: bool = False,
) -> Optional[ImageInfo]:
    """
    Hiển thị ô chọn ảnh trên Streamlit, kiểm tra và lưu ảnh.

    Trả về thông tin ảnh để app.py chuyển image_path sang database.
    Trả về None nếu người dùng chưa chọn ảnh hoặc ảnh không hợp lệ.
    """
    uploaded_file = st.file_uploader(
        label,
        type=sorted(ALLOWED_EXTENSIONS),
        accept_multiple_files=False,
        help=f"Định dạng: JPG, JPEG, PNG, WEBP. Tối đa {MAX_FILE_SIZE_MB} MB.",
        key=key,
    )

    if uploaded_file is None:
        if required:
            st.info("Vui lòng chọn ảnh trước khi tiếp tục.")
        return None

    try:
        # Chỉ lưu một lần cho mỗi file trong phiên làm việc.
        cache_key = f"{key}_saved_{uploaded_file.name}_{uploaded_file.size}"
        if cache_key not in st.session_state:
            st.session_state[cache_key] = save_uploaded_image(
                uploaded_file,
                upload_dir=upload_dir,
            )

        image_info = st.session_state[cache_key]
        st.image(uploaded_file, caption="Ảnh đã chọn", use_container_width=True)
        st.success("Ảnh hợp lệ và đã được lưu.")
        return image_info

    except ValueError as error:
        st.error(str(error))
        return None


if __name__ == "__main__":
    st.title("LOSTMATCH AI - Kiểm tra chức năng upload ảnh")
    image_info = display_image_upload()

    if image_info:
        st.write("Đường dẫn ảnh:", image_info["image_path"])
        st.write("Tên file gốc:", image_info["original_filename"])
