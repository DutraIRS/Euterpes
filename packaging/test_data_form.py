"""Drive the uninstaller's data form end to end: OK as it opens keeps, OK with the tick deletes.

    python packaging/test_data_form.py keep|delete <install folder> <data folder> [picture.png]

Run by packaging/test_installer.ps1 -Interactive against a probe install. The buttons get their
clicks as window messages, so the mouse is never moved; the form's picture is saved when asked.
"""

import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys
import time

user32 = ctypes.windll.user32
WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
CHILDPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)

BM_GETCHECK = 0x00F0
BM_CLICK = 0x00F5
BST_CHECKED = 1
TITLE = "Euterpes data"
IDOK = 1
IDYES = 6
"""The control id of a message box's Yes button, in every language."""


def find_dialog(deadline):
    """Look for the visible "Euterpes data" window until ``deadline``, or return None."""
    while time.time() < deadline:
        found = []

        @WNDENUMPROC
        def on_window(hwnd, _lp, found=found):
            if user32.IsWindowVisible(hwnd):
                buf = ctypes.create_unicode_buffer(200)
                user32.GetWindowTextW(hwnd, buf, 200)
                if buf.value == TITLE:
                    found.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(on_window), 0)
        if found:
            return found[0]
        time.sleep(0.3)
    return None


PROBE = "EuterpesProbe"
"""The probe install's name, which the uninstaller's own windows carry in their titles."""


def answer_yes(deadline):
    """Answer Yes to the uninstaller's "remove completely?" question, which only silent runs skip.

    Only a window whose title names the probe is touched, never another program's. Returns
    whether one was answered.
    """
    while time.time() < deadline:
        found = []

        @WNDENUMPROC
        def on_window(hwnd, _lp, found=found):
            title = ctypes.create_unicode_buffer(200)
            user32.GetWindowTextW(hwnd, title, 200)
            if user32.IsWindowVisible(hwnd) and PROBE in title.value:
                yes = [h for h, _c, _t, _r in children(hwnd) if user32.GetDlgCtrlID(h) == IDYES]
                found.extend(yes)
            return True

        user32.EnumWindows(WNDENUMPROC(on_window), 0)
        if found:
            click(found[0])
            return True
        time.sleep(0.3)
    return False


def close_last_message(deadline):
    """Close the uninstaller's "was removed" message, which only silent runs skip.

    Only windows whose title names the probe are touched. Their OK is clicked; a box that
    ignores the click (it can, while another window has the focus) has its process ended, as
    the uninstall is over by then. Returns how many were closed.
    """
    import ctypes.wintypes as wintypes

    closed = 0
    while time.time() < deadline:
        found = []

        @WNDENUMPROC
        def on_window(hwnd, _lp, found=found):
            title = ctypes.create_unicode_buffer(200)
            user32.GetWindowTextW(hwnd, title, 200)
            if user32.IsWindowVisible(hwnd) and PROBE in title.value:
                found.append(hwnd)
            return True

        user32.EnumWindows(WNDENUMPROC(on_window), 0)
        if not found:
            if closed:
                return closed
            time.sleep(0.5)
            continue
        for hwnd in found:
            ok = [h for h, _c, _t, _r in children(hwnd) if user32.GetDlgCtrlID(h) == IDOK]
            if ok:
                click(ok[0])
        time.sleep(2)
        for hwnd in found:
            if user32.IsWindow(hwnd) and user32.IsWindowVisible(hwnd):
                pid = wintypes.DWORD()
                user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                subprocess.run(["taskkill", "/PID", str(pid.value), "/F"], capture_output=True)
            closed += 1
    return closed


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


def click(button):
    """Click a button by sending it the message a click sends; the mouse stays where it is."""
    user32.PostMessageW(button, BM_CLICK, 0, 0)


def picture(hwnd, path):
    """Save what the window shows, drawn by the window itself, as a PNG."""
    from PySide6.QtGui import QGuiApplication

    app = QGuiApplication.instance() or QGuiApplication([])
    screen = app.primaryScreen()
    screen.grabWindow(hwnd).save(path)


def run(mode, install, data, shot=None):
    """Answer the uninstaller's data form; True when the data folder ends as it should."""
    proc = subprocess.Popen(
        [os.path.join(install, "unins000.exe"), "/SUPPRESSMSGBOXES"],
        cwd=install,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"{mode}: asked to remove it, answered Yes: {answer_yes(time.time() + 60)}")
    dialog = find_dialog(time.time() + 120)
    if dialog is None:
        print(f"{mode}: DIALOG NEVER APPEARED (fail)")
        proc.wait(timeout=60)
        return False
    kids = children(dialog)
    texts = [(handle, t) for handle, _cls, t, _r in kids if t]
    print(f"{mode}: dialog up; controls: {[t for _c, t in texts]}")
    buttons = {t: h for h, _c, t, _r in kids if t in ("OK", "Cancel")}
    box = next((h for h, _c, t, _r in kids if t.startswith("Delete the")), None)
    if "OK" not in buttons or box is None:
        print(f"{mode}: MISSING CONTROLS (fail)")
        for handle in buttons.values():
            click(handle)  # answer anyway, keeping the data, so no window is left waiting
            break
        return False
    ticked = user32.SendMessageW(box, BM_GETCHECK, 0, 0) == BST_CHECKED
    print(f"{mode}: the box to delete data is ticked as the form opens: {ticked}")
    if shot:
        picture(dialog, shot)
    if mode == "delete":
        user32.SendMessageW(box, BM_CLICK, 0, 0)  # a click, so the form hears of it
        now = user32.SendMessageW(box, BM_GETCHECK, 0, 0) == BST_CHECKED
        print(f"{mode}: the box is ticked now: {now}")
    click(buttons["OK"])
    proc.wait(timeout=120)
    deadline = time.time() + 60
    while time.time() < deadline and os.path.isdir(install):
        time.sleep(0.5)
    if mode == "delete":  # the data goes after the program's own files: give it time
        deadline = time.time() + 30
        while time.time() < deadline and os.path.isdir(data):
            time.sleep(0.5)
    kept = os.path.isdir(data)
    print(f"{mode}: the closing message closed: {close_last_message(time.time() + 30) > 0}")
    print(f"{mode}: exited {proc.returncode}; data folder kept: {kept}")
    return not ticked and kept == (mode == "keep")


if __name__ == "__main__":
    ok = run(*sys.argv[1:5])
    sys.exit(0 if ok else 1)
