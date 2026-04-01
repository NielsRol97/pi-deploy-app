from __future__ import annotations

import queue
import shlex
import tkinter as tk
from tkinter import messagebox, ttk

from .process_runner import ProcessRunner
from .profiles import delete_profile, load_profiles, save_profile
from .viewmodels import DeployFormData, DeployViewModel


class DeployGUI(tk.Tk):
    BG = "#0f172a"
    PANEL = "#111827"
    PANEL_ALT = "#1f2937"
    SURFACE = "#0b1220"
    BORDER = "#243041"
    TEXT = "#e5e7eb"
    MUTED = "#94a3b8"
    ACCENT = "#3b82f6"
    ACCENT_HOVER = "#2563eb"
    SUCCESS = "#22c55e"
    WARNING = "#f59e0b"
    ERROR = "#ef4444"
    INPUT_BG = "#0f172a"
    INPUT_FG = "#f8fafc"

    FONT_FAMILY = "Segoe UI"

    def __init__(self) -> None:
        super().__init__()

        self.title("Pi Deploy")
        self.geometry("1280x820")
        self.minsize(1120, 740)
        self.configure(bg=self.BG)

        self.viewmodel = DeployViewModel(script_name="main.py")
        self.runner = ProcessRunner()
        self.log_queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.is_running = False

        self.vars = {
            "profile_name": tk.StringVar(),
            "project_name": tk.StringVar(),
            "local_path": tk.StringVar(value=r"D:\Desktop\projects\webshop-project\back-end"),
            "host": tk.StringVar(value="rpi"),
            "host_ip": tk.StringVar(value="192.168.2.96"),
            "template_dir": tk.StringVar(value="/opt/pi-webserver"),
            "http_port": tk.StringVar(),
            "db_port": tk.StringVar(),
            "pma_port": tk.StringVar(),
            "mailpit_ui_port": tk.StringVar(),
            "mailpit_smtp_port": tk.StringVar(),
            "skip_migrate": tk.BooleanVar(value=False),
        }

        self.profile_names: list[str] = []

        self._configure_style()
        self._build_ui()
        self._refresh_profiles()
        self.after(100, self._drain_log_queue)

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        style.theme_use("clam")

        self.option_add("*Font", (self.FONT_FAMILY, 10))
        self.option_add("*TCombobox*Listbox.background", self.PANEL_ALT)
        self.option_add("*TCombobox*Listbox.foreground", self.TEXT)
        self.option_add("*TCombobox*Listbox.selectBackground", self.ACCENT)
        self.option_add("*TCombobox*Listbox.selectForeground", self.TEXT)

        style.configure(".", background=self.BG, foreground=self.TEXT)

        style.configure(
            "App.TFrame",
            background=self.BG,
        )

        style.configure(
            "Card.TFrame",
            background=self.PANEL,
            relief="flat",
            borderwidth=1,
        )

        style.configure(
            "InnerCard.TFrame",
            background=self.PANEL_ALT,
            relief="flat",
            borderwidth=0,
        )

        style.configure(
            "Title.TLabel",
            background=self.BG,
            foreground=self.TEXT,
            font=(self.FONT_FAMILY, 22, "bold"),
        )

        style.configure(
            "Subtitle.TLabel",
            background=self.BG,
            foreground=self.MUTED,
            font=(self.FONT_FAMILY, 10),
        )

        style.configure(
            "Section.TLabel",
            background=self.PANEL,
            foreground=self.TEXT,
            font=(self.FONT_FAMILY, 12, "bold"),
        )

        style.configure(
            "Field.TLabel",
            background=self.PANEL,
            foreground=self.MUTED,
            font=(self.FONT_FAMILY, 10),
        )

        style.configure(
            "Hint.TLabel",
            background=self.PANEL_ALT,
            foreground=self.MUTED,
            font=(self.FONT_FAMILY, 9),
        )

        style.configure(
            "Status.TLabel",
            background=self.SURFACE,
            foreground=self.MUTED,
            font=(self.FONT_FAMILY, 10),
            padding=(12, 8),
        )

        style.configure(
            "TSeparator",
            background=self.BORDER,
        )

        style.configure(
            "Modern.TEntry",
            fieldbackground=self.INPUT_BG,
            foreground=self.INPUT_FG,
            bordercolor=self.BORDER,
            lightcolor=self.BORDER,
            darkcolor=self.BORDER,
            insertcolor=self.INPUT_FG,
            padding=(10, 8),
            relief="flat",
        )

        style.map(
            "Modern.TEntry",
            bordercolor=[("focus", self.ACCENT)],
            lightcolor=[("focus", self.ACCENT)],
            darkcolor=[("focus", self.ACCENT)],
        )

        style.configure(
            "Modern.TCombobox",
            fieldbackground=self.INPUT_BG,
            background=self.INPUT_BG,
            foreground=self.INPUT_FG,
            arrowcolor=self.TEXT,
            bordercolor=self.BORDER,
            lightcolor=self.BORDER,
            darkcolor=self.BORDER,
            padding=(8, 6),
        )

        style.map(
            "Modern.TCombobox",
            bordercolor=[("focus", self.ACCENT)],
            lightcolor=[("focus", self.ACCENT)],
            darkcolor=[("focus", self.ACCENT)],
        )

        style.configure(
            "Modern.TCheckbutton",
            background=self.PANEL,
            foreground=self.TEXT,
            font=(self.FONT_FAMILY, 10),
        )

        style.map(
            "Modern.TCheckbutton",
            background=[("active", self.PANEL)],
            foreground=[("active", self.TEXT)],
        )

        style.configure(
            "Primary.TButton",
            background=self.ACCENT,
            foreground="white",
            borderwidth=0,
            focusthickness=0,
            focuscolor=self.ACCENT,
            padding=(14, 10),
            font=(self.FONT_FAMILY, 10, "bold"),
        )

        style.map(
            "Primary.TButton",
            background=[
                ("active", self.ACCENT_HOVER),
                ("disabled", "#334155"),
            ],
            foreground=[
                ("disabled", "#94a3b8"),
            ],
        )

        style.configure(
            "Secondary.TButton",
            background=self.PANEL_ALT,
            foreground=self.TEXT,
            borderwidth=0,
            focusthickness=0,
            focuscolor=self.PANEL_ALT,
            padding=(14, 10),
            font=(self.FONT_FAMILY, 10, "bold"),
        )

        style.map(
            "Secondary.TButton",
            background=[
                ("active", "#334155"),
                ("disabled", "#1e293b"),
            ],
            foreground=[
                ("disabled", "#64748b"),
            ],
        )

        style.configure(
            "Danger.TButton",
            background="#7f1d1d",
            foreground="white",
            borderwidth=0,
            focusthickness=0,
            focuscolor="#7f1d1d",
            padding=(14, 10),
            font=(self.FONT_FAMILY, 10, "bold"),
        )

        style.map(
            "Danger.TButton",
            background=[
                ("active", "#991b1b"),
                ("disabled", "#3f1d1d"),
            ],
            foreground=[
                ("disabled", "#cbd5e1"),
            ],
        )

        style.configure(
            "Vertical.TScrollbar",
            background=self.PANEL_ALT,
            troughcolor=self.SURFACE,
            bordercolor=self.SURFACE,
            arrowcolor=self.TEXT,
            gripcount=0,
        )

    def _build_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        header = ttk.Frame(self, style="App.TFrame", padding=(24, 22, 24, 12))
        header.grid(row=0, column=0, sticky="ew")
        header.columnconfigure(0, weight=1)

        ttk.Label(
            header,
            text="Laravel → Raspberry Pi Deploy",
            style="Title.TLabel",
        ).grid(row=0, column=0, sticky="w")

        ttk.Label(
            header,
            text="Same deploy engine. Less terminal drama. Slightly more dignity.",
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(6, 0))

        shell = ttk.Frame(self, style="App.TFrame", padding=(24, 8, 24, 16))
        shell.grid(row=1, column=0, sticky="nsew")
        shell.columnconfigure(0, weight=4)
        shell.columnconfigure(1, weight=5)
        shell.rowconfigure(0, weight=1)

        left = ttk.Frame(shell, style="Card.TFrame", padding=18)
        right = ttk.Frame(shell, style="Card.TFrame", padding=18)

        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        shell.rowconfigure(0, weight=1)

        self._build_form(left)
        self._build_output_panel(right)
        self._build_status_bar()

    def _build_status_bar(self) -> None:
        self.status_var = tk.StringVar(value="Ready")
        status = ttk.Label(self, textvariable=self.status_var, style="Status.TLabel", anchor="w")
        status.grid(row=2, column=0, sticky="ew")

    def _build_form(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(0, weight=1)

        canvas = tk.Canvas(
            parent,
            bg=self.PANEL,
            highlightthickness=0,
            bd=0,
        )
        scrollbar = ttk.Scrollbar(parent, orient="vertical", command=canvas.yview)
        scrollable = ttk.Frame(canvas, style="Card.TFrame")

        scrollable.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all")),
        )

        window_id = canvas.create_window((0, 0), window=scrollable, anchor="nw")

        def resize_scrollable(event: tk.Event) -> None:
            canvas.itemconfigure(window_id, width=event.width)

        canvas.bind("<Configure>", resize_scrollable)
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        scrollable.columnconfigure(1, weight=1)

        row = 0

        row = self._build_section_title(scrollable, row, "Profiles", "Save reusable deploy presets so you stop retyping the same nonsense.")
        row = self._build_profile_section(scrollable, row)

        row = self._build_separator(scrollable, row)
        row = self._build_section_title(scrollable, row, "Project", "The actual thing you want shipped without ritual sacrifice.")
        row = self._add_entry(scrollable, row, "Project name", "project_name")
        row = self._add_entry(scrollable, row, "Local path", "local_path")

        row = self._build_separator(scrollable, row)
        row = self._build_section_title(scrollable, row, "Connection", "Target machine and base template settings.")
        row = self._add_entry(scrollable, row, "SSH host", "host")
        row = self._add_entry(scrollable, row, "Host IP", "host_ip")
        row = self._add_entry(scrollable, row, "Template dir", "template_dir")

        row = self._build_separator(scrollable, row)
        row = self._build_section_title(scrollable, row, "Optional ports", "Leave empty to let the script handle defaults or allocations.")
        row = self._add_entry(scrollable, row, "HTTP", "http_port")
        row = self._add_entry(scrollable, row, "DB", "db_port")
        row = self._add_entry(scrollable, row, "phpMyAdmin", "pma_port")
        row = self._add_entry(scrollable, row, "Mailpit UI", "mailpit_ui_port")
        row = self._add_entry(scrollable, row, "Mailpit SMTP", "mailpit_smtp_port")

        ttk.Checkbutton(
            scrollable,
            text="Skip migrations",
            variable=self.vars["skip_migrate"],
            style="Modern.TCheckbutton",
        ).grid(row=row, column=0, columnspan=2, sticky="w", pady=(14, 0))
        row += 1

        actions_card = ttk.Frame(scrollable, style="InnerCard.TFrame", padding=12)
        actions_card.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(18, 0))
        actions_card.columnconfigure(0, weight=1)
        actions_card.columnconfigure(1, weight=1)
        actions_card.columnconfigure(2, weight=1)

        self.preview_button = ttk.Button(
            actions_card,
            text="Preview command",
            command=self.preview_command,
            style="Secondary.TButton",
        )
        self.preview_button.grid(row=0, column=0, sticky="ew", padx=(0, 6))

        self.run_button = ttk.Button(
            actions_card,
            text="Run deploy",
            command=self.run_deploy,
            style="Primary.TButton",
        )
        self.run_button.grid(row=0, column=1, sticky="ew", padx=6)

        self.stop_button = ttk.Button(
            actions_card,
            text="Stop",
            command=self.stop_deploy,
            style="Danger.TButton",
        )
        self.stop_button.grid(row=0, column=2, sticky="ew", padx=(6, 0))
        self.stop_button.state(["disabled"])

    def _build_section_title(self, parent: ttk.Frame, row: int, title: str, hint: str) -> int:
        ttk.Label(parent, text=title, style="Section.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 4)
        )
        row += 1

        ttk.Label(parent, text=hint, style="Hint.TLabel").grid(
            row=row, column=0, columnspan=2, sticky="w", pady=(0, 12)
        )
        return row + 1

    def _build_separator(self, parent: ttk.Frame, row: int) -> int:
        ttk.Separator(parent).grid(row=row, column=0, columnspan=2, sticky="ew", pady=16)
        return row + 1

    def _build_profile_section(self, parent: ttk.Frame, row: int) -> int:
        ttk.Label(parent, text="Profile name", style="Field.TLabel").grid(
            row=row, column=0, sticky="w", padx=(0, 12), pady=6
        )

        wrapper = ttk.Frame(parent, style="Card.TFrame")
        wrapper.grid(row=row, column=1, sticky="ew", pady=6)
        wrapper.columnconfigure(0, weight=1)

        self.profile_combo = ttk.Combobox(
            wrapper,
            textvariable=self.vars["profile_name"],
            state="normal",
            style="Modern.TCombobox",
        )
        self.profile_combo.grid(row=0, column=0, sticky="ew")

        row += 1

        profile_buttons = ttk.Frame(parent, style="Card.TFrame")
        profile_buttons.grid(row=row, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        for index in range(3):
            profile_buttons.columnconfigure(index, weight=1)

        ttk.Button(
            profile_buttons,
            text="Load",
            command=self.load_selected_profile,
            style="Secondary.TButton",
        ).grid(row=0, column=0, sticky="ew", padx=(0, 6))

        ttk.Button(
            profile_buttons,
            text="Save",
            command=self.save_current_profile,
            style="Secondary.TButton",
        ).grid(row=0, column=1, sticky="ew", padx=6)

        ttk.Button(
            profile_buttons,
            text="Delete",
            command=self.delete_selected_profile,
            style="Secondary.TButton",
        ).grid(row=0, column=2, sticky="ew", padx=(6, 0))

        return row + 1

    def _build_output_panel(self, parent: ttk.Frame) -> None:
        parent.columnconfigure(0, weight=1)
        parent.rowconfigure(3, weight=0)
        parent.rowconfigure(6, weight=1)

        ttk.Label(parent, text="Command preview", style="Section.TLabel").grid(
            row=0, column=0, sticky="w"
        )
        ttk.Label(
            parent,
            text="Exactly what will be executed. Handy when debugging your own bad decisions.",
            style="Hint.TLabel",
        ).grid(row=1, column=0, sticky="w", pady=(4, 10))

        preview_wrap = ttk.Frame(parent, style="InnerCard.TFrame", padding=1)
        preview_wrap.grid(row=2, column=0, sticky="nsew", pady=(0, 18))
        preview_wrap.columnconfigure(0, weight=1)
        preview_wrap.rowconfigure(0, weight=1)

        self.command_preview = tk.Text(
            preview_wrap,
            height=7,
            wrap="word",
            bg=self.INPUT_BG,
            fg=self.INPUT_FG,
            insertbackground=self.INPUT_FG,
            relief="flat",
            bd=0,
            padx=12,
            pady=12,
            font=("Consolas", 10),
        )
        self.command_preview.grid(row=0, column=0, sticky="nsew")
        self.command_preview.insert("1.0", "Press “Preview command” to generate the CLI command.")
        self.command_preview.configure(state="disabled")

        ttk.Label(parent, text="Deploy log", style="Section.TLabel").grid(
            row=3, column=0, sticky="w"
        )
        ttk.Label(
            parent,
            text="Live process output. The truth lives here.",
            style="Hint.TLabel",
        ).grid(row=4, column=0, sticky="w", pady=(4, 10))

        log_wrap = ttk.Frame(parent, style="InnerCard.TFrame", padding=1)
        log_wrap.grid(row=5, column=0, sticky="nsew")
        log_wrap.columnconfigure(0, weight=1)
        log_wrap.rowconfigure(0, weight=1)

        self.log_output = tk.Text(
            log_wrap,
            wrap="word",
            bg=self.SURFACE,
            fg=self.TEXT,
            insertbackground=self.TEXT,
            relief="flat",
            bd=0,
            padx=12,
            pady=12,
            font=("Consolas", 10),
        )
        self.log_output.grid(row=0, column=0, sticky="nsew")

        log_scroll = ttk.Scrollbar(log_wrap, orient="vertical", command=self.log_output.yview)
        log_scroll.grid(row=0, column=1, sticky="ns")
        self.log_output.configure(yscrollcommand=log_scroll.set)

        self.log_output.insert("1.0", "Logs will appear here.\n")
        self.log_output.configure(state="disabled")

        parent.rowconfigure(5, weight=1)

    def _add_entry(self, parent: ttk.Frame, row: int, label: str, key: str) -> int:
        ttk.Label(parent, text=label, style="Field.TLabel").grid(
            row=row, column=0, sticky="w", padx=(0, 12), pady=6
        )
        ttk.Entry(
            parent,
            textvariable=self.vars[key],
            style="Modern.TEntry",
        ).grid(row=row, column=1, sticky="ew", pady=6)
        return row + 1

    def get_form_data(self) -> DeployFormData:
        return DeployFormData(
            project_name=self.vars["project_name"].get().strip(),
            local_path=self.vars["local_path"].get().strip(),
            host=self.vars["host"].get().strip(),
            host_ip=self.vars["host_ip"].get().strip(),
            template_dir=self.vars["template_dir"].get().strip(),
            http_port=self.vars["http_port"].get().strip(),
            db_port=self.vars["db_port"].get().strip(),
            pma_port=self.vars["pma_port"].get().strip(),
            mailpit_ui_port=self.vars["mailpit_ui_port"].get().strip(),
            mailpit_smtp_port=self.vars["mailpit_smtp_port"].get().strip(),
            skip_migrate=self.vars["skip_migrate"].get(),
        )

    def apply_form_data(self, data: DeployFormData) -> None:
        self.vars["project_name"].set(data.project_name)
        self.vars["local_path"].set(data.local_path)
        self.vars["host"].set(data.host)
        self.vars["host_ip"].set(data.host_ip)
        self.vars["template_dir"].set(data.template_dir)
        self.vars["http_port"].set(data.http_port)
        self.vars["db_port"].set(data.db_port)
        self.vars["pma_port"].set(data.pma_port)
        self.vars["mailpit_ui_port"].set(data.mailpit_ui_port)
        self.vars["mailpit_smtp_port"].set(data.mailpit_smtp_port)
        self.vars["skip_migrate"].set(data.skip_migrate)

    def preview_command(self) -> None:
        data = self.get_form_data()
        errors = self.viewmodel.validate(data)

        if errors:
            messagebox.showerror("Invalid form", "\n".join(errors))
            self.status_var.set("Validation failed")
            return

        command = self.viewmodel.build_command(data)
        rendered = " ".join(shlex.quote(part) for part in command)
        self._set_command_preview(rendered)
        self.status_var.set("Command preview generated")

    def run_deploy(self) -> None:
        data = self.get_form_data()
        errors = self.viewmodel.validate(data)

        if errors:
            messagebox.showerror("Invalid form", "\n".join(errors))
            self.status_var.set("Validation failed")
            return

        command = self.viewmodel.build_command(data)
        self._set_command_preview(" ".join(shlex.quote(part) for part in command))
        self._append_log("\n=== Starting deploy ===\n")
        self._set_running_state(True)
        self.status_var.set("Deploy running...")

        try:
            self.runner.run(
                command,
                on_output=lambda line: self.log_queue.put(("output", line)),
                on_finish=lambda code: self.log_queue.put(("finish", str(code))),
                on_error=lambda error: self.log_queue.put(("error", error)),
            )
        except RuntimeError as exc:
            self._set_running_state(False)
            messagebox.showinfo("Deploy running", str(exc))
            self.status_var.set("Deploy already running")

    def stop_deploy(self) -> None:
        stopped = self.runner.terminate()
        if stopped:
            self._append_log("\n=== Stop requested ===\n")
            self.status_var.set("Stopping deploy...")
        else:
            messagebox.showinfo("Nothing running", "There is no active deploy process.")
            self.status_var.set("Nothing to stop")

    def save_current_profile(self) -> None:
        name = self.vars["profile_name"].get().strip()
        if not name:
            messagebox.showerror("Missing profile name", "Enter a profile name first.")
            return

        data = self.get_form_data()
        save_profile(name, data.to_profile_dict())
        self._refresh_profiles()
        self.vars["profile_name"].set(name)
        self.status_var.set(f"Saved profile: {name}")
        messagebox.showinfo("Profile saved", f"Saved profile '{name}'.")

    def load_selected_profile(self) -> None:
        name = self.vars["profile_name"].get().strip()
        profiles = load_profiles()

        if name not in profiles:
            messagebox.showerror("Profile not found", f"No profile named '{name}'.")
            return

        profile = profiles[name]
        self.apply_form_data(
            DeployFormData(
                project_name=str(profile.get("project_name", "")),
                local_path=str(profile.get("local_path", "")),
                host=str(profile.get("host", "rpi")),
                host_ip=str(profile.get("host_ip", "192.168.2.96")),
                template_dir=str(profile.get("template_dir", "/opt/pi-webserver")),
                http_port=str(profile.get("http_port", "")),
                db_port=str(profile.get("db_port", "")),
                pma_port=str(profile.get("pma_port", "")),
                mailpit_ui_port=str(profile.get("mailpit_ui_port", "")),
                mailpit_smtp_port=str(profile.get("mailpit_smtp_port", "")),
                skip_migrate=bool(profile.get("skip_migrate", False)),
            )
        )
        self.status_var.set(f"Loaded profile: {name}")
        messagebox.showinfo("Profile loaded", f"Loaded profile '{name}'.")

    def delete_selected_profile(self) -> None:
        name = self.vars["profile_name"].get().strip()
        if not name:
            messagebox.showerror("Missing profile name", "Enter a profile name first.")
            return

        if not messagebox.askyesno("Delete profile", f"Delete profile '{name}'?"):
            return

        delete_profile(name)
        self._refresh_profiles()
        self.vars["profile_name"].set("")
        self.status_var.set(f"Deleted profile: {name}")
        messagebox.showinfo("Profile deleted", f"Deleted profile '{name}'.")

    def _refresh_profiles(self) -> None:
        self.profile_names = sorted(load_profiles().keys())
        self.profile_combo["values"] = self.profile_names

    def _drain_log_queue(self) -> None:
        while not self.log_queue.empty():
            kind, payload = self.log_queue.get()

            if kind == "output":
                self._append_log(payload)
            elif kind == "finish":
                code = int(payload)
                self._set_running_state(False)
                if code == 0:
                    self._append_log("\n=== Deploy finished successfully ===\n")
                    self.status_var.set("Deploy finished successfully")
                else:
                    self._append_log(f"\n=== Deploy failed with exit code {code} ===\n")
                    self.status_var.set(f"Deploy failed (exit code {code})")
            elif kind == "error":
                self._set_running_state(False)
                self._append_log(f"\n=== Deploy crashed: {payload} ===\n")
                self.status_var.set("Deploy crashed")

        self.after(100, self._drain_log_queue)

    def _set_running_state(self, running: bool) -> None:
        self.is_running = running

        if running:
            self.run_button.state(["disabled"])
            self.stop_button.state(["!disabled"])
            self.preview_button.state(["disabled"])
        else:
            self.run_button.state(["!disabled"])
            self.stop_button.state(["disabled"])
            self.preview_button.state(["!disabled"])

    def _append_log(self, text: str) -> None:
        self.log_output.configure(state="normal")
        self.log_output.insert("end", text)
        self.log_output.see("end")
        self.log_output.configure(state="disabled")

    def _set_command_preview(self, text: str) -> None:
        self.command_preview.configure(state="normal")
        self.command_preview.delete("1.0", "end")
        self.command_preview.insert("1.0", text)
        self.command_preview.configure(state="disabled")


def launch_gui() -> None:
    app = DeployGUI()
    app.mainloop()


if __name__ == "__main__":
    launch_gui()