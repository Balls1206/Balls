"""Trợ lý AI bằng giọng nói cho Windows.

Luồng làm việc:
  1. Nhấn Enter để bắt đầu ghi âm, nhấn Enter lần nữa để dừng.
  2. Nhận dạng giọng nói bằng faster-whisper (chạy trên máy, không cần mạng).
  3. Gửi câu hỏi tới Claude qua anthropic SDK.
  4. Đọc câu trả lời bằng pyttsx3 (giọng hệ thống Windows).
Mỗi bước được ghi ra màn hình để dễ theo dõi.
"""

import argparse
import datetime
import os
import sys

import anthropic
import numpy as np
import pyttsx3
import sounddevice as sd
from faster_whisper import WhisperModel

SAMPLE_RATE = 16000  # Whisper yêu cầu 16 kHz
CHANNELS = 1

WHISPER_MODEL = os.environ.get("WHISPER_MODEL", "small")  # tiny, base, small, medium...
WHISPER_LANG = os.environ.get("WHISPER_LANG", "vi")
CLAUDE_MODEL = os.environ.get("CLAUDE_MODEL", "claude-sonnet-5-6")
TTS_VOICE = os.environ.get("TTS_VOICE", "")  # một phần tên giọng, ví dụ "Vietnam"

SYSTEM_PROMPT = (
    "Bạn là trợ lý AI nói tiếng Việt. Trả lời ngắn gọn, rõ ràng, "
    "viết theo kiểu văn nói để có thể đọc thành tiếng."
)
MAX_HISTORY_MESSAGES = 20  # giữ tối đa 20 tin nhắn gần nhất làm ngữ cảnh


def log(step, message):
    """In một dòng nhật ký có thời gian, ví dụ: [10:15:02] GHI AM   Đang ghi âm..."""
    now = datetime.datetime.now().strftime("%H:%M:%S")
    print(f"[{now}] {step:<14} {message}", flush=True)


def record_until_enter():
    """Ghi âm từ micro cho tới khi người dùng nhấn Enter. Trả về mảng float32 mono."""
    chunks = []

    def callback(indata, frame_count, time_info, status):
        if status:
            log("CANH BAO", str(status))
        chunks.append(indata.copy())

    with sd.InputStream(
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="float32",
        callback=callback,
    ):
        input()

    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks, axis=0).flatten()


def transcribe(whisper, audio):
    """Chuyển âm thanh thành văn bản tiếng Việt."""
    segments, _info = whisper.transcribe(
        audio,
        language=WHISPER_LANG,
        beam_size=5,
        vad_filter=True,  # bỏ qua khoảng lặng
    )
    return " ".join(segment.text.strip() for segment in segments).strip()


def ask_claude(client, history, question):
    """Gửi câu hỏi (kèm ngữ cảnh gần đây) tới Claude và trả về câu trả lời."""
    history.append({"role": "user", "content": question})
    try:
        response = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=1024,
            system=SYSTEM_PROMPT,
            messages=history[-MAX_HISTORY_MESSAGES:],
        )
    except Exception:
        history.pop()  # bỏ câu hỏi lỗi để lần sau gửi lại được
        raise

    answer = "".join(block.text for block in response.content if block.type == "text").strip()
    history.append({"role": "assistant", "content": answer})
    return answer


def make_tts_engine():
    """Tạo bộ đọc văn bản. Nếu TTS_VOICE được đặt, chọn giọng có tên chứa từ đó."""
    engine = pyttsx3.init()
    engine.setProperty("rate", 170)
    if TTS_VOICE:
        keyword = TTS_VOICE.lower()
        for voice in engine.getProperty("voices"):
            if keyword in f"{voice.name} {voice.id}".lower():
                engine.setProperty("voice", voice.id)
                log("GIONG DOC", voice.name)
                break
        else:
            log("CANH BAO", f"Không tìm thấy giọng có tên '{TTS_VOICE}', dùng giọng mặc định.")
    return engine


def speak(engine, text):
    engine.say(text)
    engine.runAndWait()


def list_voices():
    engine = pyttsx3.init()
    for voice in engine.getProperty("voices"):
        print(f"- {voice.name}  |  {voice.id}")


def main():
    parser = argparse.ArgumentParser(description="Trợ lý AI bằng giọng nói")
    parser.add_argument(
        "--list-voices",
        action="store_true",
        help="Liệt kê các giọng đọc đang có trên máy rồi thoát",
    )
    args = parser.parse_args()
    if args.list_voices:
        list_voices()
        return 0

    api_key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    if not api_key:
        log("LOI", "Chưa đặt biến môi trường ANTHROPIC_API_KEY. Xem phần cài đặt trong README.")
        return 1

    log("KHOI DONG", f"Đang nạp mô hình Whisper '{WHISPER_MODEL}' (lần đầu sẽ tải về)...")
    whisper = WhisperModel(WHISPER_MODEL, device="cpu", compute_type="int8")
    client = anthropic.Anthropic(api_key=api_key)
    engine = make_tts_engine()
    history = []

    log("SAN SANG", f"Mô hình AI: {CLAUDE_MODEL}")
    print("Nhấn Enter để bắt đầu nói, nhấn Enter lần nữa để dừng. Gõ q rồi Enter để thoát.")

    try:
        while True:
            command = input("\n> Enter để nói (q để thoát): ").strip().lower()
            if command == "q":
                break

            log("GHI AM", "Đang ghi âm... nhấn Enter để dừng")
            audio = record_until_enter()
            seconds = len(audio) / SAMPLE_RATE
            log("GHI AM XONG", f"{seconds:.1f} giây")
            if seconds < 0.5:
                log("BO QUA", "Âm thanh quá ngắn, thử lại.")
                continue

            log("NHAN DANG", f"Whisper ({WHISPER_LANG})")
            question = transcribe(whisper, audio)
            if not question:
                log("BO QUA", "Không nghe rõ nội dung, thử lại.")
                continue
            log("CAU HOI", question)

            log("GOI CLAUDE", CLAUDE_MODEL)
            try:
                answer = ask_claude(client, history, question)
            except anthropic.APIError as error:
                log("LOI", f"Gọi Claude thất bại: {error}")
                continue
            log("TRA LOI", answer)

            log("DOC", "Đọc câu trả lời...")
            speak(engine, answer)
    except KeyboardInterrupt:
        pass

    log("KET THUC", "Tạm biệt!")
    return 0


if __name__ == "__main__":
    sys.exit(main())
