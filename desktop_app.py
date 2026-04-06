from __future__ import annotations

import os
import subprocess
import sys
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import messagebox, ttk
from typing import Any, Dict, List, Optional

from app_settings import load_settings, save_settings
from auth import change_password, create_user, delete_user_account, slugify_username, verify_user
from control import clear_session_state, clear_stop, read_session_state, request_stop
from model import (
    delete_user_data,
    read_session_metadata,
    reset_user_profile,
    summarize_user_sessions,
    train_user_model,
    user_profile_status,
)
from startup_manager import is_startup_enabled, set_startup_enabled

def _runtime_base_dir() -> str:
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


BASE_DIR = _runtime_base_dir()
LOGGER_SCRIPT = os.path.join(BASE_DIR, "logger.py")
MONITOR_SCRIPT = os.path.join(BASE_DIR, "monitor.py")
PRIVACY_POLICY_PATH = os.path.join(BASE_DIR, "PRIVACY_POLICY.md")
PRIVACY_POLICY_VERSION = "2026-04-06"

APP_BG = "#050b14"
SURFACE_BG = "#09111f"
CARD_BG = "#0f172a"
CARD_BG_2 = "#111c31"
PRIMARY = "#f97316"
PRIMARY_DARK = "#ea580c"
ACCENT = "#22d3ee"
TEXT = "#e5eefc"
MUTED = "#94a3b8"
SUCCESS_BG = "#062e1f"
SUCCESS_FG = "#4ade80"
WARN_BG = "#3b2506"
WARN_FG = "#fbbf24"
DANGER_BG = "#3b0b14"
DANGER_FG = "#fb7185"
INFO_BG = "#0a2540"
INFO_FG = "#60a5fa"
LINE = "#1f2a44"
SOFT_PANEL = "#0b1424"
SOFT_PANEL_2 = "#0d1a2f"
REFRESH_MS = 1500
MONITOR_START_POLL_MS = 100
MONITOR_START_GRACE_MS = 1500
FORCED_SIGNOUT_POLL_MS = 100
MIN_ENROLLMENT_SESSIONS = 3
THEME_PRESETS: Dict[str, Dict[str, str]] = {
    "dark": {
        "app_bg": "#050b14",
        "surface_bg": "#09111f",
        "card_bg": "#0f172a",
        "card_bg_2": "#111c31",
        "text": "#e5eefc",
        "muted": "#94a3b8",
        "line": "#1f2a44",
        "entry_bg": "#08101d",
        "table_bg": "#0a1220",
        "table_head_bg": "#111c31",
    },
    "light": {
        "app_bg": "#f3f6fb",
        "surface_bg": "#eaf0f8",
        "card_bg": "#ffffff",
        "card_bg_2": "#eef4ff",
        "text": "#12233a",
        "muted": "#4d617a",
        "line": "#cbd8ea",
        "entry_bg": "#ffffff",
        "table_bg": "#ffffff",
        "table_head_bg": "#e9f1ff",
    },
}

