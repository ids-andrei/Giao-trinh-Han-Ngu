# Tự học theo Giáo trình Hán Ngữ (汉语教程)

Mở `index.html` bằng Microsoft Edge (giọng đọc tiếng Trung hay nhất) hoặc Chrome. Không cần cài đặt gì. Tập viết chữ chạy được khi không có mạng; giọng đọc "Online" của Edge cần mạng.

- `index.html`: 76 bài và 6 bài kiểm tra, có đánh dấu tiến độ
- `lo-trinh.html`: lộ trình, cách học, nguồn tài liệu
- `tu-vung.html`: thẻ ghi nhớ và bảng tra từ

## Sửa hoặc thêm nội dung
Nội dung nằm trong `noidung/qN/bNN.txt`; đừng sửa thẳng file HTML vì chúng được sinh tự động.

    pip install pypinyin rjieba
    npm pack hanzi-writer-data@2.0.1   # giải nén, đặt biến HANZI_DATA trỏ vào thư mục package
    python tools/build.py

Định dạng một bài:

    # 16|标题|Tên tiếng Việt
    s: phụ đề            g: mục tiêu (nhiều dòng)      w: chữ tập viết (tùy chọn)
    V   từ|loại|nghĩa (âm Hán Việt)|pinyin (tùy chọn, cách nhau từng chữ)
    G Tiêu đề|công thức     > giải thích     câu|dịch     ! ghi chú
    D Tiêu đề|bối cảnh      người nói|câu|dịch
    R Tiêu đề               câu|dịch
    X listen/read/write|tiêu đề
    ?câu đọc|câu hỏi|*đáp án đúng|sai|sai      (câu đọc @D1/@R1 = nghe bài khóa/bài đọc)
    _câu có ___|đáp án;đáp án khác
    E đề viết|bài mẫu|dịch
    C <p>góc văn hóa</p>

- `noidung/pinyin.txt`: sửa cách đọc `từ|pin yin`; `noidung/ten-rieng.txt`: tên riêng; `noidung/vi-du.txt`: ví dụ bổ sung cho từ
- `python tools/xem_pinyin.py q6 '过'`: in câu kèm pinyin để rà soát
