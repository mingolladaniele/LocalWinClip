"""Hotkey listener, skill menu popup, and application entry point."""

from __future__ import annotations

import logging
import os
import sys
import threading
import tkinter as tk
from tkinter import messagebox
from typing import Callable, Optional

import keyboard
import pyperclip

from . import capture, llm, registry, skill_editor, single_instance, startup, systray
from .registry import SkillEntry
from .settings import APP_ROOT, ERROR_PREFIX, HOTKEY_MENU
from . import theme

_IS_WINDOWS = sys.platform == "win32"
_IS_FROZEN = getattr(sys, "frozen", False)

if _IS_WINDOWS:
    import ctypes

    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def _configure_logging() -> None:
    if not _IS_FROZEN:
        return
    log_path = os.path.join(APP_ROOT, "app.log")
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )


def _log_ready_message() -> None:
    lines = [
        "[LocalWinClip] Ready.",
        f"  {HOTKEY_MENU}: Open skill menu",
    ]
    for skill in registry.list_skills():
        lines.append(f"  - {skill.title}: {skill.description}")

    if _IS_FROZEN:
        logging.info("\n".join(lines))
    else:
        for line in lines:
            print(line)


class SkillMenuPopup:
    """Floating menu for choosing a skill and reviewing its output."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.window: Optional[tk.Toplevel] = None
        self.shell: Optional[tk.Frame] = None
        self.output_view: Optional[tk.Text] = None
        self.menu_panel: Optional[tk.Frame] = None
        self.footer_hint: Optional[tk.Label] = None
        self.pending_output = ""
        self.output_ready = False
        self.busy = False
        self.selection_text = ""
        self.available_skills: list[SkillEntry] = []
        self.highlight_index = 0
        self.menu_rows: list[tk.Frame] = []
        self.show_new_skill_row = False
        self._focus_generation = 0
        self._menu_keys_bound = False

    def present_menu(self, selection_text: str) -> None:
        """Show the skill picker for ``selection_text``."""
        self.selection_text = selection_text
        self.available_skills = registry.list_skills()
        self.show_new_skill_row = True
        self.highlight_index = 0
        self.output_ready = False
        self.pending_output = ""
        self.busy = False
        self._ensure_window()
        self._switch_to_menu()

    def present_error(self, message: str) -> None:
        """Display a non-result message in the popup."""
        self._ensure_window()
        self.output_ready = False
        self.pending_output = ""
        self._show_output(message)

    def invoke_skill(self, handler: Callable[[str], str], selection_text: str) -> None:
        """Run ``handler`` on a worker thread and show the result."""
        self._ensure_window()
        self.output_ready = False
        self.pending_output = ""
        self.busy = True
        self._show_output("Processing...")

        def worker() -> None:
            try:
                if not llm.is_model_ready():

                    def report_progress(status: str) -> None:
                        self.root.after(0, lambda msg=status: self._show_output(msg))

                    llm._ensure_model_loaded(on_progress=report_progress)

                outcome = handler(selection_text)
                self.busy = False
                if outcome and not outcome.startswith(ERROR_PREFIX):
                    self.pending_output = outcome
                    self.output_ready = True
                    self.root.after(0, lambda: self._show_output(outcome))
                else:
                    fallback = outcome or "Empty result."
                    self.root.after(0, lambda: self._show_output(fallback))
            except Exception as exc:
                self.busy = False
                self.root.after(0, lambda: self._show_output(f"Error: {exc}"))

        threading.Thread(target=worker, daemon=True).start()

    def _ensure_window(self) -> None:
        if self.window:
            self.window.deiconify()
            self.window.lift()
            self._steal_focus()
            return

        self.window = tk.Toplevel(self.root)
        self.window.title("LocalWinClip")
        self.window.overrideredirect(True)
        self.window.configure(bg=theme.PANEL_BG)

        border = tk.Frame(self.window, bg=theme.WINDOW_BORDER, padx=1, pady=1)
        border.pack(fill="both", expand=True)
        self.shell = tk.Frame(border, bg=theme.SHELL_BG)
        self.shell.pack(fill="both", expand=True)

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        popup_width = max(560, int(screen_width * 0.4))
        origin_x = (screen_width - popup_width) // 2
        origin_y = int(screen_height * 0.3)
        self.window.geometry(f"{popup_width}x220+{origin_x}+{origin_y}")

        self.menu_panel = tk.Frame(self.shell, bg=theme.SHELL_BG)
        self.menu_panel.pack(fill="both", expand=True, padx=10, pady=10)

        self.output_view = tk.Text(
            self.shell,
            font=theme.FONT_OUTPUT,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_BODY,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            wrap="word",
            height=8,
        )

        self.footer_hint = tk.Label(
            self.shell,
            text="Up/Down: select   Enter: run   N: new skill   Esc: close",
            font=theme.FONT_UI_SMALL,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_HINT,
        )
        self.footer_hint.pack(pady=(0, 6))

        self.window.bind("<Return>", self._handle_enter)
        self.window.bind("<Escape>", lambda _event: self._dismiss())
        self.window.bind("n", self._open_new_skill_form)
        self.window.bind("N", self._open_new_skill_form)
        self.window.attributes("-topmost", True)
        self.window.after(300, lambda: self.window.attributes("-topmost", False))
        self._steal_focus()

    def _show_output(self, text: str) -> None:
        self._ensure_window()
        self._unbind_menu_navigation()
        self.menu_panel.pack_forget()
        self.output_view.pack(fill="both", expand=True, padx=10, pady=10)
        self.footer_hint.config(text="Enter: copy and close   Esc: close")
        self.output_view.config(state="normal")
        self.output_view.delete("1.0", tk.END)
        self.output_view.insert("1.0", text)
        self.output_view.config(state="disabled")

    def _switch_to_menu(self) -> None:
        self.output_view.pack_forget()
        self.menu_panel.pack(fill="both", expand=True, padx=10, pady=10)
        self.footer_hint.config(
            text="Up/Down: select   Enter: run   N: new skill   Esc: close"
        )
        self._draw_menu_rows()
        self._resize_menu_window()
        self._bind_menu_navigation()
        self._steal_focus()

    def _bind_menu_navigation(self) -> None:
        if self._menu_keys_bound:
            return
        self.root.bind_all("<Key-Down>", self._handle_menu_key, add="+")
        self.root.bind_all("<Key-Up>", self._handle_menu_key, add="+")
        self._menu_keys_bound = True

    def _unbind_menu_navigation(self) -> None:
        if not self._menu_keys_bound:
            return
        self.root.unbind_all("<Key-Down>")
        self.root.unbind_all("<Key-Up>")
        self._menu_keys_bound = False

    def _handle_menu_key(self, event) -> str | None:
        if not self.window or not self.window.winfo_viewable():
            return None
        if self.output_ready or self.busy or not self.menu_rows:
            return None
        if event.keysym == "Down":
            self._move_highlight_down(event)
            return "break"
        if event.keysym == "Up":
            self._move_highlight_up(event)
            return "break"
        return None

    def _menu_row_count(self) -> int:
        count = len(self.available_skills)
        if self.show_new_skill_row:
            count += 1
        return count

    def _is_new_skill_row(self, index: int) -> bool:
        return self.show_new_skill_row and index == len(self.available_skills)

    def _draw_menu_rows(self) -> None:
        for row in self.menu_rows:
            row.destroy()
        self.menu_rows = []

        for index, skill in enumerate(self.available_skills):
            self._add_skill_row(
                index=index,
                title=skill.title,
                description=skill.description,
                on_click=lambda idx=index: self._pick_skill(idx),
            )

        if self.show_new_skill_row:
            new_index = len(self.available_skills)
            self._add_skill_row(
                index=new_index,
                title="+ New skill",
                description="Create a custom skill with your own instructions.",
                on_click=self._open_new_skill_form,
                title_font=theme.FONT_UI_BOLD,
            )

        self._refresh_highlight()

    def _add_skill_row(
        self,
        index: int,
        title: str,
        description: str,
        on_click: Callable[[], None],
        title_font: tuple = theme.FONT_UI_BOLD,
    ) -> None:
        row = tk.Frame(self.menu_panel, bg=theme.SHELL_BG, cursor="hand2")
        row.pack(fill="x", pady=2)

        title_label = tk.Label(
            row,
            text=title,
            font=title_font,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_TITLE,
            anchor="w",
        )
        title_label.pack(fill="x")

        detail_label = tk.Label(
            row,
            text=description,
            font=theme.FONT_UI_SMALL,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_MUTED,
            anchor="w",
            justify="left",
            wraplength=max(480, int(self.root.winfo_screenwidth() * 0.4) - 80),
        )
        detail_label.pack(fill="x")

        row.bind("<Button-1>", lambda _event, action=on_click: self._handle_row_click(action))
        title_label.bind("<Button-1>", lambda _event, action=on_click: self._handle_row_click(action))
        detail_label.bind("<Button-1>", lambda _event, action=on_click: self._handle_row_click(action))
        self.menu_rows.append(row)

    def _handle_row_click(self, action: Callable[[], None]) -> None:
        self._cancel_focus_steal()
        action()
        if self.window and self.window.winfo_viewable():
            self.window.focus_force()

    def _refresh_highlight(self) -> None:
        for index, row in enumerate(self.menu_rows):
            bg_color = theme.ROW_HIGHLIGHT if index == self.highlight_index else theme.SHELL_BG
            row.config(bg=bg_color)
            for child in row.winfo_children():
                child.config(bg=bg_color)

    def _move_highlight_down(self, _event) -> None:
        if self.output_ready or not self.menu_rows:
            return
        row_count = self._menu_row_count()
        self.highlight_index = (self.highlight_index + 1) % row_count
        self._refresh_highlight()

    def _move_highlight_up(self, _event) -> None:
        if self.output_ready or not self.menu_rows:
            return
        row_count = self._menu_row_count()
        self.highlight_index = (self.highlight_index - 1) % row_count
        self._refresh_highlight()

    def _pick_skill(self, index: int) -> None:
        self.highlight_index = index
        self._refresh_highlight()
        self._launch_highlighted_skill()

    def _resize_menu_window(self) -> None:
        if not self.window:
            return
        self.menu_panel.update_idletasks()
        self.footer_hint.update_idletasks()
        content_height = self.menu_panel.winfo_reqheight()
        footer_height = self.footer_hint.winfo_reqheight()
        chrome_padding = 44
        menu_height = max(140, content_height + footer_height + chrome_padding)
        screen_width = self.root.winfo_screenwidth()
        popup_width = max(560, int(screen_width * 0.4))
        screen_height = self.root.winfo_screenheight()
        origin_x = (screen_width - popup_width) // 2
        origin_y = int(screen_height * 0.3)
        self.window.geometry(f"{popup_width}x{menu_height}+{origin_x}+{origin_y}")

    def _open_new_skill_form(self, _event=None) -> None:
        if self.window is None:
            self._ensure_window()

        self._cancel_focus_steal()
        self._unbind_menu_navigation()

        def restore_menu() -> None:
            if self.selection_text:
                self.present_menu(self.selection_text)

        self.window.withdraw()
        skill_editor.open_new_skill_form(
            self.root,
            on_saved=restore_menu,
            on_closed=restore_menu,
        )

    def _launch_highlighted_skill(self) -> None:
        if self._is_new_skill_row(self.highlight_index):
            self._open_new_skill_form()
            return

        if not self.available_skills:
            self.present_error("No skills available.")
            return

        chosen = self.available_skills[self.highlight_index]
        self.invoke_skill(chosen.execute, self.selection_text)

    def _handle_enter(self, _event) -> None:
        if self.output_ready and self.pending_output:
            pyperclip.copy(self.pending_output)
            self._dismiss()
            return

        if self.busy:
            return

        self._launch_highlighted_skill()

    def _dismiss(self) -> None:
        self._cancel_focus_steal()
        self._unbind_menu_navigation()
        if self.window:
            self.window.withdraw()

    def _cancel_focus_steal(self) -> None:
        self._focus_generation += 1

    def _steal_focus(self, attempt: int = 0, generation: int | None = None) -> None:
        if not self.window:
            return
        if generation is None:
            self._focus_generation += 1
            generation = self._focus_generation
        if generation != self._focus_generation:
            return
        if not self.window.winfo_viewable():
            return
        if _IS_WINDOWS:
            try:
                hwnd = int(self.window.wm_frame(), 16)
                foreground = ctypes.windll.user32.GetForegroundWindow()
                fg_thread = ctypes.windll.user32.GetWindowThreadProcessId(foreground, None)
                self_thread = ctypes.windll.kernel32.GetCurrentThreadId()
                ctypes.windll.user32.AttachThreadInput(fg_thread, self_thread, True)
                ctypes.windll.user32.SetForegroundWindow(hwnd)
                ctypes.windll.user32.BringWindowToTop(hwnd)
                ctypes.windll.user32.AttachThreadInput(fg_thread, self_thread, False)
            except Exception:
                pass
        self.window.focus_force()
        if attempt < 3:
            self.window.after(
                80, lambda: self._steal_focus(attempt + 1, generation)
            )


def main() -> None:
    """Start LocalWinClip: tray icon, hotkey listener, and Tk event loop."""
    if not single_instance.acquire_single_instance():
        root = tk.Tk()
        root.withdraw()
        messagebox.showinfo(
            "LocalWinClip",
            "LocalWinClip is already running.\n\n"
            "Look for its icon in the system tray near the clock.",
            parent=root,
        )
        root.destroy()
        return

    _configure_logging()
    root = tk.Tk()
    root.withdraw()
    popup = SkillMenuPopup(root)

    def open_skill_menu() -> None:
        text = capture.grab_selection()
        if not text:
            popup.present_error("No text selected.")
            return
        popup.present_menu(text)

    def open_manage_skills() -> None:
        skill_editor.open_manage_window(root, on_changed=lambda: None)

    def shutdown_app() -> None:
        popup._dismiss()
        keyboard.unhook_all()
        systray.request_stop()
        root.quit()

    keyboard.add_hotkey(HOTKEY_MENU, lambda: root.after(0, open_skill_menu))
    systray.launch_tray(
        on_quit=lambda: root.after(0, shutdown_app),
        on_manage_skills=lambda: root.after(0, open_manage_skills),
    )

    if _IS_FROZEN:
        root.after(200, lambda: startup.show_startup_notice(root))

    _log_ready_message()
    try:
        root.mainloop()
    finally:
        keyboard.unhook_all()
        systray.request_stop()
        root.destroy()
        sys.exit(0)


if __name__ == "__main__":
    main()
