from __future__ import annotations

import os
import queue
import sys
import threading
from pathlib import Path
from tkinter import filedialog, messagebox

import customtkinter as ctk
import yaml

from src.config_loader import load_config
from src.llama_server import LlamaServerManager, is_llama_server_ready
from src.models import (
    AppConfig,
    EmailConfig,
    InputConfig,
    LlamaServerConfig,
    LlmConfig,
    OutputConfig,
    SummaryConfig,
)
from src.pipeline import run_pipeline


APP_ROOT = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
CONFIG_PATH = APP_ROOT / "config.yaml"

COLORS = {
    "app": ("#eef2f7", "#0b1220"),
    "sidebar": ("#e6edf7", "#101827"),
    "surface": ("#f8fafc", "#111827"),
    "panel": ("#ffffff", "#172033"),
    "panel_soft": ("#f1f5f9", "#243044"),
    "border": ("#cbd5e1", "#475569"),
    "text": ("#0f172a", "#f8fafc"),
    "muted": ("#475569", "#cbd5e1"),
    "accent": ("#2563eb", "#3b82f6"),
    "accent_hover": ("#1d4ed8", "#60a5fa"),
    "secondary_hover": ("#dbe4ef", "#334155"),
    "info_bg": ("#dbeafe", "#1e3a8a"),
    "info_text": ("#1d4ed8", "#dbeafe"),
    "success_bg": ("#dcfce7", "#14532d"),
    "success_text": ("#166534", "#dcfce7"),
    "danger_bg": ("#fee2e2", "#7f1d1d"),
    "danger_text": ("#b91c1c", "#fee2e2"),
    "log_bg": ("#0f172a", "#020617"),
    "log_text": ("#e5edf7", "#e5edf7"),
}

