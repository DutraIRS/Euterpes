"""Drive the Euterpes uninstall data form end to end: Cancel keeps, OK+tick deletes."""

import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time

user32 = ctypes.windll.user32
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
CHILDPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
BM_SETCHECK = 0x00F1
BST_CHECKED = 1


def find_dialog(deadline):
    """Look for the visible "Euterpes data" window until ``deadline``, or return None."""
    while time.time() < deadline:
        found = []

        @WNDENUMPROC
        def on_window(hwnd, _lp, found=found):
            if user32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(200)
                user32.GetWindowTextW(hwnd, buf, 200)
                if buf.value == "Euterpes data":
                    found.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(on_window), 0)
        if found:
            return found[0]
        time.sleep(0.3)
    return None


def children(hwnd):
    """The child windows of the dialog: handle, class, text and rectangle."""
    found = []

    @CHILDPROC
    def on_child(child, _lp):
        buf = ctypes.create_unicode_buffer(200)
        cls = ctypes.create_unicode_buffer(160)
        user32.GetWindowTextW(child, buf, 200)
        user32.GetClassNameW(child, cls, 160)
        rect = wt.RECT()
        user32.GetWindowRect(child, ctypes.byref(rect))
        found.append((child, cls.value, buf.value, rect))
        return True

    user32.EnumChildWindows(hwnd, CHILDPROC(on_child), 0)
    return found


def click(child, rect):
    """Press and let go of the mouse at the middle of a control."""
    x, y = (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
    user32.SetCursorPos(x, y)
    user32.mouse_event(2, 0, 0, 0, 0)
    user32.mouse_event(4, 0, 0, 0, 0)


def run(mode, keep_path):
    """Drive the uninstaller's form: Cancel keeps the folder, OK with the tick deletes it."""
    proc = subprocess.Popen(
        [os.path.join(keep_path, "unins000.exe"), "/SUPPRESSMSGBOXES"],
        cwd=keep_path,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    dialog = find_dialog(time.time() + 120)
    if dialog is None:
        print(f"{mode}: DIALOG NEVER APPEARED (fail)")
        proc.wait(timeout=60)
        return False
    kids = children(dialog)
    texts = [(handle, t) for handle, _cls, t, _r in kids if t]
    print(f"{mode}: dialog up; controls: {[t for _c, t in texts]}")
    buttons = {t: (h, r) for h, c, t, r in kids if c == "Button" and t in ("OK", "Cancel")}
    if "OK" not in buttons or "Cancel" not in buttons:
        print(f"{mode}: MISSING BUTTONS (fail)")
        return False
    if mode == "cancel":
        click(*buttons["Cancel"])
        proc.wait(timeout=120)
        kept = os.path.isdir(keep_path)
        print(f"{mode}: exited code {proc.returncode}; install dir still exists: {kept}")
        return kept
    for h, c, t, _r in kids:
        if c == "Button" and t.startswith("Delete the library"):
            user32.SendMessageW(h, BM_SETCHECK, BST_CHECKED, 0)
            print(f"{mode}: checkbox ticked")
    click(*buttons["OK"])
    proc.wait(timeout=120)
    time.sleep(2)
    gone = not os.path.isdir(keep_path)
    print(f"{mode}: exited code {proc.returncode}; install dir deleted: {gone}")
    return gone


if __name__ == "__main__":
    ok = run(sys.argv[1], sys.argv[2])
    sys.exit(0 if ok else 1)
