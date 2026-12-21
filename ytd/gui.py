"""
ytd/gui.py — Modern desktop GUI for YouTube Downloader powered by CustomTkinter.
"""

import os
import subprocess
import sys
from queue import Empty, SimpleQueue
from time import monotonic
from pathlib import Path
import threading
from tkinter import filedialog, messagebox

import customtkinter as ctk
from ytd.download import download, normalize_url
from ytd import __version__
from ytd.updater import (
    apply_update_and_restart,
    check_for_updates_async,
    download_update_stream,
)


def _open_linux(path):
    env = os.environ.copy()
    if getattr(sys, "frozen", False):
        # PyInstaller prepends its private libraries to the system search path.
        if "LD_LIBRARY_PATH_ORIG" in env:
            env["LD_LIBRARY_PATH"] = env["LD_LIBRARY_PATH_ORIG"]
        else:
            env.pop("LD_LIBRARY_PATH", None)
    subprocess.Popen(["xdg-open", path], env=env)


def open_media(filepath: str):
    """Open a media file with the operating system's default media player."""
    if not filepath or not os.path.exists(filepath):
        messagebox.showerror("File Not Found", "The downloaded media file could not be found.")
        return
    try:
        norm_path = os.path.abspath(os.path.normpath(filepath))
        if Path(norm_path).suffix.lower() not in {
            ".mp4", ".m4v", ".webm", ".mkv", ".mov", ".avi", ".flv", ".ts", ".ogg",
            ".mp3", ".m4a", ".opus", ".wav", ".aac", ".flac", ".oga", ".ogv",
        }:
            messagebox.showerror("Playback Error", "Use Open Folder to inspect this file type.")
            return
        if sys.platform == "win32":
            os.startfile(norm_path)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", norm_path])
        else:
            _open_linux(norm_path)
    except Exception as exc:
        messagebox.showerror("Playback Error", f"Unable to open media: {exc}")


def open_folder(filepath: str):
    """Open File Explorer with the downloaded file selected."""
    if not filepath or not os.path.exists(filepath):
        messagebox.showerror("File Not Found", "The downloaded media file could not be found.")
        return
    try:
        norm_path = os.path.abspath(os.path.normpath(filepath))
        if sys.platform == "win32":
            subprocess.Popen(["explorer", f"/select,{norm_path}"])
        elif sys.platform == "darwin":
            subprocess.Popen(["open", "-R", norm_path])
        else:
            _open_linux(os.path.dirname(norm_path))
    except Exception as exc:
        messagebox.showerror("Error", f"Unable to open destination folder: {exc}")


def _format_display_path(path: str, max_len: int = 40) -> str:
    """Format path for clean UI display with middle truncation if long."""
    if not path:
        return ""
    norm = os.path.abspath(os.path.normpath(path))
    if len(norm) <= max_len:
        return norm
    return norm[:15] + "..." + norm[-(max_len - 18):]