TEXT = {
    "zh": {
        "title": "邮件总结助手",
        "subtitle": "本地、只读的邮件摘要生成器",
        "workspace": "摘要工作台",
        "workspace_subtitle": "从本地 .eml 文件或只读 IMAP 生成 Markdown 摘要。",
        "ready": "就绪",
        "input": "输入",
        "model_api": "模型 API",
        "not_checked": "未检测",
        "stopped": "已停止",
        "ready_short": "可用",
        "not_ready": "不可用",
        "generate": "生成摘要",
        "save_config": "保存配置",
        "copy_output": "复制输出路径",
        "tab_run": "运行",
        "tab_mail": "邮箱",
        "tab_model": "模型",
        "tab_output": "输出",
        "tab_settings": "设置",
        "input_source": "输入来源",
        "mode": "模式",
        "test_folder": "测试邮件文件夹",
        "browse": "选择",
        "llama_cpp": "llama.cpp",
        "start_llama": "启动 llama.cpp",
        "stop": "停止",
        "check_api": "检测 API",
        "run_log": "运行日志",
        "read_only_imap": "只读 IMAP",
        "host": "服务器",
        "port": "端口",
        "username": "邮箱账号",
        "password_env": "密码环境变量",
        "mailbox": "邮箱文件夹",
        "max_unread": "最多读取",
        "local_llm_api": "本地 LLM API",
        "endpoint": "Endpoint",
        "model_name": "模型名",
        "temperature": "温度",
        "max_tokens": "Max tokens",
        "timeout_sec": "超时秒数",
        "max_email_chars": "邮件截断字符",
        "llama_launcher": "llama.cpp 启动器",
        "executable": "可执行文件",
        "model_file": "模型文件",
        "context": "上下文",
        "markdown_output": "Markdown 输出",
        "folder": "文件夹",
        "filename_prefix": "文件名前缀",
        "appearance": "外观",
        "theme": "主题",
        "language": "语言",
        "theme_note": "主题会立即生效；保存配置后下次启动仍会保留。",
        "privacy": "安全边界",
        "privacy_note": "本程序不包含发送、回复、删除、移动、归档或标记已读邮件的能力。",
        "choose_test_folder": "选择测试邮件文件夹",
        "choose_output_folder": "选择输出文件夹",
        "choose_executable": "选择 llama-server 可执行文件",
        "choose_model": "选择 GGUF 模型",
        "llama_start_failed": "llama.cpp 启动失败",
        "llama_start_requested": "已请求启动 llama.cpp。",
        "llama_stopped": "llama.cpp 已停止。",
        "llama_starting": "llama.cpp 启动中",
        "llama_ready": "llama.cpp 可用",
        "llama_not_ready": "llama.cpp 不可用",
        "llama_ready_log": "llama.cpp API 已可访问。",
        "llama_not_ready_log": "llama.cpp API 暂不可访问。",
        "config_error": "配置错误",
        "running": "运行中",
        "started": "已开始。",
        "done": "完成",
        "failed": "失败",
        "markdown_written": "Markdown 已生成：",
        "run_failed": "运行失败",
        "no_output": "暂无输出",
        "no_output_detail": "还没有生成 Markdown 文件。",
        "output_copied": "输出路径已复制",
        "config_saved": "配置已保存。",
        "mode_error": "模式必须是 local_eml 或 imap",
        "missing_env": "当前环境变量没有邮箱授权码：",
        "missing_output": "输出文件夹不存在：",
        "must_integer": "必须是整数",
        "must_positive": "必须大于 0",
        "must_number": "必须是数字",
        "not_negative": "不能小于 0",
    },
    "en": {
        "title": "Email Summary",
        "subtitle": "Local, read-only digest builder",
        "workspace": "Summary Workspace",
        "workspace_subtitle": "Build Markdown digests from local .eml files or read-only IMAP.",
        "ready": "Ready",
        "input": "Input",
        "model_api": "Model API",
        "not_checked": "Not checked",
        "stopped": "Stopped",
        "ready_short": "Ready",
        "not_ready": "Not ready",
        "generate": "Generate Summary",
        "save_config": "Save Config",
        "copy_output": "Copy Output Path",
        "tab_run": "Run",
        "tab_mail": "Mail",
        "tab_model": "Model",
        "tab_output": "Output",
        "tab_settings": "Settings",
        "input_source": "Input source",
        "mode": "Mode",
        "test_folder": "Test email folder",
        "browse": "Browse",
        "llama_cpp": "llama.cpp",
        "start_llama": "Start llama.cpp",
        "stop": "Stop",
        "check_api": "Check API",
        "run_log": "Run log",
        "read_only_imap": "Read-only IMAP",
        "host": "Host",
        "port": "Port",
        "username": "Username",
        "password_env": "Password env var",
        "mailbox": "Mailbox",
        "max_unread": "Max unread",
        "local_llm_api": "Local LLM API",
        "endpoint": "Endpoint",
        "model_name": "Model name",
        "temperature": "Temperature",
        "max_tokens": "Max tokens",
        "timeout_sec": "Timeout sec",
        "max_email_chars": "Max email chars",
        "llama_launcher": "llama.cpp launcher",
        "executable": "Executable",
        "model_file": "Model file",
        "context": "Context",
        "markdown_output": "Markdown output",
        "folder": "Folder",
        "filename_prefix": "Filename prefix",
        "appearance": "Appearance",
        "theme": "Theme",
        "language": "Language",
        "theme_note": "Theme changes immediately. Save config to keep it for the next launch.",
        "privacy": "Safety boundary",
        "privacy_note": "This app has no capability to send, reply, delete, move, archive, or mark email as read.",
        "choose_test_folder": "Choose test email folder",
        "choose_output_folder": "Choose output folder",
        "choose_executable": "Choose llama-server executable",
        "choose_model": "Choose GGUF model",
        "llama_start_failed": "llama.cpp start failed",
        "llama_start_requested": "llama.cpp start requested.",
        "llama_stopped": "llama.cpp stopped.",
        "llama_starting": "llama.cpp starting",
        "llama_ready": "llama.cpp ready",
        "llama_not_ready": "llama.cpp not ready",
        "llama_ready_log": "llama.cpp API is ready.",
        "llama_not_ready_log": "llama.cpp API is not ready.",
        "config_error": "Config error",
        "running": "Running",
        "started": "Started.",
        "done": "Done",
        "failed": "Failed",
        "markdown_written": "Markdown written:",
        "run_failed": "Run failed",
        "no_output": "No output",
        "no_output_detail": "No Markdown file has been generated yet.",
        "output_copied": "Output path copied",
        "config_saved": "Config saved.",
        "mode_error": "Mode must be local_eml or imap",
        "missing_env": "Missing email auth code environment variable:",
        "missing_output": "Output folder does not exist:",
        "must_integer": "must be an integer",
        "must_positive": "must be greater than 0",
        "must_number": "must be a number",
        "not_negative": "cannot be negative",
    },
}

THEME_LABELS = {
    "zh": {"light": "亮色", "dark": "暗色", "system": "跟随系统"},
    "en": {"light": "Light", "dark": "Dark", "system": "System"},
}
LANGUAGE_LABELS = {"zh": "中文", "en": "English"}


