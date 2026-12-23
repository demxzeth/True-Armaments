"""
Watch for Bannerlord Modding Kit's 'FBX Import Settings' dialog and click the 'Import' button
at (1100, 708) until no dialog appears for 6 seconds. Safe, pauses cleanly on exit.
"""
import ctypes
import time

user32 = ctypes.windll.user32
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
SW_SHOW = 5

def get_fg_title():
    hwnd = user32.GetForegroundWindow()
    length = user32.GetWindowTextLengthW(hwnd)
    if length <= 0:
        return ""
    buf = ctypes.create_unicode_buffer(length + 1)
    user32.GetWindowTextW(hwnd, buf, length + 1)
    return buf.value

def click_at(x, y):
    user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
    time.sleep(0.05)
    user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

def main():
    clicks = 0
    last_seen = time.time()
    print("[START] Watching for 'FBX Import Settings' dialogs...")
    while True:
        title = get_fg_title()
        if "FBX Import Settings" in title:
            time.sleep(0.18)
            click_at(1100, 708)
            clicks += 1
            last_seen = time.time()
            if clicks % 10 == 0:
                print(f"[PROGRESS] clicked Import {clicks} times")
            time.sleep(0.45)
        else:
            if time.time() - last_seen > 8.0:
                break
            time.sleep(0.15)
    print(f"[DONE] Total Import clicks: {clicks}")

if __name__ == "__main__":
    main()