def run_gui(*, url="", quality="1080", audio=False, playlist=False, folder=None, check=False):
    # Use native Windows 11 system appearance (Dark or Light automatically)
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")

    root = ctk.CTk()
    root.title(f"YouTube Downloader (v{__version__})")
    root.geometry("510x480")
    root.resizable(False, False)

    from ytd.cli import _get_icon_path, get_default_download_dir

    default_dir = os.path.abspath(os.path.expanduser(folder)) if folder else get_default_download_dir()
    download_dir = {"path": default_dir}
    is_downloading = {"active": False}
    cancel_requested = threading.Event()
    closing = threading.Event()
    pending_update = {"path": ""}
    events = SimpleQueue()

    def process_events():
        while not closing.is_set():
            try:
                callback = events.get_nowait()
            except Empty:
                root.after(40, process_events)
                break
            callback()
    last_downloaded_file = {"path": ""}

    # Set window icon
    try:
        ico = _get_icon_path()
        if sys.platform == "win32" and ico and os.path.exists(ico):
            root.iconbitmap(ico)
    except Exception:
        pass

    # Thread-safe UI update helpers
    def set_status(text: str):
        events.put(lambda: status_label.configure(text=text))

    def set_progress(value: float):
        events.put(lambda: progress_bar.set(max(0.0, min(1.0, value / 100.0))))

    def set_action_btn(text: str, state: str = "normal"):
        color = "#dc2626" if text == "Cancel" else ("#0067c0" if text == "Download" else "#64748b")
        hover = "#ef4444" if text == "Cancel" else "#1975c5"
        events.put(lambda: action_btn.configure(text=text, state=state, fg_color=color, hover_color=hover))

    def show_play_btn(is_audio: bool = False):
        btn_text = "▶ Play Audio" if is_audio else "▶ Play Video"
        def _show():
            play_btn.configure(text=btn_text)
            completed_frame.pack(after=status_label, pady=(4, 10))
        events.put(_show)

    def hide_play_btn():
        events.put(lambda: completed_frame.pack_forget())

    def show_error(title: str, message: str):
        events.put(lambda: messagebox.showerror(title, message))

    # In-app self-update banner
    def show_update_banner(tag_name: str, download_url: str, expected_hash: str):
        def _build():
            banner = ctk.CTkFrame(root, height=36, corner_radius=0, fg_color=("#0f172a", "#0f172a"))
            banner.pack(side="bottom", fill="x")

            is_frozen = getattr(sys, "frozen", False)
            text_var = ctk.StringVar(value=f"Update available ({tag_name})")
            lbl = ctk.CTkLabel(
                banner,
                textvariable=text_var,
                text_color="#f1f5f9",
                font=("Segoe UI", 12),
            )
            lbl.pack(side="left", padx=14, pady=4)

            def on_update_click():
                if is_downloading["active"]:
                    messagebox.showinfo("Update", "Finish or cancel the current download first.")
                    return
                if pending_update["path"]:
                    try:
                        apply_update_and_restart(pending_update["path"])
                    except OSError as exc:
                        if not Path(pending_update["path"]).exists():
                            pending_update["path"] = ""
                            update_btn.configure(text="Retry")
                        show_error("Update failed", str(exc))
                    return

                if not is_frozen:
                    import webbrowser
                    webbrowser.open("https://github.com/jayantpatel06/ytd/releases")
                    return

                update_btn.configure(state="disabled")
                text_var.set("Downloading update... 0%")

                def on_progress(pct: float):
                    if closing.is_set():
                        raise InterruptedError("Window closed")
                    events.put(lambda: text_var.set(f"Downloading update... {pct:.0f}%"))

                def on_complete(temp_path: str):
                    pending_update["path"] = temp_path
                    if closing.is_set():
                        Path(temp_path).unlink(missing_ok=True)
                        return
                    events.put(lambda: text_var.set(f"Version {tag_name} ready."))
                    events.put(
                        lambda: update_btn.configure(
                            text="Restart Now",
                            state="normal",
                            fg_color="#10b981",
                            hover_color="#059669",
                        ),
                    )

                def on_err(_err_msg: str):
                    show_error("Update failed", _err_msg)
                    events.put(lambda: text_var.set("Update failed."))
                    events.put(lambda: update_btn.configure(text="Retry", state="normal"))

                threading.Thread(
                    target=download_update_stream,
                    args=(download_url, expected_hash, on_progress, on_complete, on_err),
                    daemon=True,
                ).start()

            btn_label = "Update" if is_frozen else "View"
            update_btn = ctk.CTkButton(
                banner,
                text=btn_label,
                width=72,
                height=26,
                corner_radius=6,
                font=("Segoe UI", 11, "bold"),
                command=on_update_click,
            )
            update_btn.pack(side="right", padx=14, pady=4)

        events.put(_build)

    def on_play_click():
        target = last_downloaded_file.get("path")
        if not target or not os.path.exists(target):
            messagebox.showerror("File Not Found", "The downloaded media file could not be found.")
            return
        open_media(target)

    def on_open_folder_click():
        target = last_downloaded_file.get("path")
        if not target or not os.path.exists(target):
            messagebox.showerror("File Not Found", "The downloaded media file could not be found.")
            return
        open_folder(target)

    def on_paste_click():
        try:
            text = root.clipboard_get()
            if text:
                url_entry.delete(0, "end")
                url_entry.insert(0, text.strip())
        except Exception:
            pass

    def on_action_click():
        if is_downloading["active"]:
            cancel_requested.set()
            set_status("Cancelling after the current operation...")
            set_action_btn("Cancelling...", state="disabled")
            return

        try:
            link = normalize_url(url_entry.get())
        except ValueError as exc:
            messagebox.showerror("Invalid link", str(exc))
            return
        # Read all Tk variables on the GUI thread before starting the worker.
        args = (link, download_dir["path"], quality_var.get(), audio_only_var.get(), playlist_var.get())
        is_downloading["active"] = True
        cancel_requested.clear()
        hide_play_btn()
        last_downloaded_file["path"] = ""
        set_progress(0)
        set_status("Starting download...")
        set_action_btn("Cancel")
        threading.Thread(target=perform_download, args=args, daemon=True).start()

    def perform_download(link, out_dir, height, is_audio, include_playlist):
        last_refresh = 0

        def progress_hook(data):
            nonlocal last_refresh
            if cancel_requested.is_set():
                raise RuntimeError("Download cancelled.")
            if data.get("status") == "finished":
                set_status("Processing media...")
            elif data.get("status") == "downloading" and monotonic() - last_refresh >= 0.1:
                last_refresh = monotonic()
                total = data.get("total_bytes") or data.get("total_bytes_estimate")
                speed = data.get("_speed_str", "")
                eta = data.get("_eta_str", "")
                if total:
                    pct = min(100, (data.get("downloaded_bytes") or 0) / total * 100)
                    set_progress(pct)
                    set_status(f"Downloading... {pct:.1f}%  {speed}  ETA {eta}")
                else:
                    set_status(f"Downloading... {speed}")

        try:
            file = download(link, out_dir, height, is_audio, include_playlist,
                            status=set_status, progress=progress_hook, cancelled=cancel_requested.is_set)
            events.put(lambda: last_downloaded_file.update(path=str(file)))
            show_play_btn(is_audio)
            set_progress(100)
            set_status("Download completed.")
        except Exception as exc:
            set_progress(0)
            if cancel_requested.is_set():
                set_status("Download cancelled.")
            else:
                err_msg = str(exc).removeprefix("ERROR:").strip()
                show_error("Download Failed", err_msg or "Check your connection and try again.")
                set_status("Download failed.")
        finally:
            events.put(lambda: is_downloading.update(active=False))
            set_action_btn("Download")

    def choose_directory():
        initial = (
            download_dir["path"]
            if (download_dir["path"] and os.path.isdir(download_dir["path"]))
            else get_default_download_dir()
        )
        path = filedialog.askdirectory(title="Choose download folder", initialdir=initial)
        if path:
            norm_path = os.path.abspath(os.path.normpath(path))
            download_dir["path"] = norm_path
            dir_label.configure(text=_format_display_path(norm_path))

    def on_window_close():
        if is_downloading["active"] and not messagebox.askyesno(
            "Download in progress", "Cancel the download and close the app?"
        ):
            return
        closing.set()
        cancel_requested.set()
        if pending_update["path"]:
            try:
                Path(pending_update["path"]).unlink(missing_ok=True)
            except OSError:
                pass
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", on_window_close)

    # Header / Title
    title_label = ctk.CTkLabel(
        root, text="YouTube Downloader", font=("Segoe UI", 20, "bold")
    )
    title_label.pack(pady=(18, 2))

    subtitle_label = ctk.CTkLabel(
        root,
        text="Fast video & audio downloader powered by yt-dlp",
        font=("Segoe UI", 11),
        text_color=("gray50", "gray70"),
    )
    subtitle_label.pack(pady=(0, 14))

    # URL Input row (with Paste button)
    url_frame = ctk.CTkFrame(root, fg_color="transparent")
    url_frame.pack(pady=4, padx=26, fill="x")

    url_entry = ctk.CTkEntry(
        url_frame,
        placeholder_text="Paste video or playlist link...",
        height=38,
        corner_radius=8,
        font=("Segoe UI", 12),
    )
    url_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

    if url:
        url_entry.insert(0, url)

    paste_btn = ctk.CTkButton(
        url_frame,
        text="Paste",
        width=70,
        height=38,
        corner_radius=8,
        font=("Segoe UI", 12, "bold"),
        command=on_paste_click,
    )
    paste_btn.pack(side="right")

    # Options row (Quality, Audio Only, Playlist)
    opt_frame = ctk.CTkFrame(root, fg_color="transparent")
    opt_frame.pack(pady=6, padx=26, fill="x")

    q_label = ctk.CTkLabel(opt_frame, text="Quality:", font=("Segoe UI", 12))
    q_label.pack(side="left", padx=(0, 6))

    quality_var = ctk.StringVar(value=quality)
    quality_dd = ctk.CTkComboBox(
        opt_frame,
        variable=quality_var,
        values=["360", "480", "720", "1080", "1440", "2160"],
        width=92,
        height=30,
        corner_radius=6,
        state="readonly",
    )
    quality_dd.pack(side="left", padx=(0, 16))

    def on_audio_only_toggle():
        if audio_only_var.get():
            quality_dd.configure(state="disabled")
        else:
            quality_dd.configure(state="readonly")

    audio_only_var = ctk.BooleanVar(value=audio)
    audio_cb = ctk.CTkCheckBox(
        opt_frame,
        text="Audio only (MP3)",
        variable=audio_only_var,
        command=on_audio_only_toggle,
        corner_radius=4,
        font=("Segoe UI", 12),
    )
    audio_cb.pack(side="left", padx=(0, 12))

    on_audio_only_toggle()
    playlist_var = ctk.BooleanVar(value=playlist)
    playlist_cb = ctk.CTkCheckBox(
        opt_frame,
        text="Download playlist",
        variable=playlist_var,
        corner_radius=4,
        font=("Segoe UI", 12),
    )
    playlist_cb.pack(side="left")

    # Destination directory row
    dir_frame = ctk.CTkFrame(root, fg_color="transparent")
    dir_frame.pack(pady=4, padx=26, fill="x")

    browse_btn = ctk.CTkButton(
        dir_frame,
        text="Browse...",
        width=85,
        height=30,
        corner_radius=6,
        font=("Segoe UI", 11),
        command=choose_directory,
    )
    browse_btn.pack(side="left", padx=(0, 10))

    dir_label = ctk.CTkLabel(
        dir_frame,
        text=_format_display_path(download_dir["path"]),
        font=("Segoe UI", 11),
        text_color=("gray50", "gray70"),
    )
    dir_label.pack(side="left")

    # Primary Action Button
    action_btn = ctk.CTkButton(
        root,
        text="Download",
        width=200,
        height=40,
        corner_radius=8,
        font=("Segoe UI", 13, "bold"),
        command=on_action_click,
    )
    action_btn.pack(pady=12)

    # Progress bar and status
    progress_bar = ctk.CTkProgressBar(root, width=448, height=8, corner_radius=4)
    progress_bar.set(0)
    progress_bar.pack(pady=(0, 6))

    status_label = ctk.CTkLabel(
        root, text="Ready", font=("Segoe UI", 12), text_color=("gray40", "gray60")
    )
    status_label.pack(pady=(0, 4))

    # Completed actions (Play & Open Folder)
    completed_frame = ctk.CTkFrame(root, fg_color="transparent")

    play_btn = ctk.CTkButton(
        completed_frame,
        text="▶ Play Video",
        width=140,
        height=36,
        corner_radius=8,
        fg_color="#10b981",
        hover_color="#059669",
        font=("Segoe UI", 12, "bold"),
        command=on_play_click,
    )
    play_btn.pack(side="left", padx=8)

    folder_btn = ctk.CTkButton(
        completed_frame,
        text="📁 Open Folder",
        width=140,
        height=36,
        corner_radius=8,
        fg_color=("gray85", "gray30"),
        hover_color=("gray75", "gray40"),
        text_color=("gray10", "gray95"),
        font=("Segoe UI", 12, "bold"),
        command=on_open_folder_click,
    )
    folder_btn.pack(side="left", padx=8)

    if check:
        root.withdraw()
        root.update_idletasks()
        root.destroy()
        return

    root.after(40, process_events)
    # Background update check (non-blocking)
    threading.Thread(
        target=check_for_updates_async,
        args=(__version__, show_update_banner),
        daemon=True,
    ).start()

    root.mainloop()


if __name__ == "__main__":
    run_gui()