class EmailSummaryApp(ctk.CTk):
    def __init__(self) -> None:
        self.theme_key, self.language_key = _read_ui_settings()
        ctk.set_appearance_mode(_appearance_mode(self.theme_key))
        ctk.set_default_color_theme("blue")
        super().__init__()

        self.title(self._t("title"))
        self.geometry("1120x780")
        self.minsize(1040, 720)
        self.configure(fg_color=COLORS["app"])

        self.message_queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.last_output_path: Path | None = None
        self.is_running = False
        self.llama_manager = LlamaServerManager()

        self._build_variables()
        self.mode_var.trace_add("write", lambda *_: self._refresh_side_status())
        self._build_layout()
        self._load_initial_config()
        self._poll_messages()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _t(self, key: str) -> str:
        return TEXT[self.language_key][key]

    def _build_variables(self) -> None:
        self.mode_var = ctk.StringVar(value="local_eml")
        self.test_folder_var = ctk.StringVar(value="test_emails")
        self.imap_host_var = ctk.StringVar(value="imap.gmail.com")
        self.imap_port_var = ctk.StringVar(value="993")
        self.username_var = ctk.StringVar(value="your_email@example.com")
        self.password_env_var = ctk.StringVar(value="EMAIL_APP_PASSWORD")
        self.mailbox_var = ctk.StringVar(value="INBOX")
        self.max_unread_var = ctk.StringVar(value="30")
        self.endpoint_var = ctk.StringVar(value="http://localhost:8080/v1/chat/completions")
        self.model_var = ctk.StringVar(value="Qwen3-4B-Instruct-2507-Q4_K_M")
        self.temperature_var = ctk.StringVar(value="0.2")
        self.max_tokens_var = ctk.StringVar(value="6000")
        self.timeout_var = ctk.StringVar(value="120")
        self.max_email_chars_var = ctk.StringVar(value="8000")
        self.llama_exe_var = ctk.StringVar(value="E:/llama.cpp/llama-server.exe")
        self.llama_model_path_var = ctk.StringVar(value="E:/llama.cpp/models/Qwen3-4B-Instruct-2507-Q4_K_M.gguf")
        self.llama_host_var = ctk.StringVar(value="127.0.0.1")
        self.llama_port_var = ctk.StringVar(value="8080")
        self.llama_context_var = ctk.StringVar(value="8192")
        self.output_folder_var = ctk.StringVar(value=str(APP_ROOT / "outputs"))
        self.filename_prefix_var = ctk.StringVar(value="unread_email_summary")
        self.theme_display_var = ctk.StringVar(value=THEME_LABELS[self.language_key][self.theme_key])
        self.language_display_var = ctk.StringVar(value=LANGUAGE_LABELS[self.language_key])

    def _rebuild_layout(self) -> None:
        for child in self.winfo_children():
            child.destroy()
        self.title(self._t("title"))
        self.configure(fg_color=COLORS["app"])
        self.theme_display_var.set(THEME_LABELS[self.language_key][self.theme_key])
        self.language_display_var.set(LANGUAGE_LABELS[self.language_key])
        self._build_layout()
        self._refresh_side_status()

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self._build_sidebar()
        self._build_workspace()

    def _build_sidebar(self) -> None:
        sidebar = ctk.CTkFrame(self, width=260, corner_radius=0, fg_color=COLORS["sidebar"])
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)
        sidebar.grid_rowconfigure(5, weight=1)

        ctk.CTkLabel(
            sidebar,
            text=self._t("title"),
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w", padx=24, pady=(28, 4))
        ctk.CTkLabel(
            sidebar,
            text=self._t("subtitle"),
            font=ctk.CTkFont(size=13),
            text_color=COLORS["muted"],
        ).grid(row=1, column=0, sticky="w", padx=24, pady=(0, 22))

        self.status_pill = ctk.CTkLabel(
            sidebar,
            text=self._t("ready"),
            height=34,
            corner_radius=17,
            fg_color=COLORS["info_bg"],
            text_color=COLORS["info_text"],
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.status_pill.grid(row=2, column=0, sticky="ew", padx=24, pady=(0, 18))

        self.mode_badge = _InfoBlock(sidebar, self._t("input"), self.mode_var.get())
        self.mode_badge.grid(row=3, column=0, sticky="ew", padx=18, pady=6)
        self.llm_badge = _InfoBlock(sidebar, self._t("model_api"), self._t("not_checked"))
        self.llm_badge.grid(row=4, column=0, sticky="ew", padx=18, pady=6)

        self.primary_button = ctk.CTkButton(
            sidebar,
            text=self._t("generate"),
            height=44,
            corner_radius=14,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
            text_color="#ffffff",
            font=ctk.CTkFont(size=15, weight="bold"),
            command=self._run_clicked,
        )
        self.primary_button.grid(row=6, column=0, sticky="ew", padx=18, pady=(12, 8))
        _sidebar_button(sidebar, self._t("save_config"), self._save_config_clicked).grid(
            row=7, column=0, sticky="ew", padx=18, pady=6
        )
        _sidebar_button(sidebar, self._t("copy_output"), self._copy_output_path).grid(
            row=8, column=0, sticky="ew", padx=18, pady=(6, 22)
        )

    def _build_workspace(self) -> None:
        workspace = ctk.CTkFrame(self, fg_color=COLORS["app"], corner_radius=0)
        workspace.grid(row=0, column=1, sticky="nsew", padx=18, pady=18)
        workspace.grid_columnconfigure(0, weight=1)
        workspace.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(workspace, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ctk.CTkLabel(
            header,
            text=self._t("workspace"),
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            header,
            text=self._t("workspace_subtitle"),
            font=ctk.CTkFont(size=13),
            text_color=COLORS["muted"],
        ).grid(row=1, column=0, sticky="w", pady=(3, 0))

        self.tabs = ctk.CTkTabview(
            workspace,
            corner_radius=18,
            segmented_button_fg_color=COLORS["panel_soft"],
            segmented_button_selected_color=COLORS["accent"],
            segmented_button_selected_hover_color=COLORS["accent_hover"],
            fg_color=COLORS["surface"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.tabs.grid(row=1, column=0, sticky="nsew")
        self.tab_names = {
            "run": self._t("tab_run"),
            "mail": self._t("tab_mail"),
            "model": self._t("tab_model"),
            "output": self._t("tab_output"),
            "settings": self._t("tab_settings"),
        }
        for name in self.tab_names.values():
            self.tabs.add(name)
            self.tabs.tab(name).grid_columnconfigure(0, weight=1)

        self._build_run_tab()
        self._build_mail_tab()
        self._build_model_tab()
        self._build_output_tab()
        self._build_settings_tab()

    def _build_run_tab(self) -> None:
        tab = self.tabs.tab(self.tab_names["run"])
        tab.grid_rowconfigure(2, weight=1)

        source = _Panel(tab, self._t("input_source"))
        source.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 12))
        source.body.grid_columnconfigure(1, weight=1)
        _label(source.body, self._t("mode")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=6)
        ctk.CTkSegmentedButton(
            source.body,
            values=("local_eml", "imap"),
            variable=self.mode_var,
            selected_color=COLORS["accent"],
            selected_hover_color=COLORS["accent_hover"],
            unselected_color=COLORS["panel_soft"],
            unselected_hover_color=COLORS["secondary_hover"],
        ).grid(row=0, column=1, sticky="w", pady=6)
        _label(source.body, self._t("test_folder")).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=6)
        _entry(source.body, self.test_folder_var).grid(row=1, column=1, sticky="ew", pady=6)
        _secondary_button(source.body, self._t("browse"), self._choose_test_folder).grid(row=1, column=2, padx=(10, 0), pady=6)

        controls = _Panel(tab, self._t("llama_cpp"))
        controls.grid(row=1, column=0, sticky="ew", padx=18, pady=12)
        controls.body.grid_columnconfigure((0, 1, 2), weight=1)
        _secondary_button(controls.body, self._t("start_llama"), self._start_llama_clicked).grid(row=0, column=0, sticky="ew", padx=(0, 8))
        _secondary_button(controls.body, self._t("stop"), self._stop_llama_clicked).grid(row=0, column=1, sticky="ew", padx=8)
        _secondary_button(controls.body, self._t("check_api"), self._check_llama_clicked).grid(row=0, column=2, sticky="ew", padx=(8, 0))

        log_panel = _Panel(tab, self._t("run_log"))
        log_panel.grid(row=2, column=0, sticky="nsew", padx=18, pady=(12, 18))
        log_panel.body.grid_columnconfigure(0, weight=1)
        log_panel.body.grid_rowconfigure(0, weight=1)
        self.log_text = ctk.CTkTextbox(
            log_panel.body,
            height=230,
            corner_radius=14,
            border_width=1,
            border_color=COLORS["border"],
            fg_color=COLORS["log_bg"],
            text_color=COLORS["log_text"],
            font=ctk.CTkFont(family="Consolas", size=12),
        )
        self.log_text.grid(row=0, column=0, sticky="nsew")
        self.log_text.configure(state="disabled")

    def _build_mail_tab(self) -> None:
        tab = self.tabs.tab(self.tab_names["mail"])
        panel = _Panel(tab, self._t("read_only_imap"))
        panel.grid(row=0, column=0, sticky="ew", padx=18, pady=18)
        panel.body.grid_columnconfigure(1, weight=1)
        panel.body.grid_columnconfigure(3, weight=1)
        fields = [
            (self._t("host"), self.imap_host_var, 0, 0),
            (self._t("port"), self.imap_port_var, 0, 2),
            (self._t("username"), self.username_var, 1, 0),
            (self._t("password_env"), self.password_env_var, 1, 2),
            (self._t("mailbox"), self.mailbox_var, 2, 0),
            (self._t("max_unread"), self.max_unread_var, 2, 2),
        ]
        for label, variable, row, col in fields:
            _label(panel.body, label).grid(row=row, column=col, sticky="w", padx=(0, 12), pady=8)
            _entry(panel.body, variable).grid(row=row, column=col + 1, sticky="ew", pady=8)

    def _build_model_tab(self) -> None:
        tab = self.tabs.tab(self.tab_names["model"])
        api = _Panel(tab, self._t("local_llm_api"))
        api.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 12))
        api.body.grid_columnconfigure(1, weight=1)
        api.body.grid_columnconfigure(3, weight=1)
        _label(api.body, self._t("endpoint")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=8)
        _entry(api.body, self.endpoint_var).grid(row=0, column=1, columnspan=3, sticky="ew", pady=8)
        fields = [
            (self._t("model_name"), self.model_var, 1, 0),
            (self._t("temperature"), self.temperature_var, 1, 2),
            (self._t("max_tokens"), self.max_tokens_var, 2, 0),
            (self._t("timeout_sec"), self.timeout_var, 2, 2),
            (self._t("max_email_chars"), self.max_email_chars_var, 3, 0),
        ]
        for label, variable, row, col in fields:
            _label(api.body, label).grid(row=row, column=col, sticky="w", padx=(0, 12), pady=8)
            _entry(api.body, variable).grid(row=row, column=col + 1, sticky="ew", pady=8)

        launcher = _Panel(tab, self._t("llama_launcher"))
        launcher.grid(row=1, column=0, sticky="ew", padx=18, pady=12)
        launcher.body.grid_columnconfigure(1, weight=1)
        launcher.body.grid_columnconfigure(3, weight=1)
        _label(launcher.body, self._t("executable")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=8)
        _entry(launcher.body, self.llama_exe_var).grid(row=0, column=1, columnspan=2, sticky="ew", pady=8)
        _secondary_button(launcher.body, self._t("browse"), self._choose_llama_exe).grid(row=0, column=3, padx=(10, 0), pady=8)
        _label(launcher.body, self._t("model_file")).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=8)
        _entry(launcher.body, self.llama_model_path_var).grid(row=1, column=1, columnspan=2, sticky="ew", pady=8)
        _secondary_button(launcher.body, self._t("browse"), self._choose_llama_model).grid(row=1, column=3, padx=(10, 0), pady=8)
        fields = [
            (self._t("host"), self.llama_host_var, 2, 0),
            (self._t("port"), self.llama_port_var, 2, 2),
            (self._t("context"), self.llama_context_var, 3, 0),
        ]
        for label, variable, row, col in fields:
            _label(launcher.body, label).grid(row=row, column=col, sticky="w", padx=(0, 12), pady=8)
            _entry(launcher.body, variable).grid(row=row, column=col + 1, sticky="ew", pady=8)

    def _build_output_tab(self) -> None:
        tab = self.tabs.tab(self.tab_names["output"])
        panel = _Panel(tab, self._t("markdown_output"))
        panel.grid(row=0, column=0, sticky="ew", padx=18, pady=18)
        panel.body.grid_columnconfigure(1, weight=1)
        _label(panel.body, self._t("folder")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=8)
        _entry(panel.body, self.output_folder_var).grid(row=0, column=1, sticky="ew", pady=8)
        _secondary_button(panel.body, self._t("browse"), self._choose_output_folder).grid(row=0, column=2, padx=(10, 0), pady=8)
        _label(panel.body, self._t("filename_prefix")).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=8)
        _entry(panel.body, self.filename_prefix_var).grid(row=1, column=1, sticky="ew", pady=8)

    def _build_settings_tab(self) -> None:
        tab = self.tabs.tab(self.tab_names["settings"])
        appearance = _Panel(tab, self._t("appearance"))
        appearance.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 12))
        appearance.body.grid_columnconfigure(1, weight=1)
        _label(appearance.body, self._t("theme")).grid(row=0, column=0, sticky="w", padx=(0, 12), pady=8)
        ctk.CTkOptionMenu(
            appearance.body,
            values=list(THEME_LABELS[self.language_key].values()),
            variable=self.theme_display_var,
            command=self._theme_changed,
            fg_color=COLORS["panel_soft"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            text_color=COLORS["text"],
            dropdown_text_color=COLORS["text"],
        ).grid(row=0, column=1, sticky="w", pady=8)
        _label(appearance.body, self._t("language")).grid(row=1, column=0, sticky="w", padx=(0, 12), pady=8)
        ctk.CTkOptionMenu(
            appearance.body,
            values=[LANGUAGE_LABELS["zh"], LANGUAGE_LABELS["en"]],
            variable=self.language_display_var,
            command=self._language_changed,
            fg_color=COLORS["panel_soft"],
            button_color=COLORS["accent"],
            button_hover_color=COLORS["accent_hover"],
            text_color=COLORS["text"],
            dropdown_text_color=COLORS["text"],
        ).grid(row=1, column=1, sticky="w", pady=8)
        ctk.CTkLabel(
            appearance.body,
            text=self._t("theme_note"),
            text_color=COLORS["muted"],
            font=ctk.CTkFont(size=12),
            wraplength=620,
            justify="left",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(8, 0))

        privacy = _Panel(tab, self._t("privacy"))
        privacy.grid(row=1, column=0, sticky="ew", padx=18, pady=12)
        ctk.CTkLabel(
            privacy.body,
            text=self._t("privacy_note"),
            text_color=COLORS["text"],
            font=ctk.CTkFont(size=13),
            wraplength=720,
            justify="left",
        ).grid(row=0, column=0, sticky="w")

    def _load_initial_config(self) -> None:
        try:
            config = load_config(CONFIG_PATH)
        except Exception:
            return
        self.mode_var.set(config.input.mode)
        self.test_folder_var.set(config.input.test_folder or "test_emails")
        self.imap_host_var.set(config.email.imap_host)
        self.imap_port_var.set(str(config.email.imap_port))
        self.username_var.set(config.email.username)
        self.mailbox_var.set(config.email.mailbox)
        self.max_unread_var.set(str(config.email.max_unread))
        self.endpoint_var.set(config.llm.endpoint)
        self.model_var.set(config.llm.model)
        self.temperature_var.set(str(config.llm.temperature))
        self.max_tokens_var.set(str(config.llm.max_tokens))
        self.timeout_var.set(str(config.llm.timeout_seconds))
        self.max_email_chars_var.set(str(config.summary.max_email_chars))
        self.llama_exe_var.set(config.llm_server.executable_path)
        self.llama_model_path_var.set(config.llm_server.model_path)
        self.llama_host_var.set(config.llm_server.host)
        self.llama_port_var.set(str(config.llm_server.port))
        self.llama_context_var.set(str(config.llm_server.context_size))
        self.output_folder_var.set(config.output.folder)
        self.filename_prefix_var.set(config.output.filename_prefix)
        raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
        password_env_var = raw.get("email", {}).get("password_env_var")
        if isinstance(password_env_var, str) and password_env_var:
            self.password_env_var.set(password_env_var)
        self._refresh_side_status()

    def _choose_test_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=str(APP_ROOT), title=self._t("choose_test_folder"))
        if folder:
            path = Path(folder).resolve()
            try:
                self.test_folder_var.set(str(path.relative_to(APP_ROOT)))
            except ValueError:
                self.test_folder_var.set(str(path))
            self._refresh_side_status()

    def _choose_output_folder(self) -> None:
        folder = filedialog.askdirectory(initialdir=str(APP_ROOT), title=self._t("choose_output_folder"))
        if folder:
            self.output_folder_var.set(folder)

    def _choose_llama_exe(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("choose_executable"),
            filetypes=(("Executable", "*.exe"), ("All files", "*.*")),
        )
        if path:
            self.llama_exe_var.set(path)

    def _choose_llama_model(self) -> None:
        path = filedialog.askopenfilename(
            title=self._t("choose_model"),
            filetypes=(("GGUF model", "*.gguf"), ("All files", "*.*")),
        )
        if path:
            self.llama_model_path_var.set(path)

    def _theme_changed(self, display: str) -> None:
        self.theme_key = _theme_key_from_display(display)
        ctk.set_appearance_mode(_appearance_mode(self.theme_key))
        self.configure(fg_color=COLORS["app"])

    def _language_changed(self, display: str) -> None:
        new_key = "zh" if display == LANGUAGE_LABELS["zh"] else "en"
        if new_key == self.language_key:
            return
        self.language_key = new_key
        self._rebuild_layout()

    def _start_llama_clicked(self) -> None:
        try:
            config = self._llama_server_config_from_form()
            self.llama_manager.start(config)
        except Exception as exc:
            messagebox.showerror(self._t("llama_start_failed"), str(exc))
            return
        self._append_log(self._t("llama_start_requested"))
        self._set_status(self._t("llama_starting"), COLORS["info_bg"], COLORS["info_text"])

    def _stop_llama_clicked(self) -> None:
        self.llama_manager.stop()
        self._append_log(self._t("llama_stopped"))
        self._set_status(self._t("llama_stopped"), COLORS["panel_soft"], COLORS["muted"])
        self.llm_badge.set_value(self._t("stopped"))

    def _check_llama_clicked(self) -> None:
        ready = is_llama_server_ready(self.endpoint_var.get().strip())
        if ready:
            self._append_log(self._t("llama_ready_log"))
            self._set_status(self._t("llama_ready"), COLORS["success_bg"], COLORS["success_text"])
            self.llm_badge.set_value(self._t("ready_short"))
        else:
            self._append_log(self._t("llama_not_ready_log"))
            self._set_status(self._t("llama_not_ready"), COLORS["danger_bg"], COLORS["danger_text"])
            self.llm_badge.set_value(self._t("not_ready"))

    def _run_clicked(self) -> None:
        if self.is_running:
            return
        try:
            config = self._config_from_form()
        except ValueError as exc:
            messagebox.showerror(self._t("config_error"), str(exc))
            return
        self.is_running = True
        self.primary_button.configure(state="disabled")
        self._set_status(self._t("running"), COLORS["info_bg"], COLORS["info_text"])
        self._append_log(self._t("started"))
        thread = threading.Thread(target=self._run_worker, args=(config,), daemon=True)
        thread.start()

    def _run_worker(self, config: AppConfig) -> None:
        try:
            result = run_pipeline(config, self._thread_log, APP_ROOT)
            self.message_queue.put(("done", str(result.output_path)))
        except Exception as exc:
            self.message_queue.put(("error", str(exc)))

    def _thread_log(self, message: str) -> None:
        self.message_queue.put(("log", message))

    def _poll_messages(self) -> None:
        while True:
            try:
                kind, message = self.message_queue.get_nowait()
            except queue.Empty:
                break
            if kind == "log":
                self._append_log(message)
            elif kind == "done":
                self.last_output_path = Path(message)
                self._append_log(f"{self._t('done')}: {message}")
                self.primary_button.configure(state="normal")
                self.is_running = False
                self._set_status(self._t("done"), COLORS["success_bg"], COLORS["success_text"])
                messagebox.showinfo(self._t("done"), f"{self._t('markdown_written')}\n{message}")
            elif kind == "error":
                self._append_log(f"Error: {message}")
                self.primary_button.configure(state="normal")
                self.is_running = False
                self._set_status(self._t("failed"), COLORS["danger_bg"], COLORS["danger_text"])
                messagebox.showerror(self._t("run_failed"), message)
        self.after(100, self._poll_messages)

    def _append_log(self, message: str) -> None:
        self.log_text.configure(state="normal")
        self.log_text.insert("end", message + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _copy_output_path(self) -> None:
        if self.last_output_path is None:
            messagebox.showinfo(self._t("no_output"), self._t("no_output_detail"))
            return
        self.clipboard_clear()
        self.clipboard_append(str(self.last_output_path))
        self._set_status(self._t("output_copied"), COLORS["info_bg"], COLORS["info_text"])

    def _save_config_clicked(self) -> None:
        try:
            config = self._config_from_form()
        except ValueError as exc:
            messagebox.showerror(self._t("config_error"), str(exc))
            return
        data = {
            "ui": {
                "theme": self.theme_key,
                "language": self.language_key,
            },
            "input": {
                "mode": config.input.mode,
                "test_folder": config.input.test_folder or "test_emails",
            },
            "email": {
                "imap_host": config.email.imap_host,
                "imap_port": config.email.imap_port,
                "username": config.email.username,
                "password_env_var": self.password_env_var.get().strip(),
                "mailbox": config.email.mailbox,
                "max_unread": config.email.max_unread,
            },
            "llm": {
                "endpoint": config.llm.endpoint,
                "model": config.llm.model,
                "temperature": config.llm.temperature,
                "max_tokens": config.llm.max_tokens,
                "timeout_seconds": config.llm.timeout_seconds,
            },
            "llm_server": {
                "executable_path": config.llm_server.executable_path,
                "model_path": config.llm_server.model_path,
                "host": config.llm_server.host,
                "port": config.llm_server.port,
                "context_size": config.llm_server.context_size,
            },
            "summary": {
                "language": config.summary.language,
                "max_email_chars": config.summary.max_email_chars,
            },
            "output": {
                "folder": config.output.folder,
                "filename_prefix": config.output.filename_prefix,
            },
        }
        CONFIG_PATH.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")
        self._append_log(self._t("config_saved"))
        self._set_status(self._t("config_saved"), COLORS["info_bg"], COLORS["info_text"])
        self._refresh_side_status()

    def _config_from_form(self) -> AppConfig:
        mode = self.mode_var.get().strip()
        if mode not in {"local_eml", "imap"}:
            raise ValueError(self._t("mode_error"))
        password_env_name = self.password_env_var.get().strip()
        password = os.environ.get(password_env_name, "") if password_env_name else ""
        if mode == "imap" and not password:
            raise ValueError(f"{self._t('missing_env')} {password_env_name}")
        output_folder = self.output_folder_var.get().strip()
        if not Path(output_folder).expanduser().is_dir():
            raise ValueError(f"{self._t('missing_output')} {output_folder}")
        return AppConfig(
            input=InputConfig(mode=mode, test_folder=self.test_folder_var.get().strip() or "test_emails"),
            email=EmailConfig(
                imap_host=self.imap_host_var.get().strip(),
                imap_port=_parse_int(self.imap_port_var.get(), self._t("port"), self._t),
                username=self.username_var.get().strip(),
                password=password,
                mailbox=self.mailbox_var.get().strip() or "INBOX",
                max_unread=_parse_int(self.max_unread_var.get(), self._t("max_unread"), self._t),
            ),
            llm=LlmConfig(
                endpoint=self.endpoint_var.get().strip(),
                model=self.model_var.get().strip(),
                temperature=_parse_float(self.temperature_var.get(), self._t("temperature"), self._t),
                max_tokens=_parse_int(self.max_tokens_var.get(), self._t("max_tokens"), self._t),
                timeout_seconds=_parse_int(self.timeout_var.get(), self._t("timeout_sec"), self._t),
            ),
            llm_server=self._llama_server_config_from_form(),
            summary=SummaryConfig(
                language="Chinese",
                max_email_chars=_parse_int(self.max_email_chars_var.get(), self._t("max_email_chars"), self._t),
            ),
            output=OutputConfig(
                folder=output_folder,
                filename_prefix=self.filename_prefix_var.get().strip() or "unread_email_summary",
            ),
        )

    def _llama_server_config_from_form(self) -> LlamaServerConfig:
        return LlamaServerConfig(
            executable_path=self.llama_exe_var.get().strip(),
            model_path=self.llama_model_path_var.get().strip(),
            host=self.llama_host_var.get().strip() or "127.0.0.1",
            port=_parse_int(self.llama_port_var.get(), self._t("port"), self._t),
            context_size=_parse_int(self.llama_context_var.get(), self._t("context"), self._t),
        )

    def _refresh_side_status(self) -> None:
        self.mode_badge.set_value(self.mode_var.get())

    def _set_status(self, text: str, bg, fg) -> None:
        self.status_pill.configure(text=text, fg_color=bg, text_color=fg)

    def _on_close(self) -> None:
        self.llama_manager.stop()
        self.destroy()


class _Panel(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkBaseClass, title: str) -> None:
        super().__init__(
            parent,
            corner_radius=18,
            fg_color=COLORS["panel"],
            border_width=1,
            border_color=COLORS["border"],
        )
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text"],
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(16, 8))
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 18))


