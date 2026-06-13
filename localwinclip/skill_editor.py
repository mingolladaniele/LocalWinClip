"""Tkinter dialogs for creating and managing custom skills."""

from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import Callable

from . import custom_skills, theme

OnSkillsChanged = Callable[[], None]


def _style_toplevel(window: tk.Toplevel) -> tk.Frame:
    window.configure(bg=theme.PANEL_BG)
    shell = tk.Frame(window, bg=theme.SHELL_BG, padx=12, pady=12)
    shell.pack(fill="both", expand=True)
    return shell


def _center_over_parent(window: tk.Toplevel, parent: tk.Misc, width: int, height: int) -> None:
    parent.update_idletasks()
    pw = parent.winfo_width()
    ph = parent.winfo_height()
    if pw > 1 and ph > 1 and parent.winfo_viewable():
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        x = px + max(0, (pw - width) // 2)
        y = py + max(0, (ph - height) // 2)
    else:
        sw = window.winfo_screenwidth()
        sh = window.winfo_screenheight()
        x = max(0, (sw - width) // 2)
        y = max(0, (sh - height) // 2)
    window.geometry(f"{width}x{height}+{x}+{y}")


class SkillFormDialog:
    """Form for creating or editing one custom skill."""

    def __init__(
        self,
        parent: tk.Misc,
        on_saved: OnSkillsChanged,
        record: custom_skills.CustomSkillRecord | None = None,
        on_closed: OnSkillsChanged | None = None,
    ) -> None:
        self.parent = parent
        self.on_saved = on_saved
        self.on_closed = on_closed
        self.record = record
        self.is_new = record is None
        self.window = tk.Toplevel(parent)
        self.window.withdraw()
        self.window.title("New skill" if self.is_new else "Edit skill")
        self.window.minsize(520, 460)
        if parent.winfo_viewable():
            self.window.transient(parent)
        self.window.protocol("WM_DELETE_WINDOW", self._close)
        shell = _style_toplevel(self.window)

        button_row = tk.Frame(shell, bg=theme.SHELL_BG)
        button_row.pack(side="bottom", fill="x", pady=(12, 0))

        tk.Button(
            button_row,
            text="Cancel",
            command=self._close,
            relief="flat",
            padx=12,
            pady=6,
            bg=theme.ROW_HIGHLIGHT,
            fg=theme.TEXT_BODY,
            activebackground=theme.WINDOW_BORDER,
            activeforeground=theme.TEXT_TITLE,
        ).pack(side="right", padx=(6, 0))

        save_label = "Add skill" if self.is_new else "Save"
        tk.Button(
            button_row,
            text=save_label,
            command=self._save,
            relief="flat",
            padx=12,
            pady=6,
            bg=theme.WINDOW_BORDER,
            fg=theme.TEXT_TITLE,
            activebackground=theme.ROW_HIGHLIGHT,
            activeforeground=theme.TEXT_TITLE,
        ).pack(side="right")

        body = tk.Frame(shell, bg=theme.SHELL_BG)
        body.pack(side="top", fill="both", expand=True)

        heading = "Create a custom skill" if self.is_new else "Edit custom skill"
        tk.Label(
            body,
            text=heading,
            font=theme.FONT_UI_BOLD,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_TITLE,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        self._add_field(body, "Title", required=True)
        self.title_input = self._last_entry

        self._add_field(body, "Description (optional)", required=False)
        self.description_input = self._last_entry

        tk.Label(
            body,
            text="Instructions *",
            font=theme.FONT_UI_SMALL,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(8, 2))

        tk.Label(
            body,
            text="Write what the AI should do. Your selected text is added automatically.",
            font=theme.FONT_UI_SMALL,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_HINT,
            anchor="w",
            wraplength=460,
            justify="left",
        ).pack(fill="x", pady=(0, 6))

        self.instructions_input = tk.Text(
            body,
            font=theme.FONT_OUTPUT,
            bg=theme.PANEL_BG,
            fg=theme.TEXT_BODY,
            relief="flat",
            height=7,
            wrap="word",
        )
        self.instructions_input.pack(fill="both", expand=True)

        if record:
            self.title_input.insert(0, record.title)
            self.description_input.insert(0, record.description)
            self.instructions_input.insert(
                "1.0", custom_skills.display_instructions(record.instructions)
            )

        _center_over_parent(self.window, parent, 540, 480)
        self.window.deiconify()
        self.window.attributes("-topmost", True)
        self.window.lift()
        self.window.grab_set()
        self.window.focus_force()
        self.title_input.focus_set()

    def _add_field(self, parent: tk.Frame, label: str, required: bool) -> None:
        suffix = " *" if required else ""
        tk.Label(
            parent,
            text=f"{label}{suffix}",
            font=theme.FONT_UI_SMALL,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_MUTED,
            anchor="w",
        ).pack(fill="x", pady=(4, 2))
        entry = tk.Entry(
            parent,
            font=theme.FONT_OUTPUT,
            bg=theme.PANEL_BG,
            fg=theme.TEXT_BODY,
            relief="flat",
            insertbackground=theme.TEXT_BODY,
        )
        entry.pack(fill="x")
        self._last_entry = entry

    def _close(self) -> None:
        try:
            self.window.grab_release()
        except Exception:
            pass
        if self.on_closed:
            self.on_closed()
        self.window.destroy()

    def _save(self) -> None:
        title = self.title_input.get()
        description = self.description_input.get()
        instructions = self.instructions_input.get("1.0", tk.END).strip()
        try:
            custom_skills.save_custom_skill(
                title=title,
                description=description,
                instructions=instructions,
                skill_id=self.record.id if self.record else None,
            )
        except ValueError as exc:
            messagebox.showerror("Invalid skill", str(exc), parent=self.window)
            return
        try:
            self.window.grab_release()
        except Exception:
            pass
        self.on_saved()
        self.window.destroy()


class ManageSkillsDialog:
    """List custom skills with edit and delete actions."""

    def __init__(self, parent: tk.Misc, on_changed: OnSkillsChanged) -> None:
        self.parent = parent
        self.on_changed = on_changed
        self.window = tk.Toplevel(parent)
        self.window.title("Custom skills")
        shell = _style_toplevel(self.window)

        tk.Label(
            shell,
            text="Your custom skills",
            font=theme.FONT_UI_BOLD,
            bg=theme.SHELL_BG,
            fg=theme.TEXT_TITLE,
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        self.list_frame = tk.Frame(shell, bg=theme.SHELL_BG)
        self.list_frame.pack(fill="both", expand=True)

        actions = tk.Frame(shell, bg=theme.SHELL_BG)
        actions.pack(fill="x", pady=(10, 0))

        tk.Button(
            actions,
            text="New skill",
            command=self._open_new,
            relief="flat",
            bg=theme.WINDOW_BORDER,
            fg=theme.TEXT_TITLE,
        ).pack(side="left")

        tk.Button(
            actions,
            text="Close",
            command=self.window.destroy,
            relief="flat",
            bg=theme.ROW_HIGHLIGHT,
            fg=theme.TEXT_BODY,
        ).pack(side="right")

        self._render_list()
        _center_over_parent(self.window, parent, 480, 360)

    def _render_list(self) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()

        records = custom_skills.load_custom_records()
        if not records:
            tk.Label(
                self.list_frame,
                text="No custom skills yet. Create one from the skill menu or here.",
                font=theme.FONT_UI_SMALL,
                bg=theme.SHELL_BG,
                fg=theme.TEXT_HINT,
                wraplength=420,
                justify="left",
            ).pack(anchor="w")
            return

        for record in records:
            row = tk.Frame(self.list_frame, bg=theme.ROW_HIGHLIGHT, padx=8, pady=6)
            row.pack(fill="x", pady=3)

            tk.Label(
                row,
                text=record.title,
                font=theme.FONT_UI_BOLD,
                bg=theme.ROW_HIGHLIGHT,
                fg=theme.TEXT_TITLE,
                anchor="w",
            ).pack(fill="x")

            if record.description:
                tk.Label(
                    row,
                    text=record.description,
                    font=theme.FONT_UI_SMALL,
                    bg=theme.ROW_HIGHLIGHT,
                    fg=theme.TEXT_MUTED,
                    anchor="w",
                ).pack(fill="x")

            buttons = tk.Frame(row, bg=theme.ROW_HIGHLIGHT)
            buttons.pack(fill="x", pady=(4, 0))

            tk.Button(
                buttons,
                text="Edit",
                command=lambda rec=record: self._open_edit(rec),
                relief="flat",
                bg=theme.WINDOW_BORDER,
                fg=theme.TEXT_TITLE,
            ).pack(side="left", padx=(0, 4))

            tk.Button(
                buttons,
                text="Delete",
                command=lambda rec=record: self._delete(rec),
                relief="flat",
                bg=theme.PANEL_BG,
                fg=theme.TEXT_BODY,
            ).pack(side="left")

    def _open_new(self) -> None:
        SkillFormDialog(self.window, on_saved=self._after_change)

    def _open_edit(self, record: custom_skills.CustomSkillRecord) -> None:
        SkillFormDialog(self.window, on_saved=self._after_change, record=record)

    def _delete(self, record: custom_skills.CustomSkillRecord) -> None:
        if not messagebox.askyesno(
            "Delete skill",
            f"Delete '{record.title}'?",
            parent=self.window,
        ):
            return
        custom_skills.delete_custom_skill(record.id)
        self._after_change()

    def _after_change(self) -> None:
        self.on_changed()
        self._render_list()


def open_new_skill_form(
    parent: tk.Misc,
    on_saved: OnSkillsChanged,
    on_closed: OnSkillsChanged | None = None,
) -> None:
    """Show the create-skill form."""
    SkillFormDialog(parent, on_saved=on_saved, on_closed=on_closed)


def open_manage_window(parent: tk.Misc, on_changed: OnSkillsChanged) -> None:
    """Show the custom-skill management window."""
    ManageSkillsDialog(parent, on_changed=on_changed)
