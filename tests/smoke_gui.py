"""Run with a display (xvfb-run on Linux). Drive actual Tk controls offline."""

import tempfile
import threading
import unittest
from unittest.mock import patch

from ytd import gui


class GuiTest(unittest.TestCase):
    def test_error_retry_cancel_success(self):
        errors = []
        actions = []
        worker_ready = threading.Event()
        root_class = gui.ctk.CTk
        test = self

        def fake_download(link, folder, height, audio, playlist, *, status, progress, cancelled):
            actions.append((link, folder, height, audio, playlist))
            if len(actions) == 1:
                raise PermissionError("Read-only destination")
            if len(actions) == 2:
                worker_ready.set()
                for _ in range(200):
                    if cancelled():
                        raise InterruptedError()
                    threading.Event().wait(0.05)
                raise TimeoutError()
            progress({"status": "downloading", "downloaded_bytes": 5, "total_bytes": 10})
            return "saved.mp3"

        class TestWindow(root_class):
            def mainloop(self):
                self.withdraw()
                button, = [w for w in self.winfo_children() if isinstance(w, gui.ctk.CTkButton)]
                status = [w for w in self.winfo_children() if isinstance(w, gui.ctk.CTkLabel)][-1]

                def check():
                    if status.cget("text") == "Download failed." and len(actions) == 1:
                        button.invoke()
                    elif worker_ready.is_set() and button.cget("text") == "Cancel":
                        worker_ready.clear()
                        button.invoke()
                    elif status.cget("text") == "Download cancelled." and len(actions) == 2:
                        button.invoke()
                    elif status.cget("text") == "Download completed.":
                        self.quit()
                        return
                    self.after(50, check)

                self.after(100, button.invoke)
                self.after(150, check)
                self.after(15000, self.quit)
                super().mainloop()
                try:
                    test.assertEqual(status.cget("text"), "Download completed.")
                    test.assertEqual(button.cget("text"), "Download")
                finally:
                    self.destroy()

            def report_callback_exception(self, _kind, value, _tb):
                errors.append(str(value))
                self.quit()

        with tempfile.TemporaryDirectory() as folder, patch.object(gui.ctk, "CTk", TestWindow), \
                patch.object(gui, "download", fake_download), \
                patch.object(gui, "check_for_updates_async"), \
                patch.object(gui.messagebox, "showerror", lambda title, msg: errors.append(msg)):
            gui.run_gui(url="youtu.be/test", folder=folder, quality="480", audio=True, playlist=True)
            self.assertEqual(actions, [("https://youtu.be/test", folder, "480", True, True)] * 3)
            self.assertEqual(errors, ["Read-only destination"])


if __name__ == "__main__":
    unittest.main()