class _InfoBlock(ctk.CTkFrame):
    def __init__(self, parent: ctk.CTkBaseClass, label: str, value: str) -> None:
        super().__init__(parent, corner_radius=16, fg_color=COLORS["surface"])
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text=label,
            font=ctk.CTkFont(size=12),
            text_color=COLORS["muted"],
        ).grid(row=0, column=0, sticky="w", padx=14, pady=(12, 0))
        self.value_label = ctk.CTkLabel(
            self,
            text=value,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["text"],
        )
        self.value_label.grid(row=1, column=0, sticky="w", padx=14, pady=(0, 12))

    def set_value(self, value: str) -> None:
        self.value_label.configure(text=value)


def _label(parent: ctk.CTkBaseClass, text: str) -> ctk.CTkLabel:
    return ctk.CTkLabel(parent, text=text, text_color=COLORS["muted"], font=ctk.CTkFont(size=13))


def _entry(parent: ctk.CTkBaseClass, variable: ctk.StringVar) -> ctk.CTkEntry:
    return ctk.CTkEntry(
        parent,
        textvariable=variable,
        height=36,
        corner_radius=12,
        border_width=1,
        border_color=COLORS["border"],
        fg_color=COLORS["surface"],
        text_color=COLORS["text"],
    )


def _secondary_button(parent: ctk.CTkBaseClass, text: str, command) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        text=text,
        height=36,
        corner_radius=12,
        fg_color=COLORS["panel_soft"],
        hover_color=COLORS["secondary_hover"],
        text_color=COLORS["text"],
        command=command,
    )


