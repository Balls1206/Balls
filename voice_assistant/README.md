# Trợ lý AI bằng giọng nói cho Windows

Một trợ lý đơn giản chạy trên PC:

1. Bạn nhấn Enter rồi nói câu hỏi.
2. Nhấn Enter lần nữa để dừng ghi âm.
3. Whisper (chạy trên máy) chuyển giọng nói thành chữ.
4. Claude trả lời câu hỏi.
5. Trợ lý đọc câu trả lời bằng giọng nói.

Mọi bước được in ra cửa sổ dòng lệnh kèm thời gian, ví dụ: câu hỏi là gì, mô hình nào trả lời, nội dung trả lời ra sao.

## Yêu cầu

- Windows 10 hoặc 11.
- Python 3.10 trở lên (tải tại https://www.python.org/downloads/, nhớ tick **Add python.exe to PATH** khi cài).
- Micro hoạt động.
- Tài khoản Anthropic và API key (tạo tại https://console.anthropic.com/).

## 1. Cài đặt

Mở **PowerShell** trong thư mục `voice_assistant`:

```powershell
cd voice_assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Nếu PowerShell báo lỗi không cho chạy script, chạy lệnh này một lần rồi thử lại:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

Lần chạy đầu tiên, Whisper sẽ tự tải mô hình `small` (khoảng 500 MB) về máy.

## 2. Đặt API key

Không ghi API key vào mã nguồn. Đặt nó thành biến môi trường.

Cách tạm thời (chỉ có hiệu lực trong cửa sổ PowerShell hiện tại):

```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-..."
```

Cách lâu dài (lưu cho tài khoản Windows, cần mở lại PowerShell sau khi đặt):

```powershell
setx ANTHROPIC_API_KEY "sk-ant-..."
```

## 3. Chạy

```powershell
python assistant.py
```

Cách dùng:

- Nhấn **Enter** để bắt đầu nói.
- Nói câu hỏi, rồi nhấn **Enter** để dừng.
- Chờ trợ lý trả lời và đọc to.
- Gõ **q** rồi Enter để thoát.

## Tùy chọn (biến môi trường)

| Biến | Mặc định | Ý nghĩa |
|------|----------|---------|
| `ANTHROPIC_API_KEY` | (bắt buộc) | API key của Anthropic |
| `CLAUDE_MODEL` | `claude-sonnet-5-6` | Mô hình Claude dùng để trả lời |
| `WHISPER_MODEL` | `small` | `tiny` và `base` nhanh hơn nhưng kém chính xác hơn; `medium` chính xác hơn nhưng chậm hơn |
| `WHISPER_LANG` | `vi` | Ngôn ngữ nhận dạng |
| `TTS_VOICE` | (trống) | Một phần tên giọng đọc, ví dụ `Vietnam` |

Để xem các giọng đọc đang có trên máy:

```powershell
python assistant.py --list-voices
```

Nếu máy không có giọng tiếng Việt, trợ lý vẫn đọc được nhưng có thể phát âm không chuẩn. Khi đó hãy cài thêm giọng tiếng Việt trong **Cài đặt > Giờ & ngôn ngữ > Giọng nói** của Windows, rồi đặt `TTS_VOICE`.

## Xử lý lỗi thường gặp

- **`Chưa đặt biến môi trường ANTHROPIC_API_KEY`**: đặt lại API key theo mục 2, rồi mở lại PowerShell.
- **Không nghe thấy gì / "Không nghe rõ nội dung"**: kiểm tra micro trong Cài đặt Windows, và nói rõ ràng gần micro hơn.
- **Lỗi `sounddevice` hoặc không tìm thấy thiết bị ghi âm**: kiểm tra micro đã được bật và cho phép ứng dụng dùng micro (Cài đặt > Quyền riêng tư > Micro).
- **Lỗi kết nối hoặc `Gọi Claude thất bại`**: kiểm tra mạng và số dư tài khoản Anthropic.

## Bảo mật

- Không chia sẻ API key và không đưa file chứa key lên GitHub.
- Âm thanh được nhận dạng trên máy. Chỉ phần văn bản câu hỏi được gửi tới Claude.