LANG = {
    "en": {
        "app_title": "BioAuth Beta // Security Workspace",
        "overline": "SECURITY WORKSPACE",
        "header_title": "BioAuth Beta",
        "header_subtitle": "A modern continuous-auth desktop experience that learns your behavior, monitors risk, and protects your device in the background.",
        "hero_chip": "Realtime protection",
        "auth_status": "Create an account or sign in to continue.",
        "signin_title": "Sign in",
        "signup_title": "Create account",
        "username": "Username",
        "password": "Password",
        "display_name": "Display name",
        "signin_btn": "Sign in",
        "signup_btn": "Create account",
        "signin_help": "Sign in to access your protected workspace and risk-aware session controls.",
        "signup_help": "Your behavioral profile stays on this device and is built only from your own sessions.",
        "security_flow": "Security flow",
        "flow_1": "1. Create your account and sign in.",
        "flow_2": "2. Complete 3 short enrollment sessions.",
        "flow_3": "3. Train your profile once.",
        "flow_4": "4. Start protected sessions daily.",
        "flow_footer": "BioAuth watches quietly in the background and can lock the laptop screen if risk rises too high.",
        "welcome": "Welcome, {name}",
        "home_subtitle": "Your profile, trust status, and recent session activity appear below.",
        "history_btn": "Session history",
        "settings_btn": "Settings",
        "logout_btn": "Logout",
        "card_account": "Account",
        "card_profile": "Profile",
        "card_protection": "Protection",
        "enrollment_console": "Enrollment console",
        "enrollment_guide": "Complete 3 short enrollment sessions so BioAuth can learn your behavior.",
        "enrollment_progress": "{count}/3 enrollment sessions saved",
        "control_center": "Control center",
        "control_help": "Use enrollment to teach the app your behavior. When the profile is ready, protected sessions will monitor risk and can lock the laptop if danger becomes high.",
        "start_enroll": "Start enrollment session",
        "train_profile": "Train my profile",
        "start_protected": "Start protected session",
        "stop_session": "Stop current session",
        "recent_sessions": "Recent sessions",
        "recent_help": "Review your latest enrollment and protected sessions here.",
        "col_created": "Created",
        "col_kind": "Session type",
        "col_decision": "Result",
        "col_keyboard": "Keyboard",
        "col_mouse": "Mouse",
        "view_selected": "View selected session",
        "account_username": "Username: {value}",
        "account_created": "Created: {value}",
        "account_last_login": "Last sign in: {value}",
        "profile_saved": "Enrollment sessions: {value} saved",
        "profile_ready": "Profile ready: {value}",
        "profile_trained": "Last trained: {value}",
        "ready_yes": "Yes",
        "ready_no": "Not yet",
        "protection_status": "Status: {value}",
        "protection_decision": "Trust decision: {value}",
        "protection_risk": "Risk: {value}",
        "protection_avg": "Average risk: {value}",
        "protection_elapsed": "Elapsed time: {value}",
        "status_active": "Active",
        "status_idle": "Idle",
        "elapsed_none": "Not running",
        "guide_profile_ready": "Your profile is ready. Start protected sessions whenever you use the app.",
        "guide_profile_not_ready": "Save {remaining} more enrollment session(s), then train your profile.",
        "chip_idle": "Protection idle",
        "chip_active": "Protection active",
        "chip_warn": "Review behavior",
        "chip_danger": "High risk detected",
        "status_active_msg": "Protection active. Decision: {decision}. Risk: {risk}. Average risk: {avg}. Elapsed: {elapsed}.",
        "status_profile_ready": "Your profile is ready. Start a protected session when you want BioAuth to watch in the background.",
        "status_profile_not_ready": "Complete your enrollment sessions and train your profile.",
        "no_sessions": "No saved sessions yet",
        "account_created_msg": "Account created. Complete 3 short sessions to build your profile.",
        "signin_success": "Signed in successfully.",
        "already_running": "A session is already running. Stop it first.",
        "enrollment_started": "Enrollment started. Use the app normally, then click Stop current session.",
        "enrollment_running": "Enrollment is already running.",
        "profile_not_ready": "Your profile is not ready yet. Complete 3 enrollment sessions, then train your profile.",
        "protected_started": "Protected session started. BioAuth is now watching in the background.",
        "stop_requested": "Stop requested. Please wait a few seconds for the session to finish saving.",
        "training_running": "Training is already running.",
        "training_wait": "Training your profile... please wait.",
        "training_done": "Training finished.",
        "profile_ready_title": "Profile ready",
        "profile_ready_msg": "Your profile is ready. You can now start protected sessions.",
        "wizard_title": "Getting started",
        "wizard_header": "Welcome to BioAuth",
        "wizard_subtitle": "Here is the shortest path to get protected.",
        "wizard_step_1": "Create your account and sign in.",
        "wizard_step_2": "Save 3 short enrollment sessions.",
        "wizard_step_3": "Train your profile once.",
        "wizard_step_4": "Use protected sessions daily.",
        "wizard_progress": "Current progress: {count}/3 enrollment sessions saved.",
        "got_it": "Got it",
        "history_title": "Session history",
        "history_subtitle": "Your most recent enrollment and protected sessions.",
        "history_open": "Open selected session",
        "settings_title": "Settings",
        "settings_subtitle": "Manage your password, profile, and local data.",
        "change_password": "Change password",
        "current_password": "Current password",
        "new_password": "New password",
        "update_password": "Update password",
        "password_updated_title": "Password updated",
        "password_updated_msg": "Your password was updated successfully.",
        "profile_section": "Profile",
        "profile_section_help": "You can retrain using your saved enrollment sessions, or reset the profile and start over.",
        "retrain_profile": "Retrain profile",
        "reset_profile": "Reset profile",
        "reset_profile_confirm": "Delete the current trained profile and keep your saved sessions?",
        "reset_profile_title": "Reset profile",
        "danger_zone": "Danger zone",
        "danger_help": "Delete your account and all local BioAuth data for this user.",
        "delete_account_btn": "Delete account and data",
        "delete_account_confirm": "This will remove your account, profile, and all saved sessions on this device. Continue?",
        "delete_account_title": "Delete account",
        "deleted_account_msg": "Your account and local data were deleted.",
        "session_details_title": "Session details",
        "session_select_first": "Select a session first.",
        "session_read_fail": "Could not read this session.",
        "detail_session_id": "Session ID: {value}",
        "detail_created": "Created: {value}",
        "detail_type": "Type: {value}",
        "detail_decision": "Decision: {value}",
        "detail_keyboard": "Keyboard rows: {value}",
        "detail_mouse": "Mouse rows: {value}",
        "detail_privacy": "Privacy mode: {value}",
        "detail_folder": "Folder: {value}",
        "alert_warn_title": "Unusual behavior",
        "alert_warn_msg": "We noticed unusual behavior in this session. Please keep using the app normally.",
        "alert_lock_title": "Session locked",
        "alert_lock_msg": "This app was locked because we detected unusual behavior. Please sign in again.",
        "alert_screen_lock_msg": "Your laptop screen was locked because we detected unusual behavior. Sign in again after unlocking your device.",
        "forced_signout": "The app was locked. Please sign in again to continue.",
        "lang_label": "Language",
    },
    "ar": {
        "app_title": "بايو أوث بيتا // مساحة الحماية",
        "overline": "مساحة الحماية",
        "header_title": "بايو أوث بيتا",
        "header_subtitle": "تجربة سطح مكتب حديثة للمصادقة المستمرة تتعلم سلوكك، تراقب المخاطر، وتحمي جهازك في الخلفية.",
        "hero_chip": "حماية لحظية",
        "auth_status": "أنشئ حسابًا أو سجّل الدخول للمتابعة.",
        "signin_title": "تسجيل الدخول",
        "signup_title": "إنشاء حساب",
        "username": "اسم المستخدم",
        "password": "كلمة المرور",
        "display_name": "الاسم الظاهر",
        "signin_btn": "دخول",
        "signup_btn": "إنشاء الحساب",
        "signin_help": "سجّل الدخول للوصول إلى مساحة العمل المحمية والتحكم الذكي بالجلسات.",
        "signup_help": "يتم حفظ ملفك السلوكي على هذا الجهاز فقط ويتم بناؤه من جلساتك أنت فقط.",
        "security_flow": "خطوات الحماية",
        "flow_1": "1. أنشئ حسابك وسجّل الدخول.",
        "flow_2": "2. أكمل 3 جلسات تعريف قصيرة.",
        "flow_3": "3. درّب ملفك السلوكي مرة واحدة.",
        "flow_4": "4. ابدأ الجلسات المحمية يوميًا.",
        "flow_footer": "يعمل BioAuth بهدوء في الخلفية ويمكنه قفل شاشة اللابتوب إذا ارتفع الخطر كثيرًا.",
        "welcome": "مرحبًا، {name}",
        "home_subtitle": "يظهر أدناه ملفك السلوكي، مستوى الثقة، ونشاط الجلسات الأخيرة.",
        "history_btn": "سجل الجلسات",
        "settings_btn": "الإعدادات",
        "logout_btn": "تسجيل الخروج",
        "card_account": "الحساب",
        "card_profile": "الملف السلوكي",
        "card_protection": "الحماية",
        "enrollment_console": "لوحة التعريف الأولي",
        "enrollment_guide": "أكمل 3 جلسات تعريف قصيرة حتى يتعلم BioAuth سلوكك.",
        "enrollment_progress": "{count}/3 جلسات تعريف محفوظة",
        "control_center": "مركز التحكم",
        "control_help": "استخدم جلسات التعريف الأولي لتعليم التطبيق سلوكك. وعندما يصبح الملف جاهزًا ستقوم الجلسات المحمية بمراقبة الخطر ويمكنها قفل اللابتوب إذا أصبح الخطر مرتفعًا.",
        "start_enroll": "بدء جلسة تعريف",
        "train_profile": "تدريب ملفي السلوكي",
        "start_protected": "بدء جلسة محمية",
        "stop_session": "إيقاف الجلسة الحالية",
        "recent_sessions": "الجلسات الأخيرة",
        "recent_help": "راجع آخر جلسات التعريف والجلسات المحمية هنا.",
        "col_created": "وقت الإنشاء",
        "col_kind": "نوع الجلسة",
        "col_decision": "النتيجة",
        "col_keyboard": "لوحة المفاتيح",
        "col_mouse": "الماوس",
        "view_selected": "عرض الجلسة المحددة",
        "account_username": "اسم المستخدم: {value}",
        "account_created": "تاريخ الإنشاء: {value}",
        "account_last_login": "آخر تسجيل دخول: {value}",
        "profile_saved": "جلسات التعريف المحفوظة: {value}",
        "profile_ready": "جاهزية الملف: {value}",
        "profile_trained": "آخر تدريب: {value}",
        "ready_yes": "نعم",
        "ready_no": "ليس بعد",
        "protection_status": "الحالة: {value}",
        "protection_decision": "قرار الثقة: {value}",
        "protection_risk": "الخطر: {value}",
        "protection_avg": "متوسط الخطر: {value}",
        "protection_elapsed": "مدة الجلسة: {value}",
        "status_active": "نشطة",
        "status_idle": "متوقفة",
        "elapsed_none": "لا توجد جلسة",
        "guide_profile_ready": "ملفك السلوكي جاهز. ابدأ جلسة محمية كلما استخدمت التطبيق.",
        "guide_profile_not_ready": "احفظ {remaining} جلسة تعريف إضافية ثم درّب ملفك السلوكي.",
        "chip_idle": "الحماية متوقفة",
        "chip_active": "الحماية فعالة",
        "chip_warn": "راجع السلوك",
        "chip_danger": "تم رصد خطر مرتفع",
        "status_active_msg": "الحماية فعالة. القرار: {decision}. الخطر: {risk}. متوسط الخطر: {avg}. مدة الجلسة: {elapsed}.",
        "status_profile_ready": "ملفك السلوكي جاهز. ابدأ جلسة محمية عندما تريد أن يراقبك BioAuth في الخلفية.",
        "status_profile_not_ready": "أكمل جلسات التعريف ثم درّب ملفك السلوكي.",
        "no_sessions": "لا توجد جلسات محفوظة بعد",
        "account_created_msg": "تم إنشاء الحساب. أكمل 3 جلسات قصيرة لبناء ملفك السلوكي.",
        "signin_success": "تم تسجيل الدخول بنجاح.",
        "already_running": "توجد جلسة تعمل بالفعل. أوقفها أولًا.",
        "enrollment_started": "بدأت جلسة التعريف. استخدم التطبيق بشكل طبيعي ثم اضغط إيقاف الجلسة الحالية.",
        "enrollment_running": "جلسة التعريف تعمل بالفعل.",
        "profile_not_ready": "ملفك السلوكي غير جاهز بعد. أكمل 3 جلسات تعريف ثم درّبه.",
        "protected_started": "بدأت الجلسة المحمية. BioAuth يراقب الآن في الخلفية.",
        "stop_requested": "تم طلب الإيقاف. انتظر بضع ثوانٍ حتى يتم حفظ الجلسة.",
        "training_running": "التدريب يعمل بالفعل.",
        "training_wait": "جاري تدريب ملفك السلوكي... انتظر قليلًا.",
        "training_done": "انتهى التدريب.",
        "profile_ready_title": "الملف جاهز",
        "profile_ready_msg": "ملفك السلوكي جاهز الآن. يمكنك بدء الجلسات المحمية.",
        "wizard_title": "البدء السريع",
        "wizard_header": "مرحبًا بك في BioAuth",
        "wizard_subtitle": "هذا هو أسرع طريق لتفعيل الحماية.",
        "wizard_step_1": "أنشئ حسابك وسجّل الدخول.",
        "wizard_step_2": "احفظ 3 جلسات تعريف قصيرة.",
        "wizard_step_3": "درّب ملفك السلوكي مرة واحدة.",
        "wizard_step_4": "استخدم الجلسات المحمية يوميًا.",
        "wizard_progress": "التقدم الحالي: {count}/3 جلسات تعريف محفوظة.",
        "got_it": "فهمت",
        "history_title": "سجل الجلسات",
        "history_subtitle": "أحدث جلسات التعريف والجلسات المحمية الخاصة بك.",
        "history_open": "فتح الجلسة المحددة",
        "settings_title": "الإعدادات",
        "settings_subtitle": "إدارة كلمة المرور والملف السلوكي والبيانات المحلية.",
        "change_password": "تغيير كلمة المرور",
        "current_password": "كلمة المرور الحالية",
        "new_password": "كلمة المرور الجديدة",
        "update_password": "تحديث كلمة المرور",
        "password_updated_title": "تم تحديث كلمة المرور",
        "password_updated_msg": "تم تحديث كلمة مرورك بنجاح.",
        "profile_section": "الملف السلوكي",
        "profile_section_help": "يمكنك إعادة التدريب باستخدام جلسات التعريف المحفوظة أو إعادة ضبط الملف والبدء من جديد.",
        "retrain_profile": "إعادة تدريب الملف",
        "reset_profile": "إعادة ضبط الملف",
        "reset_profile_confirm": "هل تريد حذف الملف المدرّب الحالي مع الاحتفاظ بالجلسات المحفوظة؟",
        "reset_profile_title": "إعادة ضبط الملف",
        "danger_zone": "منطقة الخطر",
        "danger_help": "حذف الحساب وكل بيانات BioAuth المحلية لهذا المستخدم.",
        "delete_account_btn": "حذف الحساب والبيانات",
        "delete_account_confirm": "سيؤدي هذا إلى حذف حسابك وملفك السلوكي وكل الجلسات المحفوظة على هذا الجهاز. هل تريد المتابعة؟",
        "delete_account_title": "حذف الحساب",
        "deleted_account_msg": "تم حذف الحساب والبيانات المحلية الخاصة بك.",
        "session_details_title": "تفاصيل الجلسة",
        "session_select_first": "اختر جلسة أولًا.",
        "session_read_fail": "تعذر قراءة هذه الجلسة.",
        "detail_session_id": "معرّف الجلسة: {value}",
        "detail_created": "وقت الإنشاء: {value}",
        "detail_type": "النوع: {value}",
        "detail_decision": "القرار: {value}",
        "detail_keyboard": "صفوف لوحة المفاتيح: {value}",
        "detail_mouse": "صفوف الماوس: {value}",
        "detail_privacy": "وضع الخصوصية: {value}",
        "detail_folder": "المجلد: {value}",
        "alert_warn_title": "سلوك غير معتاد",
        "alert_warn_msg": "لاحظنا سلوكًا غير معتاد في هذه الجلسة. يرجى الاستمرار باستخدام التطبيق بشكل طبيعي.",
        "alert_lock_title": "تم قفل الجلسة",
        "alert_lock_msg": "تم قفل التطبيق لأننا اكتشفنا سلوكًا غير معتاد. يرجى تسجيل الدخول مرة أخرى.",
        "alert_screen_lock_msg": "تم قفل شاشة اللابتوب لأننا اكتشفنا سلوكًا غير معتاد. بعد فتح الجهاز، سجّل الدخول مرة أخرى.",
        "forced_signout": "تم قفل التطبيق. يرجى تسجيل الدخول مرة أخرى للمتابعة.",
        "lang_label": "اللغة",
    },
}


def _spawn_command(worker: str, *args: str) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, worker, *args]
    if worker == "--worker-logger":
        return [sys.executable, LOGGER_SCRIPT, *args]
    if worker == "--worker-monitor":
        return [sys.executable, MONITOR_SCRIPT, *args]
    return [sys.executable, *args]