def _sidebar_button(parent: ctk.CTkBaseClass, text: str, command) -> ctk.CTkButton:
    return ctk.CTkButton(
        parent,
        text=text,
        height=38,
        corner_radius=12,
        fg_color=COLORS["panel_soft"],
        hover_color=COLORS["secondary_hover"],
        text_color=COLORS["text"],
        command=command,
    )


def _parse_int(value: str, label: str, translate) -> int:
    try:
        parsed = int(value)
    except ValueError as exc:
        raise ValueError(f"{label} {translate('must_integer')}") from exc
    if parsed <= 0:
        raise ValueError(f"{label} {translate('must_positive')}")
    return parsed


def _parse_float(value: str, label: str, translate) -> float:
    try:
        parsed = float(value)
    except ValueError as exc:
        raise ValueError(f"{label} {translate('must_number')}") from exc
    if parsed < 0:
        raise ValueError(f"{label} {translate('not_negative')}")
    return parsed


def _read_ui_settings() -> tuple[str, str]:
    try:
        raw = yaml.safe_load(CONFIG_PATH.read_text(encoding="utf-8")) or {}
    except OSError:
        raw = {}
    ui = raw.get("ui", {})
    if not isinstance(ui, dict):
        ui = {}
    theme = str(ui.get("theme", "system")).strip().lower()
    language = str(ui.get("language", "zh")).strip().lower()
    if theme not in {"light", "dark", "system"}:
        theme = "system"
    if language not in {"zh", "en"}:
        language = "zh"
    return theme, language


def _appearance_mode(theme: str) -> str:
    return {"light": "Light", "dark": "Dark", "system": "System"}[theme]


def _theme_key_from_display(display: str) -> str:
    for labels in THEME_LABELS.values():
        for key, label in labels.items():
            if display == label:
                return key
    return "system"


def main() -> None:
    app = EmailSummaryApp()
    app.mainloop()


if __name__ == "__main__":
    main()
