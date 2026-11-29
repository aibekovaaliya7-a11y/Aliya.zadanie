import os
import smtplib
import time
from datetime import datetime
from email.message import EmailMessage
import cv2
import numpy as np
from pynput import keyboard, mouse

SAVE_DIR = r"C:\Users\ACER\OneDrive\GitHub-Алия\spy_logs"
os.makedirs(SAVE_DIR, exist_ok=True)

COOLDOWN = 20
PHOTO_COUNT = 10
PHOTO_INTERVAL = 0.25
VIDEO_DURATION = 15

EMAIL_ENABLED = True
RECIPIENT_EMAIL = "aibekova.aliya7@gmail.com"
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465
SENDER_EMAIL = "aibekova.aliya7@gmail.com"
SENDER_APP_PASSWORD = "itqnomjboabhrhri"

last_capture_time = 0
is_recording = False


def save_jpg_unicode(photo_path, frame):
    ok, buf = cv2.imencode(".jpg", frame)
    if not ok:
        return False
    buf.tofile(photo_path)
    return os.path.exists(photo_path) and os.path.getsize(photo_path) > 0


def send_email(files, event_name, stamp):
    if not EMAIL_ENABLED:
        print("Отправка на почту выключена.")
        return

    print("Отправляю на почту:", RECIPIENT_EMAIL, "(подожди пару секунд)...")
    msg = EmailMessage()
    msg["Subject"] = f"Тревога: {event_name} ({stamp})"
    msg["From"] = SENDER_EMAIL
    msg["To"] = RECIPIENT_EMAIL
    msg.set_content(f"Событие: {event_name}\nВремя: {stamp}\nФайлов вложено: {len(files)}")

    for path in files:
        if not os.path.exists(path) or os.path.getsize(path) == 0:
            continue
        with open(path, "rb") as f:
            data = f.read()

        ext = os.path.splitext(path)[1].lower()
        if ext in (".jpg", ".jpeg"):
            msg.add_attachment(data, maintype="image", subtype="jpeg", filename=os.path.basename(path))
        elif ext == ".mp4":
            msg.add_attachment(data, maintype="video", subtype="mp4", filename=os.path.basename(path))
        elif ext == ".avi":
            msg.add_attachment(data, maintype="video", subtype="x-msvideo", filename=os.path.basename(path))

    try:
        with smtplib.SMTP_SSL(SMTP_SERVER, SMTP_PORT, timeout=30) as smtp:
            smtp.login(SENDER_EMAIL, SENDER_APP_PASSWORD)
            smtp.send_message(msg)
        print("УСПЕШНО: письмо отправлено!")
    except Exception as err:
        print("ОШИБКА ОТПРАВКИ:", err)


def run_trap(event_name):
    global last_capture_time, is_recording

    now = time.time()
    if is_recording or (now - last_capture_time < COOLDOWN):
        return

    is_recording = True
    last_capture_time = now
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    saved_files = []

    print(f"\nСРАБОТАЛО ({event_name}) в {stamp}! Включаю камеру...")
    cam = cv2.VideoCapture(0)
    if not cam.isOpened():
        print("ОШИБКА: не удалось открыть камеру.")
        is_recording = False
        return

    time.sleep(0.6)

    for i in range(1, PHOTO_COUNT + 1):
        ok, frame = cam.read()
        if ok and frame is not None:
            photo_path = os.path.join(SAVE_DIR, f"photo_{stamp}_{event_name}_{i:02d}.jpg")
            if save_jpg_unicode(photo_path, frame):
                saved_files.append(photo_path)
                print(f"Фото {i}/{PHOTO_COUNT} сохранено: {os.path.basename(photo_path)}")
            else:
                print(f"Ошибка записи фото {i}")
        else:
            print(f"Не удалось получить кадр для фото {i}")
        time.sleep(PHOTO_INTERVAL)

    ok, sample_frame = cam.read()
    if ok and sample_frame is not None:
        h, w = sample_frame.shape[:2]
    else:
        w = int(cam.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
        h = int(cam.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480

    fps = 15.0
    video_path = os.path.join(SAVE_DIR, f"video_{stamp}_{event_name}.mp4")
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(video_path, fourcc, fps, (w, h))

    print(f"Записываю видео {VIDEO_DURATION} сек...")
    frames_written = 0
    start_t = time.time()
    while time.time() - start_t < VIDEO_DURATION:
        ok, frame = cam.read()
        if ok and frame is not None:
            if frame.shape[1] != w or frame.shape[0] != h:
                frame = cv2.resize(frame, (w, h))
            writer.write(frame)
            frames_written += 1
        time.sleep(1.0 / fps)

    writer.release()
    cam.release()

    if os.path.exists(video_path) and os.path.getsize(video_path) > 0 and frames_written > 0:
        saved_files.append(video_path)
        print(f"Видео сохранено ({frames_written} кадров): {os.path.basename(video_path)}")
    else:
        print("Внимание: видео не записалось или пустое.")

    send_email(saved_files, event_name, stamp)
    is_recording = False
    print("Готово. Ожидаю следующее действие...\n")


def handle_key(key):
    run_trap("keyboard")


def handle_move(x, y):
    run_trap("mouse_move")


def handle_click(x, y, button, pressed):
    if pressed:
        run_trap("mouse_click")


if __name__ == "__main__":
    print("Запуск через 3 секунды. Не трогай ноутбук...")
    time.sleep(3)
    print("АКТИВНО! Пошевели мышкой или нажми клавишу. Выход: Ctrl+C")

    m_listener = mouse.Listener(on_move=handle_move, on_click=handle_click)
    k_listener = keyboard.Listener(on_press=handle_key)

    m_listener.start()
    k_listener.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nОстановлено.")
        m_listener.stop()
        k_listener.stop()