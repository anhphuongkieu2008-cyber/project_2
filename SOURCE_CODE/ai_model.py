from PIL import Image
from sentence_transformers import SentenceTransformer

# Khởi tạo mô hình AI 
model = SentenceTransformer('clip-ViT-B-32')


def get_image_embedding(image_path):
  """
    Chuyển đổi hình ảnh đồ vật thành vector đặc trưng (dạng list số)
    để lưu vào database hoặc so sánh độ giống nhau.
    
    Đầu vào: Đường dẫn tới file ảnh (image_path) hoặc đối tượng ảnh PIL
    Đầu ra: Danh sách (list) các số thực biểu diễn đặc trưng của ảnh
    """
  try:
    # Mở ảnh nếu đầu vào là đường dẫn file
    if isinstance(image_path, str):
      img = Image.open(image_path)
    else:
      img = image_path

    # Trích xuất đặc trưng từ ảnh
    embedding = model.encode(img)
    return embedding.tolist()
  except Exception as e:
    print(f'Lỗi khi xử lý hình ảnh trong ai_model: {e}')
    return None


def get_text_embedding(text):
  """
    Chuyển đổi đoạn văn bản mô tả đồ vật thành vector đặc trưng.
    (Dùng khi người dùng tìm đồ bằng từ khóa mô tả thay vì dùng ảnh)
    
    Đầu vào: Chuỗi văn bản mô tả (ví dụ: "Ví da màu đen")
    Đầu ra: Danh sách (list) các số thực biểu diễn đặc trưng của văn bản
    """
  try:
    if not text or not text.strip():
      return None

    embedding = model.encode(text)
    return embedding.tolist()
  except Exception as e:
    print(f'Lỗi khi xử lý văn bản trong ai_model: {e}')
    return None


# Phần chạy thử nghiệm độc lập (chỉ chạy khi bạn bấm Run trực tiếp file này)
if _name_ == '_main_':
  print('Đang kiểm tra mô hình AI...')
  sample_vector = get_text_embedding('Một chiếc chìa khóa xe máy')
  if sample_vector:
    print(f'Thành công! Độ dài vector tạo ra là: {len(sample_vector)}')