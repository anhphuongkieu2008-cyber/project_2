"""Image and text embeddings for LOSTMATCH AI.

The CLIP model is loaded only when an embedding is requested, so importing
this module does not trigger a large model download.
"""

from functools import lru_cache

from PIL import Image


@lru_cache(maxsize=1)
def _get_model():
    """Load and cache the CLIP model on first use."""
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("clip-ViT-B-32")


def get_image_embedding(image_path):
    """Return a list of image embedding values, or None on failure."""
    try:
        if isinstance(image_path, str):
            with Image.open(image_path) as image:
                embedding = _get_model().encode(image.copy())
        else:
            embedding = _get_model().encode(image_path)

        return embedding.tolist()
    except Exception as error:
        print(f"Lỗi khi xử lý hình ảnh trong ai_model: {error}")
        return None


def get_text_embedding(text):
    """Return a list of text embedding values, or None for empty/failed input."""
    if not isinstance(text, str) or not text.strip():
        return None

    try:
        embedding = _get_model().encode(text.strip())
        return embedding.tolist()
    except Exception as error:
        print(f"Lỗi khi xử lý văn bản trong ai_model: {error}")
        return None


if __name__ == "__main__":
    print("Đang kiểm tra mô hình AI...")
    sample_vector = get_text_embedding("Một chiếc chìa khóa xe máy")
    if sample_vector is not None:
        print(f"Thành công! Độ dài vector tạo ra là: {len(sample_vector)}")
    else:
        raise SystemExit("Không thể tạo vector thử nghiệm.")