def _run_worker_if_requested() -> None:
    if len(sys.argv) < 2:
        return

    worker = sys.argv[1]
    if worker == "--worker-logger":
        sys.argv = [LOGGER_SCRIPT, *sys.argv[2:]]
        from logger import run_logger
        run_logger()
        raise SystemExit(0)

    if worker == "--worker-monitor":
        sys.argv = [MONITOR_SCRIPT, *sys.argv[2:]]
        from monitor import monitor
        monitor()
        raise SystemExit(0)



class BioAuthDesktopApp(tk.Tk):
    def __init__(self, background: bool = False) -> None:
        super().__init__()
        self.background_mode = background
        self.app_settings = load_settings()
        self.theme_mode = str(self.app_settings.get("theme", "dark")).strip().lower()
        if self.theme_mode not in THEME_PRESETS:
            self.theme_mode = "dark"
        self.monitor_interval_sec = int(self.app_settings.get("monitor_interval_sec", 12) or 12)
        self.monitor_interval_sec = max(5, min(120, self.monitor_interval_sec))
        self.language = tk.StringVar(value="en")
        self.current_user: Optional[Dict[str, Any]] = None
        self.running_processes: Dict[str, subprocess.Popen] = {}
        self.status_message = tk.StringVar(value="")
        self.training_in_progress = False
        self._wizard_shown_for: set[str] = set()
        self._last_popup_signature: Optional[str] = None
        self._history_window: Optional[tk.Toplevel] = None
        self._settings_window: Optional[tk.Toplevel] = None
        self._resume_protection_after_signin = False
        self._pending_monitor_start = False
        self._pending_monitor_user_id: Optional[str] = None
        self._monitor_start_deadline = 0.0
        self._pending_forced_signout = False
        self._pending_forced_signout_resume = False

        self.configure(bg=THEME_PRESETS[self.theme_mode]["app_bg"])
        self.geometry("1280x860")
        self.minsize(1100, 760)
        try:
            self.iconbitmap(os.path.join(BASE_DIR, "bioauth.ico"))
        except Exception:
            pass

        self._configure_style()
        self._build_shell()
        self._build_auth_view()
        self._build_home_view()
        self._apply_language()
        if not self._ensure_privacy_consent():
            self.destroy()
            raise SystemExit(0)
        self.show_auth_view()
        if background:
            self.withdraw()
        self.protocol("WM_DELETE_WINDOW", self._on_close)
        self.after(REFRESH_MS, self._periodic_refresh)

    def _ensure_privacy_consent(self) -> bool:
        """
        Require explicit consent before monitoring keyboard/mouse dynamics.
        In background mode, do not run silently without consent.
        """
        settings = self.app_settings or {}
        accepted = bool(settings.get("consent_accepted"))
        version_ok = str(settings.get("consent_version", "")).strip() == PRIVACY_POLICY_VERSION
        if accepted and version_ok:
            return True

        if self.background_mode:
            return False

        win = tk.Toplevel(self)
        win.title("BioAuth Consent & Privacy")
        win.configure(bg=THEME_PRESETS[self.theme_mode]["app_bg"])
        win.geometry("820x640")
        win.minsize(780, 580)
        win.transient(self)
        win.grab_set()

        palette = THEME_PRESETS[self.theme_mode]
        header = tk.Label(
            win,
            text="Consent required (first run)",
            bg=palette["app_bg"],
            fg=palette["text"],
            font=("Segoe UI", 14, "bold"),
        )
        header.pack(padx=18, pady=(18, 8), anchor="w")

        subtitle = tk.Label(
            win,
            text=(
                "BioAuth monitors keyboard/mouse dynamics locally to estimate risk and may lock the workstation.\n"
                "Please review and accept the Privacy Policy before using the app."
            ),
            bg=palette["app_bg"],
            fg=palette["muted"],
            justify="left",
            font=("Segoe UI", 10),
        )
        subtitle.pack(padx=18, pady=(0, 12), anchor="w")

        frame = ttk.Frame(win, style="App.TFrame")
        frame.pack(fill="both", expand=True, padx=18, pady=(0, 10))

        text = tk.Text(
            frame,
            wrap="word",
            bg=palette.get("entry_bg", palette["card_bg"]),
            fg=palette["text"],
            insertbackground=palette["text"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=palette["line"],
        )
        scroll = ttk.Scrollbar(frame, orient="vertical", command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        policy_text = ""
        try:
            if os.path.exists(PRIVACY_POLICY_PATH):
                with open(PRIVACY_POLICY_PATH, "r", encoding="utf-8") as f:
                    policy_text = f.read()
        except Exception:
            policy_text = ""
        if not policy_text:
            policy_text = "Privacy policy file was not found in this installation."
        text.insert("1.0", policy_text)
        text.configure(state="disabled")

        accepted_var = tk.BooleanVar(value=False)
        chk = ttk.Checkbutton(win, text="I have read and accept the Privacy Policy.", variable=accepted_var)
        chk.pack(padx=18, pady=(4, 10), anchor="w")

        btns = ttk.Frame(win, style="App.TFrame")
        btns.pack(fill="x", padx=18, pady=(0, 18))

        def _open_policy():
            try:
                if os.path.exists(PRIVACY_POLICY_PATH):
                    webbrowser.open(PRIVACY_POLICY_PATH)
                else:
                    webbrowser.open("https://github.com/alakhrs543-maker/BioAuth")
            except Exception:
                pass

        def _decline():
            win._result = False  # type: ignore[attr-defined]
            win.destroy()

        def _accept():
            if not accepted_var.get():
                messagebox.showwarning("Consent required", "Please check the acceptance box to continue.")
                return
            save_settings(
                {
                    "consent_accepted": True,
                    "consent_version": PRIVACY_POLICY_VERSION,
                    "consent_accepted_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                }
            )
            self.app_settings = load_settings()
            win._result = True  # type: ignore[attr-defined]
            win.destroy()

        ttk.Button(btns, text="Open policy", command=_open_policy).pack(side="left")
        ttk.Button(btns, text="Decline", command=_decline).pack(side="right")
        ttk.Button(btns, text="Accept", command=_accept).pack(side="right", padx=(0, 10))

        win._result = False  # type: ignore[attr-defined]
        self.wait_window(win)
        return bool(getattr(win, "_result", False))

    def _tr(self, key: str, **kwargs) -> str:
        lang = self.language.get() if self.language.get() in LANG else "en"
        text = LANG.get(lang, {}).get(key, LANG["en"].get(key, key))
        try:
            return text.format(**kwargs)
        except Exception:
            return text

    def _is_ar(self) -> bool:
        return self.language.get() == "ar"

    def _close_aux_windows(self) -> None:
        for attr in ("_history_window", "_settings_window"):
            win = getattr(self, attr)
            if win is not None and win.winfo_exists():
                try:
                    win.destroy()
                except Exception:
                    pass
            setattr(self, attr, None)

    def set_language(self, lang: str) -> None:
        if lang not in LANG:
            return
        self.language.set(lang)
        self._close_aux_windows()
        self._apply_language()
        if self.current_user:
            self.refresh_home_view()
        else:
            self.show_auth_view()

    def set_theme(self, mode: str) -> None:
        mode = str(mode or "").strip().lower()
        if mode not in THEME_PRESETS:
            return
        self.theme_mode = mode
        self.app_settings = save_settings({"theme": mode, "monitor_interval_sec": self.monitor_interval_sec})
        self.configure(bg=THEME_PRESETS[self.theme_mode]["app_bg"])
        self._configure_style()
        self._apply_language()
        if self.current_user:
            self.refresh_home_view()

    def _configure_style(self) -> None:
        style = ttk.Style(self)
        palette = THEME_PRESETS.get(self.theme_mode, THEME_PRESETS["dark"])
        app_bg = palette["app_bg"]
        card_bg = palette["card_bg"]
        card_bg_2 = palette["card_bg_2"]
        text = palette["text"]
        muted = palette["muted"]
        line = palette["line"]
        entry_bg = palette["entry_bg"]
        table_bg = palette["table_bg"]
        table_head_bg = palette["table_head_bg"]
        try:
            style.theme_use("clam")
        except Exception:
            pass
        style.configure("App.TFrame", background=app_bg)
        style.configure("Surface.TFrame", background=app_bg)
        style.configure("Card.TFrame", background=card_bg, relief="flat")
        style.configure("AccentCard.TFrame", background=card_bg_2)
        style.configure("Header.TLabel", background=app_bg, foreground=text, font=("Segoe UI", 32, "bold"))
        style.configure("Overline.TLabel", background=app_bg, foreground=ACCENT, font=("Segoe UI", 10, "bold"))
        style.configure("Sub.TLabel", background=app_bg, foreground=muted, font=("Segoe UI", 12))
        style.configure("Section.TLabel", background=card_bg, foreground=text, font=("Segoe UI Semibold", 16, "bold"))
        style.configure("SectionApp.TLabel", background=app_bg, foreground=text, font=("Segoe UI Semibold", 16, "bold"))
        style.configure("Body.TLabel", background=app_bg, foreground=text, font=("Segoe UI", 11))
        style.configure("CardBody.TLabel", background=card_bg, foreground=text, font=("Segoe UI", 11))
        style.configure("Muted.TLabel", background=app_bg, foreground=muted, font=("Segoe UI", 10))
        style.configure("CardMuted.TLabel", background=card_bg, foreground=muted, font=("Segoe UI", 10))
        style.configure("TEntry", padding=11, relief="flat", fieldbackground=entry_bg, foreground=text, insertcolor=text, bordercolor=line, lightcolor=line, darkcolor=line)
        style.configure("Primary.TButton", font=("Segoe UI", 11, "bold"), padding=(18, 12), foreground="white", background=PRIMARY, borderwidth=0)
        style.map("Primary.TButton", background=[("active", PRIMARY_DARK), ("disabled", "#243145")], foreground=[("disabled", "#90a4c2")])
        style.configure("Secondary.TButton", font=("Segoe UI", 11), padding=(16, 12), foreground=text, background="#13213a", bordercolor=line, lightcolor=line, darkcolor=line)
        style.map("Secondary.TButton", background=[("active", "#1a2947"), ("disabled", "#13213a")], foreground=[("disabled", muted)])
        style.configure("Danger.TButton", font=("Segoe UI", 11, "bold"), padding=(18, 12), foreground="#fecdd3", background="#3b0b14", borderwidth=0)
        style.map("Danger.TButton", background=[("active", "#4c0f1b"), ("disabled", "#261019")], foreground=[("disabled", muted)])
        style.configure("TProgressbar", troughcolor=entry_bg, background=PRIMARY, bordercolor=line, lightcolor=PRIMARY, darkcolor=PRIMARY)
        style.configure("Vertical.TScrollbar", background="#162238", troughcolor=app_bg, bordercolor=app_bg, arrowcolor=muted)
        style.configure("Treeview", rowheight=32, font=("Segoe UI", 10), background=table_bg, fieldbackground=table_bg, foreground=text, bordercolor=line)
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"), background=table_head_bg, foreground=text, bordercolor=line, padding=(8, 8))
        style.map("Treeview", background=[("selected", "#19355d")], foreground=[("selected", "#ffffff")])

    def _build_shell(self) -> None:
        palette = THEME_PRESETS.get(self.theme_mode, THEME_PRESETS["dark"])
        app_bg = palette["app_bg"]
        outer = ttk.Frame(self, style="App.TFrame")
        outer.pack(fill="both", expand=True)

        self.canvas = tk.Canvas(outer, bg=app_bg, highlightthickness=0, bd=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        scrollbar = ttk.Scrollbar(outer, orient="vertical", style="Vertical.TScrollbar", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.scroll_host = ttk.Frame(self.canvas, style="App.TFrame")
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scroll_host, anchor="nw")
        self.scroll_host.bind("<Configure>", self._sync_scrollregion)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self._bind_scroll_events()

        self.container = ttk.Frame(self.scroll_host, style="App.TFrame", padding=30)
        self.container.pack(fill="both", expand=True)

        top_strip = tk.Frame(self.container, bg=ACCENT, height=3)
        top_strip.pack(fill="x", pady=(0, 14))

        header = ttk.Frame(self.container, style="App.TFrame")
        header.pack(fill="x")

        left = ttk.Frame(header, style="App.TFrame")
        left.pack(side="left", fill="x", expand=True)
        self.overline_label = ttk.Label(left, style="Overline.TLabel")
        self.overline_label.pack(anchor="w")
        self.header_label = ttk.Label(left, style="Header.TLabel")
        self.header_label.pack(anchor="w", pady=(4, 0))
        self.header_subtitle_label = ttk.Label(left, style="Sub.TLabel", wraplength=860, justify="left")
        self.header_subtitle_label.pack(anchor="w", pady=(6, 0))

        right = ttk.Frame(header, style="App.TFrame")
        right.pack(side="right", anchor="ne")
        self.hero_chip = tk.Label(right, bg="#0a2540", fg="#93c5fd", font=("Segoe UI", 10, "bold"), padx=14, pady=9)
        self.hero_chip.pack(anchor="e", pady=(0, 10))
        lang_row = ttk.Frame(right, style="App.TFrame")
        lang_row.pack(anchor="e")
        self.lang_caption = ttk.Label(lang_row, style="Muted.TLabel")
        self.lang_caption.pack(side="left", padx=(0, 8))
        ttk.Button(lang_row, text="EN", style="Secondary.TButton", command=lambda: self.set_language("en")).pack(side="left", padx=(0, 6))
        ttk.Button(lang_row, text="AR", style="Secondary.TButton", command=lambda: self.set_language("ar")).pack(side="left")

        self.status_banner = tk.Label(
            self.container,
            textvariable=self.status_message,
            anchor="w",
            justify="left",
            bg=INFO_BG,
            fg=INFO_FG,
            font=("Segoe UI", 11, "bold"),
            padx=18,
            pady=14,
            bd=1,
            relief="solid",
            highlightthickness=1,
            highlightbackground=LINE,
        )
        self.status_banner.pack(fill="x", pady=(18, 20))

        self.auth_frame = ttk.Frame(self.container, style="App.TFrame")
        self.home_frame = ttk.Frame(self.container, style="App.TFrame")

    def _bind_scroll_events(self) -> None:
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)
        self.canvas.bind_all("<Button-4>", self._on_mousewheel)
        self.canvas.bind_all("<Button-5>", self._on_mousewheel)

    def _sync_scrollregion(self, _event=None) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfigure(self.canvas_window, width=event.width)

    def _on_mousewheel(self, event) -> None:
        try:
            if getattr(event, "num", None) == 5 or getattr(event, "delta", 0) < 0:
                delta = 1
            else:
                delta = -1
            self.canvas.yview_scroll(delta, "units")
        except Exception:
            pass

    def _reset_scroll_position(self) -> None:
        try:
            self.canvas.yview_moveto(0)
        except Exception:
            pass

    def _auth_card(self, parent: ttk.Frame) -> ttk.Frame:
        card = ttk.Frame(parent, style="Card.TFrame", padding=22)
        return card

    def _info_card(self, parent: ttk.Frame) -> ttk.Frame:
        card = ttk.Frame(parent, style="Card.TFrame", padding=18)
        card.title_label = ttk.Label(card, style="Section.TLabel")
        card.title_label.pack(anchor="w")
        card.body = ttk.Frame(card, style="Card.TFrame")
        card.body.pack(fill="x", pady=(12, 0))
        return card

    def _clear_info_card(self, card: ttk.Frame) -> None:
        for child in card.body.winfo_children():
            child.destroy()

    def _set_card_lines(self, card: ttk.Frame, lines: List[str]) -> None:
        self._clear_info_card(card)
        for line in lines:
            ttk.Label(card.body, text=line, style="CardBody.TLabel", wraplength=280, justify="left").pack(anchor="w", pady=2)

    def _build_auth_view(self) -> None:
        frame = self.auth_frame
        frame.columnconfigure(0, weight=1)
        frame.columnconfigure(1, weight=1)
        frame.columnconfigure(2, weight=1)

        left = self._auth_card(frame)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        tk.Frame(left, bg=ACCENT, height=2).pack(fill="x", pady=(0, 12))
        self.signin_title_label = ttk.Label(left, style="Section.TLabel")
        self.signin_title_label.pack(anchor="w", pady=(0, 16))
        self.login_username_label = ttk.Label(left, style="CardBody.TLabel")
        self.login_username_label.pack(anchor="w", pady=(0, 6))
        self.login_username = ttk.Entry(left, font=("Segoe UI", 12))
        self.login_username.pack(fill="x", pady=(0, 12), ipady=8)
        self.login_password_label = ttk.Label(left, style="CardBody.TLabel")
        self.login_password_label.pack(anchor="w", pady=(0, 6))
        self.login_password = ttk.Entry(left, show="*", font=("Segoe UI", 12))
        self.login_password.pack(fill="x", pady=(0, 16), ipady=8)
        self.signin_btn = ttk.Button(left, style="Primary.TButton", command=self.sign_in)
        self.signin_btn.pack(anchor="w")
        self.signin_help_label = ttk.Label(left, style="CardMuted.TLabel", wraplength=300, justify="left")
        self.signin_help_label.pack(anchor="w", pady=(14, 0))

        center = self._auth_card(frame)
        center.grid(row=0, column=1, sticky="nsew", padx=10)
        tk.Frame(center, bg=PRIMARY, height=2).pack(fill="x", pady=(0, 12))
        self.signup_title_label = ttk.Label(center, style="Section.TLabel")
        self.signup_title_label.pack(anchor="w", pady=(0, 16))
        self.signup_name_label = ttk.Label(center, style="CardBody.TLabel")
        self.signup_name_label.pack(anchor="w", pady=(0, 6))
        self.signup_name = ttk.Entry(center, font=("Segoe UI", 12))
        self.signup_name.pack(fill="x", pady=(0, 12), ipady=8)
        self.signup_username_label = ttk.Label(center, style="CardBody.TLabel")
        self.signup_username_label.pack(anchor="w", pady=(0, 6))
        self.signup_username = ttk.Entry(center, font=("Segoe UI", 12))
        self.signup_username.pack(fill="x", pady=(0, 12), ipady=8)
        self.signup_password_label = ttk.Label(center, style="CardBody.TLabel")
        self.signup_password_label.pack(anchor="w", pady=(0, 6))
        self.signup_password = ttk.Entry(center, show="*", font=("Segoe UI", 12))
        self.signup_password.pack(fill="x", pady=(0, 16), ipady=8)
        self.signup_btn = ttk.Button(center, style="Secondary.TButton", command=self.create_account)
        self.signup_btn.pack(anchor="w")
        self.signup_help_label = ttk.Label(center, style="CardMuted.TLabel", wraplength=300, justify="left")
        self.signup_help_label.pack(anchor="w", pady=(14, 0))

        right = ttk.Frame(frame, style="AccentCard.TFrame", padding=22)
        right.grid(row=0, column=2, sticky="nsew", padx=(10, 0))
        tk.Frame(right, bg=ACCENT, height=2).pack(fill="x", pady=(0, 12))
        self.flow_title_label = ttk.Label(right, style="Section.TLabel")
        self.flow_title_label.pack(anchor="w", pady=(0, 8))
        self.flow_labels = []
        for _ in range(4):
            lbl = ttk.Label(right, style="CardBody.TLabel", wraplength=280, justify="left")
            lbl.pack(anchor="w", pady=5)
            self.flow_labels.append(lbl)
        self.flow_footer_label = ttk.Label(right, style="CardMuted.TLabel", wraplength=280, justify="left")
        self.flow_footer_label.pack(anchor="w", pady=(14, 0))

        for widget in (self.login_username, self.login_password, self.signup_name, self.signup_username, self.signup_password):
            widget.bind("<Return>", self._auth_enter_pressed)

    def _build_home_view(self) -> None:
        frame = self.home_frame

        top = ttk.Frame(frame, style="App.TFrame")
        top.pack(fill="x")
        left = ttk.Frame(top, style="App.TFrame")
        left.pack(side="left", fill="x", expand=True)
        self.welcome_label = ttk.Label(left, style="Header.TLabel")
        self.welcome_label.pack(anchor="w")
        self.subtitle_label = ttk.Label(left, style="Sub.TLabel", wraplength=880, justify="left")
        self.subtitle_label.pack(anchor="w", pady=(2, 0))

        right = ttk.Frame(top, style="App.TFrame")
        right.pack(side="right", anchor="ne")
        self.trust_chip = tk.Label(right, bg=INFO_BG, fg=INFO_FG, font=("Segoe UI", 11, "bold"), padx=16, pady=9)
        self.trust_chip.pack(anchor="e", pady=(0, 10))
        tools = ttk.Frame(right, style="App.TFrame")
        tools.pack(anchor="e")
        self.history_btn = ttk.Button(tools, style="Secondary.TButton", command=self.open_history_window)
        self.history_btn.pack(side="left", padx=(0, 8))
        self.settings_btn = ttk.Button(tools, style="Secondary.TButton", command=self.open_settings_window)
        self.settings_btn.pack(side="left", padx=(0, 8))
        self.logout_btn = ttk.Button(tools, style="Secondary.TButton", command=self.logout)
        self.logout_btn.pack(side="left")

        status_cards = ttk.Frame(frame, style="App.TFrame")
        status_cards.pack(fill="x", pady=(18, 16))
        for i in range(3):
            status_cards.columnconfigure(i, weight=1)
        self.account_card = self._info_card(status_cards)
        self.account_card.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        self.profile_card = self._info_card(status_cards)
        self.profile_card.grid(row=0, column=1, sticky="nsew", padx=8)
        self.protection_card = self._info_card(status_cards)
        self.protection_card.grid(row=0, column=2, sticky="nsew", padx=(8, 0))

        self.onboarding_card = ttk.Frame(frame, style="Card.TFrame", padding=20)
        self.onboarding_card.pack(fill="x")
        tk.Frame(self.onboarding_card, bg=ACCENT, height=2).pack(fill="x", pady=(0, 10))
        self.onboarding_title = ttk.Label(self.onboarding_card, style="Section.TLabel")
        self.onboarding_title.pack(anchor="w")
        self.guide_text = ttk.Label(self.onboarding_card, style="CardMuted.TLabel", wraplength=1000, justify="left")
        self.guide_text.pack(anchor="w", pady=(4, 10))
        self.enrollment_progress = ttk.Progressbar(self.onboarding_card, maximum=MIN_ENROLLMENT_SESSIONS, mode="determinate")
        self.enrollment_progress.pack(fill="x")
        self.enrollment_label = ttk.Label(self.onboarding_card, style="CardBody.TLabel")
        self.enrollment_label.pack(anchor="w", pady=(10, 0))

        action_card = ttk.Frame(frame, style="Card.TFrame", padding=20)
        action_card.pack(fill="x", pady=(16, 0))
        tk.Frame(action_card, bg=PRIMARY, height=2).pack(fill="x", pady=(0, 10))
        self.action_title = ttk.Label(action_card, style="Section.TLabel")
        self.action_title.pack(anchor="w")
        self.action_help = ttk.Label(action_card, style="CardMuted.TLabel", wraplength=1000, justify="left")
        self.action_help.pack(anchor="w", pady=(4, 14))
        btns = ttk.Frame(action_card, style="Card.TFrame")
        btns.pack(fill="x")
        self.enroll_btn = ttk.Button(btns, style="Primary.TButton", command=self.start_enrollment_session)
        self.enroll_btn.pack(side="left", padx=(0, 10))
        self.train_btn = ttk.Button(btns, style="Secondary.TButton", command=self.train_profile)
        self.train_btn.pack(side="left", padx=(0, 10))
        self.protect_btn = ttk.Button(btns, style="Secondary.TButton", command=self.start_protected_session)
        self.protect_btn.pack(side="left", padx=(0, 10))
        self.stop_btn = ttk.Button(btns, style="Danger.TButton", command=self.stop_current_session)
        self.stop_btn.pack(side="left")

        session_card = ttk.Frame(frame, style="Card.TFrame", padding=20)
        session_card.pack(fill="both", expand=True, pady=(16, 0))
        tk.Frame(session_card, bg=ACCENT, height=2).pack(fill="x", pady=(0, 10))
        self.sessions_title = ttk.Label(session_card, style="Section.TLabel")
        self.sessions_title.pack(anchor="w")
        self.sessions_help = ttk.Label(session_card, style="CardMuted.TLabel")
        self.sessions_help.pack(anchor="w", pady=(4, 12))
        columns = ("created", "kind", "decision", "keyboard", "mouse")
        self.session_table = ttk.Treeview(session_card, columns=columns, show="headings", height=12)
        self.session_table.pack(fill="both", expand=True)
        self.session_table.bind("<Double-1>", lambda _e: self.show_selected_session_details())
        table_actions = ttk.Frame(session_card, style="Card.TFrame")
        table_actions.pack(fill="x", pady=(10, 0))
        self.view_selected_btn = ttk.Button(table_actions, style="Secondary.TButton", command=self.show_selected_session_details)
        self.view_selected_btn.pack(side="left")

    def _apply_language(self) -> None:
        self.title(self._tr("app_title"))
        self.overline_label.configure(text=self._tr("overline"))
        self.header_label.configure(text=self._tr("header_title"))
        self.header_subtitle_label.configure(text=self._tr("header_subtitle"), justify="right" if self._is_ar() else "left")
        self.hero_chip.configure(text=self._tr("hero_chip"))
        self.lang_caption.configure(text=self._tr("lang_label"))
        self.status_banner.configure(anchor="e" if self._is_ar() else "w", justify="right" if self._is_ar() else "left")

        self.signin_title_label.configure(text=self._tr("signin_title"))
        self.login_username_label.configure(text=self._tr("username"))
        self.login_password_label.configure(text=self._tr("password"))
        self.signin_btn.configure(text=self._tr("signin_btn"))
        self.signin_help_label.configure(text=self._tr("signin_help"), justify="right" if self._is_ar() else "left")
        self.signup_title_label.configure(text=self._tr("signup_title"))
        self.signup_name_label.configure(text=self._tr("display_name"))
        self.signup_username_label.configure(text=self._tr("username"))
        self.signup_password_label.configure(text=self._tr("password"))
        self.signup_btn.configure(text=self._tr("signup_btn"))
        self.signup_help_label.configure(text=self._tr("signup_help"), justify="right" if self._is_ar() else "left")
        self.flow_title_label.configure(text=self._tr("security_flow"))
        for lbl, key in zip(self.flow_labels, ("flow_1", "flow_2", "flow_3", "flow_4")):
            lbl.configure(text=self._tr(key), justify="right" if self._is_ar() else "left")
        self.flow_footer_label.configure(text=self._tr("flow_footer"), justify="right" if self._is_ar() else "left")

        self.history_btn.configure(text=self._tr("history_btn"))
        self.settings_btn.configure(text=self._tr("settings_btn"))
        self.logout_btn.configure(text=self._tr("logout_btn"))
        self.account_card.title_label.configure(text=self._tr("card_account"))
        self.profile_card.title_label.configure(text=self._tr("card_profile"))
        self.protection_card.title_label.configure(text=self._tr("card_protection"))
        self.onboarding_title.configure(text=self._tr("enrollment_console"))
        self.action_title.configure(text=self._tr("control_center"))
        self.action_help.configure(text=self._tr("control_help"), justify="right" if self._is_ar() else "left")
        self.enroll_btn.configure(text=self._tr("start_enroll"))
        self.train_btn.configure(text=self._tr("train_profile"))
        self.protect_btn.configure(text=self._tr("start_protected"))
        self.stop_btn.configure(text=self._tr("stop_session"))
        self.sessions_title.configure(text=self._tr("recent_sessions"))
        self.sessions_help.configure(text=self._tr("recent_help"))
        self.view_selected_btn.configure(text=self._tr("view_selected"))
        self.session_table.heading("created", text=self._tr("col_created"))
        self.session_table.heading("kind", text=self._tr("col_kind"))
        self.session_table.heading("decision", text=self._tr("col_decision"))
        self.session_table.heading("keyboard", text=self._tr("col_keyboard"))
        self.session_table.heading("mouse", text=self._tr("col_mouse"))
        self.session_table.column("created", width=220)
        self.session_table.column("kind", width=150, anchor="center")
        self.session_table.column("decision", width=150, anchor="center")
        self.session_table.column("keyboard", width=90, anchor="center")
        self.session_table.column("mouse", width=90, anchor="center")
        if self.current_user:
            self.refresh_home_view()
        else:
            self._set_status(self._tr("auth_status"), "info")

    def _set_status(self, message: str, tone: str = "info") -> None:
        self.status_message.set(message)
        tones = {
            "info": (INFO_BG, INFO_FG),
            "success": (SUCCESS_BG, SUCCESS_FG),
            "warn": (WARN_BG, WARN_FG),
            "danger": (DANGER_BG, DANGER_FG),
        }
        bg, fg = tones.get(tone, (INFO_BG, INFO_FG))
        self.status_banner.configure(bg=bg, fg=fg, highlightbackground=LINE)

    def show_auth_view(self) -> None:
        self.home_frame.pack_forget()
        self.auth_frame.pack(fill="both", expand=True)
        self._reset_scroll_position()
        self._set_status(self._tr("auth_status"), "info")

    def show_home_view(self) -> None:
        self.auth_frame.pack_forget()
        self.home_frame.pack(fill="both", expand=True)
        self._reset_scroll_position()
        self.refresh_home_view()

    def _auth_enter_pressed(self, _event=None):
        if self.focus_get() in (self.signup_name, self.signup_username, self.signup_password):
            self.create_account()
        else:
            self.sign_in()

    def _start_process(self, key: str, args: List[str]) -> bool:
        proc = self.running_processes.get(key)
        if proc is not None and proc.poll() is None:
            return False
        if args and os.path.basename(args[0]) == "logger.py":
            cmd = _spawn_command("--worker-logger", *args[1:])
        elif args and os.path.basename(args[0]) == "monitor.py":
            cmd = _spawn_command("--worker-monitor", *args[1:])
        else:
            cmd = [sys.executable] + args
        self.running_processes[key] = subprocess.Popen(cmd, cwd=BASE_DIR)
        return True

    def _cleanup_processes(self) -> None:
        dead = [key for key, proc in self.running_processes.items() if proc.poll() is not None]
        for key in dead:
            self.running_processes.pop(key, None)

    def _safe_user(self) -> str:
        return slugify_username((self.current_user or {}).get("user_id", ""))

    def _logger_key(self) -> str:
        return f"logger_user_{self._safe_user()}"

    def _active_state_for_current_user(self) -> Dict[str, Any]:
        state = read_session_state(default={})
        if not self.current_user or not isinstance(state, dict):
            return {}
        current_safe = self._safe_user()
        state_user = slugify_username(state.get("user_id", "") or state.get("expected_user", ""))
        if state_user and state_user != current_safe:
            return {}
        return state

    def _clear_stale_runtime_state(self) -> None:
        state = read_session_state(default={})
        if not state.get("active"):
            clear_session_state()
            self._pending_forced_signout = False
            self._pending_forced_signout_resume = False
        self._clear_pending_monitor_start()
        clear_stop("monitor")
        if self.current_user:
            clear_stop(self._logger_key())

    def _clear_pending_monitor_start(self) -> None:
        self._pending_monitor_start = False
        self._pending_monitor_user_id = None
        self._monitor_start_deadline = 0.0

    def _session_flow(self, state: Dict[str, Any]) -> str:
        state = state if isinstance(state, dict) else {}
        decision = str(state.get("decision") or "").strip().lower()
        session_kind = str(state.get("session_kind") or "").strip().lower()
        forced_stop = bool(state.get("forced_stop") or state.get("app_locked") or decision == "intruder")

        if self._pending_forced_signout:
            return "protected_forced_stop" if forced_stop or state.get("active") else "stopping"
        if self._pending_monitor_start:
            return "protected_starting"
        if not state.get("active"):
            return "idle"
        if session_kind == "enrollment":
            return "enrollment_active"
        if forced_stop:
            return "protected_forced_stop"
        if decision == "suspicious":
            return "protected_warning"
        return "protected_active"

    def _poll_pending_monitor_start(self) -> None:
        if not self._pending_monitor_start:
            return
        if not self.current_user or self._pending_monitor_user_id != self.current_user.get("user_id"):
            self._clear_pending_monitor_start()
            return

        monitor_proc = self.running_processes.get("monitor")
        if monitor_proc is not None and monitor_proc.poll() is None:
            self._clear_pending_monitor_start()
            self.refresh_home_view()
            return

        logger_proc = self.running_processes.get("logger")
        logger_alive = logger_proc is not None and logger_proc.poll() is None
        state = self._active_state_for_current_user()
        ready = bool(state.get("active")) and str(state.get("session_kind") or "").strip().lower() == "protected"
        deadline_hit = time.time() >= self._monitor_start_deadline

        if ready or (logger_alive and deadline_hit):
            self._start_process("monitor", [MONITOR_SCRIPT, self.current_user["user_id"]])
            self._clear_pending_monitor_start()
            self.refresh_home_view()
            return

        if not logger_alive or self._pending_forced_signout:
            self._clear_pending_monitor_start()
            self.refresh_home_view()
            return

        self.after(MONITOR_START_POLL_MS, self._poll_pending_monitor_start)

    def _complete_forced_signout_if_stopped(self) -> None:
        if not self._pending_forced_signout:
            return

        state = self._active_state_for_current_user()
        logger_proc = self.running_processes.get("logger")
        monitor_proc = self.running_processes.get("monitor")
        logger_alive = logger_proc is not None and logger_proc.poll() is None
        monitor_alive = monitor_proc is not None and monitor_proc.poll() is None

        if state.get("active") or logger_alive or monitor_alive:
            self.after(FORCED_SIGNOUT_POLL_MS, self._complete_forced_signout_if_stopped)
            return

        clear_session_state()
        self._pending_forced_signout = False
        self.current_user = None
        self._resume_protection_after_signin = self._pending_forced_signout_resume
        self._pending_forced_signout_resume = False
        self._last_popup_signature = None
        self._set_status(self._tr("forced_signout"), "danger")
        self.show_auth_view()

    def _format_elapsed(self, started_at: Any) -> str:
        try:
            if started_at in (None, ""):
                return self._tr("elapsed_none")
            total = max(0, int(time.time() - float(started_at)))
            hours, rem = divmod(total, 3600)
            minutes, seconds = divmod(rem, 60)
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
        except Exception:
            return self._tr("elapsed_none")

    def create_account(self) -> None:
        result = create_user(self.signup_username.get().strip(), self.signup_password.get(), self.signup_name.get().strip())
        if not result.get("ok"):
            self._set_status(result.get("message", "Could not create account."), "danger")
            return
        self.current_user = result.get("user")
        self.signup_name.delete(0, "end")
        self.signup_username.delete(0, "end")
        self.signup_password.delete(0, "end")
        self._clear_stale_runtime_state()
        self._set_status(self._tr("account_created_msg"), "success")
        self.show_home_view()
        self._show_first_run_wizard(force=True)

    def sign_in(self) -> None:
        result = verify_user(self.login_username.get().strip(), self.login_password.get())
        if not result.get("ok"):
            self._set_status(result.get("message", "Sign in failed."), "danger")
            return
        self.current_user = result.get("user")
        self.login_password.delete(0, "end")
        self._clear_stale_runtime_state()
        self._set_status(self._tr("signin_success"), "success")
        self.show_home_view()
        if self._resume_protection_after_signin:
            self._resume_protection_after_signin = False
            self.after(350, self.start_protected_session)
        profile = user_profile_status(self.current_user["user_id"])
        if not profile.get("ready"):
            self._show_first_run_wizard(force=False)

    def logout(self) -> None:
        if self.current_user:
            self.stop_current_session(silent=True)
        self._clear_pending_monitor_start()
        self._pending_forced_signout = False
        self._pending_forced_signout_resume = False
        self._resume_protection_after_signin = False
        self.current_user = None
        self._last_popup_signature = None
        self.show_auth_view()

    def start_enrollment_session(self) -> None:
        if not self.current_user:
            return
        state = self._active_state_for_current_user()
        if self._session_flow(state) != "idle":
            self._set_status(self._tr("already_running"), "warn")
            return
        self._clear_pending_monitor_start()
        clear_stop(self._logger_key())
        clear_stop("monitor")
        clear_session_state()
        started = self._start_process("logger", [LOGGER_SCRIPT, self.current_user["user_id"], "enrollment"])
        if started:
            self._set_status(self._tr("enrollment_started"), "info")
        else:
            self._set_status(self._tr("enrollment_running"), "warn")
        self.refresh_home_view()

    def start_protected_session(self) -> None:
        if not self.current_user:
            return
        profile = user_profile_status(self.current_user["user_id"])
        if not profile.get("ready"):
            self._set_status(self._tr("profile_not_ready"), "warn")
            return
        state = self._active_state_for_current_user()
        if self._session_flow(state) != "idle":
            self._set_status(self._tr("already_running"), "warn")
            return
        self._clear_pending_monitor_start()
        clear_stop(self._logger_key())
        clear_stop("monitor")
        clear_session_state()
        started = self._start_process("logger", [LOGGER_SCRIPT, self.current_user["user_id"], "protected"])
        if not started:
            self._set_status(self._tr("already_running"), "warn")
            self.refresh_home_view()
            return
        self._pending_monitor_start = True
        self._pending_monitor_user_id = self.current_user["user_id"]
        self._monitor_start_deadline = time.time() + (MONITOR_START_GRACE_MS / 1000.0)
        self.after(MONITOR_START_POLL_MS, self._poll_pending_monitor_start)
        self._set_status(self._tr("protected_started"), "success")
        self.refresh_home_view()

    def stop_current_session(self, silent: bool = False) -> None:
        self._clear_pending_monitor_start()
        if self.current_user:
            request_stop(self._logger_key())
        request_stop("monitor")
        if not silent:
            self._set_status(self._tr("stop_requested"), "info")
        self.refresh_home_view()

    def train_profile(self) -> None:
        if not self.current_user:
            return
        if self.training_in_progress:
            self._set_status(self._tr("training_running"), "warn")
            return
        self.training_in_progress = True
        self.train_btn.state(["disabled"])
        self._set_status(self._tr("training_wait"), "info")
        user_id = self.current_user["user_id"]

        def worker() -> None:
            result = train_user_model(user_id, min_sessions=MIN_ENROLLMENT_SESSIONS)
            self.after(0, lambda: self._finish_training(result))

        threading.Thread(target=worker, daemon=True).start()

    def _finish_training(self, result: Dict[str, Any]) -> None:
        self.training_in_progress = False
        self.train_btn.state(["!disabled"])
        tone = "success" if result.get("ok") else "danger"
        self._set_status(result.get("message", self._tr("training_done")), tone)
        self.refresh_home_view()
        if result.get("ok"):
            messagebox.showinfo(self._tr("profile_ready_title"), self._tr("profile_ready_msg"))

    def _show_first_run_wizard(self, force: bool = False) -> None:
        if not self.current_user:
            return
        safe_user = self._safe_user()
        if not force and safe_user in self._wizard_shown_for:
            return
        self._wizard_shown_for.add(safe_user)
        profile = user_profile_status(self.current_user["user_id"])
        steps_done = min(profile.get("session_count", 0), MIN_ENROLLMENT_SESSIONS)
        win = tk.Toplevel(self)
        win.title(self._tr("wizard_title"))
        win.geometry("540x380")
        win.configure(bg=APP_BG)
        win.transient(self)
        win.grab_set()
        body = ttk.Frame(win, style="App.TFrame", padding=24)
        body.pack(fill="both", expand=True)
        ttk.Label(body, text=self._tr("wizard_header"), style="Header.TLabel").pack(anchor="w")
        ttk.Label(body, text=self._tr("wizard_subtitle"), style="Sub.TLabel").pack(anchor="w", pady=(4, 18))
        for step in ("wizard_step_1", "wizard_step_2", "wizard_step_3", "wizard_step_4"):
            ttk.Label(body, text=f"• {self._tr(step)}", style="Body.TLabel", wraplength=470, justify="right" if self._is_ar() else "left").pack(anchor="w", pady=5)
        ttk.Label(body, text=self._tr("wizard_progress", count=steps_done), style="Body.TLabel").pack(anchor="w", pady=(18, 0))
        ttk.Button(body, text=self._tr("got_it"), style="Primary.TButton", command=win.destroy).pack(anchor="e", pady=(22, 0))

    def open_history_window(self) -> None:
        if not self.current_user:
            return
        if self._history_window and self._history_window.winfo_exists():
            self._history_window.lift()
            self._history_window.focus_force()
            return
        win = tk.Toplevel(self)
        self._history_window = win
        win.title(self._tr("history_title"))
        win.geometry("900x520")
        win.configure(bg=APP_BG)
        win.transient(self)
        outer = ttk.Frame(win, style="App.TFrame", padding=18)
        outer.pack(fill="both", expand=True)
        ttk.Label(outer, text=self._tr("history_title"), style="SectionApp.TLabel").pack(anchor="w")
        ttk.Label(outer, text=self._tr("history_subtitle"), style="Sub.TLabel").pack(anchor="w", pady=(2, 12))
        columns = ("created", "kind", "decision", "keyboard", "mouse")
        table = ttk.Treeview(outer, columns=columns, show="headings", height=14)
        for col, key, width in [
            ("created", "col_created", 220),
            ("kind", "col_kind", 150),
            ("decision", "col_decision", 150),
            ("keyboard", "col_keyboard", 100),
            ("mouse", "col_mouse", 100),
        ]:
            table.heading(col, text=self._tr(key))
            table.column(col, width=width, anchor="center" if col != "created" else "w")
        table.pack(fill="both", expand=True)
        table.tag_configure("row_even", background="#0b1629")
        table.tag_configure("row_odd", background="#0f1b31")
        sessions = summarize_user_sessions(self.current_user["user_id"])
        for idx, session in enumerate(sessions):
            tag = "row_even" if idx % 2 == 0 else "row_odd"
            table.insert("", "end", iid=session["path"], values=(session["created_at"], session["session_kind"], session["decision"], session["keyboard_rows"], session["mouse_rows"]), tags=(tag,))
        if not sessions:
            table.insert("", "end", values=(self._tr("no_sessions"), "—", "—", "—", "—"))

        def _show_details(*_args):
            item = table.selection()
            if not item:
                return
            self._show_session_details_by_path(item[0])

        table.bind("<Double-1>", _show_details)
        ttk.Button(outer, text=self._tr("history_open"), style="Secondary.TButton", command=_show_details).pack(anchor="e", pady=(12, 0))

    def open_settings_window(self) -> None:
        if not self.current_user:
            return
        if self._settings_window and self._settings_window.winfo_exists():
            self._settings_window.lift()
            self._settings_window.focus_force()
            return
        win = tk.Toplevel(self)
        self._settings_window = win
        win.title(self._tr("settings_title"))
        win.geometry("640x680")
        win.minsize(520, 400)
        palette = THEME_PRESETS.get(self.theme_mode, THEME_PRESETS["dark"])
        win_bg = palette["app_bg"]
        win.configure(bg=win_bg)
        win.transient(self)

        def _on_settings_close() -> None:
            self._settings_window = None
            try:
                win.destroy()
            except Exception:
                pass

        win.protocol("WM_DELETE_WINDOW", _on_settings_close)

        shell = ttk.Frame(win, style="App.TFrame")
        shell.pack(fill="both", expand=True)
        canvas = tk.Canvas(shell, bg=win_bg, highlightthickness=0, bd=0)
        canvas.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(shell, orient="vertical", style="Vertical.TScrollbar", command=canvas.yview)
        scroll.pack(side="right", fill="y")
        canvas.configure(yscrollcommand=scroll.set)
        outer = ttk.Frame(canvas, style="App.TFrame", padding=18)
        win_id = canvas.create_window((0, 0), window=outer, anchor="nw")

        def _sync_settings_scroll(_event=None):
            canvas.update_idletasks()
            canvas.configure(scrollregion=canvas.bbox("all") or (0, 0, 0, 0))

        def _settings_canvas_resize(event):
            canvas.itemconfigure(win_id, width=event.width)
            _sync_settings_scroll()

        def _settings_mousewheel(event):
            try:
                d = getattr(event, "delta", 0) or 0
                if d:
                    steps = int(-d / 120)
                    if steps == 0:
                        steps = -1 if d > 0 else 1
                elif getattr(event, "num", None) == 5:
                    steps = 1
                elif getattr(event, "num", None) == 4:
                    steps = -1
                else:
                    steps = 0
                if steps:
                    canvas.yview_scroll(steps, "units")
            except Exception:
                pass

        def _bind_settings_scroll(widget: tk.Misc) -> None:
            widget.bind("<MouseWheel>", _settings_mousewheel, add="+")
            widget.bind("<Button-4>", _settings_mousewheel, add="+")
            widget.bind("<Button-5>", _settings_mousewheel, add="+")
            for child in widget.winfo_children():
                _bind_settings_scroll(child)

        outer.bind("<Configure>", _sync_settings_scroll)
        canvas.bind("<Configure>", _settings_canvas_resize)
        canvas.bind("<MouseWheel>", _settings_mousewheel)
        canvas.bind("<Button-4>", _settings_mousewheel)
        canvas.bind("<Button-5>", _settings_mousewheel)
        win.bind("<MouseWheel>", _settings_mousewheel)
        win.bind("<Button-4>", _settings_mousewheel)
        win.bind("<Button-5>", _settings_mousewheel)
        ttk.Label(outer, text=self._tr("settings_title"), style="SectionApp.TLabel").pack(anchor="w")
        ttk.Label(outer, text=self._tr("settings_subtitle"), style="Sub.TLabel").pack(anchor="w", pady=(2, 16))

        system_card = ttk.Frame(outer, style="Card.TFrame", padding=16)
        system_card.pack(fill="x", pady=(0, 14))
        ttk.Label(system_card, text="Appearance & Monitoring", style="Section.TLabel").pack(anchor="w")
        ttk.Label(system_card, text="Theme", style="CardBody.TLabel").pack(anchor="w", pady=(10, 6))
        theme_row = ttk.Frame(system_card, style="Card.TFrame")
        theme_row.pack(fill="x")
        ttk.Button(theme_row, text="Dark", style="Secondary.TButton", command=lambda: self.set_theme("dark")).pack(side="left", padx=(0, 8))
        ttk.Button(theme_row, text="Light", style="Secondary.TButton", command=lambda: self.set_theme("light")).pack(side="left")

        ttk.Label(system_card, text="Monitoring interval (seconds)", style="CardBody.TLabel").pack(anchor="w", pady=(14, 6))
        interval_var = tk.StringVar(value=str(self.monitor_interval_sec))
        interval_entry = ttk.Entry(system_card, textvariable=interval_var, font=("Segoe UI", 11))
        interval_entry.pack(fill="x", ipady=6)

        startup_var = tk.BooleanVar(value=is_startup_enabled())
        startup_row = ttk.Frame(system_card, style="Card.TFrame")
        startup_row.pack(fill="x", pady=(12, 0))
        startup_cb = ttk.Checkbutton(startup_row, text="Run at Windows startup (background mode)", variable=startup_var)
        startup_cb.pack(anchor="w")

        def _save_system_settings() -> None:
            try:
                sec = int(interval_var.get().strip())
                if sec < 5 or sec > 120:
                    raise ValueError
            except Exception:
                self._set_status("Monitoring interval must be between 5 and 120 seconds.", "warn")
                return
            self.monitor_interval_sec = sec
            save_settings({"theme": self.theme_mode, "monitor_interval_sec": sec, "run_on_startup": bool(startup_var.get())})
            if not set_startup_enabled(bool(startup_var.get())):
                self._set_status("Could not update Windows startup setting.", "warn")
                return
            self._set_status("System settings saved.", "success")

        ttk.Button(system_card, text="Save system settings", style="Primary.TButton", command=_save_system_settings).pack(anchor="e", pady=(12, 0))

        password_card = ttk.Frame(outer, style="Card.TFrame", padding=16)
        password_card.pack(fill="x", pady=(0, 14))
        ttk.Label(password_card, text=self._tr("change_password"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(password_card, text=self._tr("current_password"), style="CardBody.TLabel").pack(anchor="w", pady=(10, 4))
        current_pw = ttk.Entry(password_card, show="*", font=("Segoe UI", 11))
        current_pw.pack(fill="x", ipady=6)
        ttk.Label(password_card, text=self._tr("new_password"), style="CardBody.TLabel").pack(anchor="w", pady=(10, 4))
        new_pw = ttk.Entry(password_card, show="*", font=("Segoe UI", 11))
        new_pw.pack(fill="x", ipady=6)

        def _change_password() -> None:
            result = change_password(self.current_user["user_id"], current_pw.get(), new_pw.get())
            self._set_status(result.get("message", self._tr("change_password")), "success" if result.get("ok") else "danger")
            if result.get("ok"):
                current_pw.delete(0, "end")
                new_pw.delete(0, "end")
                messagebox.showinfo(self._tr("password_updated_title"), self._tr("password_updated_msg"))

        ttk.Button(password_card, text=self._tr("update_password"), style="Secondary.TButton", command=_change_password).pack(anchor="e", pady=(14, 0))

        profile_card = ttk.Frame(outer, style="Card.TFrame", padding=16)
        profile_card.pack(fill="x", pady=(0, 14))
        ttk.Label(profile_card, text=self._tr("profile_section"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(profile_card, text=self._tr("profile_section_help"), style="CardMuted.TLabel", wraplength=560, justify="right" if self._is_ar() else "left").pack(anchor="w", pady=(6, 14))
        row = ttk.Frame(profile_card, style="Card.TFrame")
        row.pack(fill="x")

        def _retrain_from_settings() -> None:
            _on_settings_close()
            self.train_profile()

        def _reset_profile_only() -> None:
            if not messagebox.askyesno(self._tr("reset_profile_title"), self._tr("reset_profile_confirm")):
                return
            result = reset_user_profile(self.current_user["user_id"], delete_sessions=False)
            self._set_status(result.get("message", self._tr("reset_profile")), "success" if result.get("ok") else "danger")
            self.refresh_home_view()

        ttk.Button(row, text=self._tr("retrain_profile"), style="Secondary.TButton", command=_retrain_from_settings).pack(side="left", padx=(0, 8))
        ttk.Button(row, text=self._tr("reset_profile"), style="Secondary.TButton", command=_reset_profile_only).pack(side="left")

        danger_card = ttk.Frame(outer, style="Card.TFrame", padding=16)
        danger_card.pack(fill="x")
        ttk.Label(danger_card, text=self._tr("danger_zone"), style="Section.TLabel").pack(anchor="w")
        ttk.Label(danger_card, text=self._tr("danger_help"), style="CardMuted.TLabel", wraplength=560, justify="right" if self._is_ar() else "left").pack(anchor="w", pady=(6, 10))
        ttk.Label(danger_card, text=self._tr("current_password"), style="CardBody.TLabel").pack(anchor="w", pady=(0, 4))
        delete_pw = ttk.Entry(danger_card, show="*", font=("Segoe UI", 11))
        delete_pw.pack(fill="x", ipady=6)

        def _delete_account() -> None:
            if not messagebox.askyesno(self._tr("delete_account_title"), self._tr("delete_account_confirm")):
                return
            result = delete_user_account(self.current_user["user_id"], delete_pw.get())
            if not result.get("ok"):
                self._set_status(result.get("message", self._tr("delete_account_title")), "danger")
                return
            delete_user_data(self.current_user["user_id"])
            self._set_status(self._tr("deleted_account_msg"), "success")
            _on_settings_close()
            self.logout()

        ttk.Button(danger_card, text=self._tr("delete_account_btn"), style="Danger.TButton", command=_delete_account).pack(anchor="e", pady=(14, 0))

        _bind_settings_scroll(outer)
        win.bind("<Prior>", lambda _e: canvas.yview_scroll(-1, "pages"))
        win.bind("<Next>", lambda _e: canvas.yview_scroll(1, "pages"))
        win.after_idle(_sync_settings_scroll)

    def show_selected_session_details(self) -> None:
        selection = self.session_table.selection()
        if not selection:
            messagebox.showinfo(self._tr("session_details_title"), self._tr("session_select_first"))
            return
        path = selection[0]
        if os.path.isdir(path):
            self._show_session_details_by_path(path)

    def _show_session_details_by_path(self, path: str) -> None:
        meta = read_session_metadata(path)
        if not meta:
            messagebox.showinfo(self._tr("session_details_title"), self._tr("session_read_fail"))
            return
        lines = [
            self._tr("detail_session_id", value=meta.get("session_id", "—")),
            self._tr("detail_created", value=meta.get("created_at", "—")),
            self._tr("detail_type", value=meta.get("session_kind", "—")),
            self._tr("detail_decision", value=meta.get("final_decision", meta.get("archive_label", "—"))),
            self._tr("detail_keyboard", value=meta.get("keyboard_rows", 0)),
            self._tr("detail_mouse", value=meta.get("mouse_rows", 0)),
            self._tr("detail_privacy", value=meta.get("privacy_mode", "standard")),
            self._tr("detail_folder", value=path),
        ]
        messagebox.showinfo(self._tr("session_details_title"), "\n".join(lines))

    def refresh_home_view(self) -> None:
        if not self.current_user:
            return
        user = self.current_user
        profile = user_profile_status(user["user_id"])
        sessions = summarize_user_sessions(user["user_id"])[:12]
        state = self._active_state_for_current_user()
        flow = self._session_flow(state)

        self.welcome_label.configure(text=self._tr("welcome", name=user.get("display_name")))
        self.subtitle_label.configure(text=self._tr("home_subtitle"), justify="right" if self._is_ar() else "left")

        self._set_card_lines(
            self.account_card,
            [
                self._tr("account_username", value=user.get("user_id")),
                self._tr("account_created", value=user.get("created_at", "—")),
                self._tr("account_last_login", value=user.get("last_login_at") or "—"),
            ],
        )

        enrollment_count = min(profile.get("session_count", 0), MIN_ENROLLMENT_SESSIONS)
        self._set_card_lines(
            self.profile_card,
            [
                self._tr("profile_saved", value=profile.get("session_count", 0)),
                self._tr("profile_ready", value=self._tr("ready_yes") if profile.get("ready") else self._tr("ready_no")),
                self._tr("profile_trained", value=profile.get("trained_at") or "—"),
            ],
        )

        decision = str(state.get("decision") or "idle")
        risk_text = str(state.get("risk")) if state.get("risk") not in (None, "") else "—"
        avg_text = str(state.get("avg_risk")) if state.get("avg_risk") not in (None, "") else "—"
        session_active = flow != "idle"
        active_text = self._tr("status_active") if session_active else self._tr("status_idle")
        elapsed_text = self._format_elapsed(state.get("started_at")) if session_active else self._tr("elapsed_none")
        self._set_card_lines(
            self.protection_card,
            [
                self._tr("protection_status", value=active_text),
                self._tr("protection_decision", value=decision),
                self._tr("protection_risk", value=risk_text),
                self._tr("protection_avg", value=avg_text),
                self._tr("protection_elapsed", value=elapsed_text),
            ],
        )

        self.guide_text.configure(text=self._tr("enrollment_guide"), justify="right" if self._is_ar() else "left")
        self.enrollment_progress["value"] = enrollment_count
        self.enrollment_label.configure(text=self._tr("enrollment_progress", count=enrollment_count))
        if profile.get("ready"):
            self.guide_text.configure(text=self._tr("guide_profile_ready"))
        else:
            remaining = max(0, MIN_ENROLLMENT_SESSIONS - enrollment_count)
            self.guide_text.configure(text=self._tr("guide_profile_not_ready", remaining=remaining))

        tone = "info"
        chip_text = self._tr("chip_idle")
        chip_bg, chip_fg = INFO_BG, INFO_FG
        if flow == "protected_starting":
            tone = "success"
            chip_text = self._tr("chip_active")
            chip_bg, chip_fg = SUCCESS_BG, SUCCESS_FG
        elif flow == "protected_warning":
            tone = "warn"
            chip_text = self._tr("chip_warn")
            chip_bg, chip_fg = WARN_BG, WARN_FG
        elif flow in ("protected_forced_stop", "stopping"):
            tone = "danger"
            chip_text = self._tr("chip_danger")
            chip_bg, chip_fg = DANGER_BG, DANGER_FG
        elif state.get("active"):
            lower = decision.lower()
            if lower in ("legit", "legitimate", "accepted"):
                tone = "success"
                chip_text = self._tr("chip_active")
                chip_bg, chip_fg = SUCCESS_BG, SUCCESS_FG
            elif lower == "suspicious":
                tone = "warn"
                chip_text = self._tr("chip_warn")
                chip_bg, chip_fg = WARN_BG, WARN_FG
            elif lower == "intruder":
                tone = "danger"
                chip_text = self._tr("chip_danger")
                chip_bg, chip_fg = DANGER_BG, DANGER_FG
        self.trust_chip.configure(text=chip_text, bg=chip_bg, fg=chip_fg)

        if flow == "protected_starting":
            self._set_status(self._tr("protected_started"), "success")
        elif flow == "stopping":
            self._set_status(self._tr("forced_signout"), "danger")
        elif state.get("active"):
            self._set_status(self._tr("status_active_msg", decision=decision, risk=risk_text, avg=avg_text, elapsed=elapsed_text), tone)
        elif profile.get("ready"):
            self._set_status(self._tr("status_profile_ready"), "success")
        else:
            self._set_status(self._tr("status_profile_not_ready"), "info")

        self.enroll_btn.state(["!disabled"] if not session_active else ["disabled"])
        self.protect_btn.state(["!disabled"] if (not session_active and profile.get("ready")) else ["disabled"])
        stop_enabled = flow in ("enrollment_active", "protected_starting", "protected_active", "protected_warning", "protected_forced_stop")
        self.stop_btn.state(["!disabled"] if stop_enabled else ["disabled"])
        self.train_btn.state(["disabled"] if self.training_in_progress else ["!disabled"])

        self.session_table.delete(*self.session_table.get_children())
        self.session_table.tag_configure("row_even", background="#0b1629")
        self.session_table.tag_configure("row_odd", background="#0f1b31")
        if not sessions:
            self.session_table.insert("", "end", values=(self._tr("no_sessions"), "—", "—", "—", "—"))
        else:
            for idx, item in enumerate(sessions):
                tag = "row_even" if idx % 2 == 0 else "row_odd"
                self.session_table.insert(
                    "",
                    "end",
                    iid=item.get("path", item["session_id"]),
                    values=(item.get("created_at", "—"), item.get("session_kind", "—"), item.get("decision", "—"), item.get("keyboard_rows", 0), item.get("mouse_rows", 0)),
                    tags=(tag,),
                )

    def _handle_state_alerts(self, state: Dict[str, Any]) -> None:
        if not self.current_user or not state:
            return
        flow = self._session_flow(state)
        session_id = state.get("session_id") or ""
        decision = str(state.get("decision") or "").lower()
        token = state.get("alert_token") or state.get("updated_at_text") or ""
        signature = f"{session_id}:{decision}:{token}"
        if signature == self._last_popup_signature:
            return
        if flow == "protected_warning":
            self._last_popup_signature = signature
            messagebox.showwarning(self._tr("alert_warn_title"), self._tr("alert_warn_msg"))
        elif flow == "protected_forced_stop" and (decision == "intruder" or state.get("forced_stop") or state.get("app_locked")):
            self._last_popup_signature = signature
            messagebox.showerror(
                self._tr("alert_lock_title"),
                self._tr("alert_screen_lock_msg") if state.get("screen_locked") else self._tr("alert_lock_msg"),
            )
            self._force_return_to_sign_in()

    def _force_return_to_sign_in(self) -> None:
        if self._pending_forced_signout:
            return
        should_resume = bool(self.current_user)
        self._clear_pending_monitor_start()
        self._pending_forced_signout = True
        self._pending_forced_signout_resume = should_resume
        if self.current_user:
            request_stop(self._logger_key())
        request_stop("monitor")
        self.refresh_home_view()
        self.after(FORCED_SIGNOUT_POLL_MS, self._complete_forced_signout_if_stopped)

    def _periodic_refresh(self) -> None:
        self._cleanup_processes()
        if self.current_user:
            self.refresh_home_view()
            self._handle_state_alerts(self._active_state_for_current_user())
        self.after(REFRESH_MS, self._periodic_refresh)

    def _on_close(self) -> None:
        if self.background_mode or is_startup_enabled():
            self.withdraw()
            return
        try:
            self.stop_current_session(silent=True)
        except Exception:
            pass
        try:
            self.canvas.unbind_all("<MouseWheel>")
            self.canvas.unbind_all("<Button-4>")
            self.canvas.unbind_all("<Button-5>")
        except Exception:
            pass
        for proc in list(self.running_processes.values()):
            try:
                if proc.poll() is None:
                    proc.terminate()
            except Exception:
                pass
        self.destroy()


def main() -> None:
    _run_worker_if_requested()
    background = "--background" in sys.argv
    app = BioAuthDesktopApp(background=background)
    app.mainloop()


if __name__ == "__main__":
    main()
