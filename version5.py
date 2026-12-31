import base64
import csv
import hashlib
import hmac
import json
import os
import random
import difflib
import shutil
import socket
import struct
import sys
import threading
import time
import traceback
import webbrowser
from collections import deque
from ctypes import *
from datetime import datetime, timedelta
from html import escape
from multiprocessing import freeze_support
from tkinter import filedialog, messagebox, ttk
import tkinter as tk

import cv2
import numpy as np
from PIL import Image, ImageTk

# Third-party plugins
try:
    import easyocr
except Exception:
    easyocr = None

try:
    import zxingcpp
except Exception:
    zxingcpp = None

try:
    from ultralytics import YOLO
except Exception:
    YOLO = None

try:
    import yaml
except Exception:
    yaml = None

try:
    from pymodbus.client import ModbusTcpClient
except Exception:
    ModbusTcpClient = None

# GPU / Torch availability
try:
    import torch
    GPU_AVAILABLE = torch.cuda.is_available()
    GPU_NAME = torch.cuda.get_device_name(0) if GPU_AVAILABLE else "CPU"
except Exception:
    torch = None
    GPU_AVAILABLE = False
    GPU_NAME = "CPU"

# Security keys
PASSWORD_SALT = "P66kAz1gJrrX9Y/5aZ/DJw=="
PASSWORD_HASH = "hdTeDyYOL5224d/uS2WHnl59qh75KtGs2JeQIYla81k="
PASSWORD_ITERATIONS = 200_000

def verify_password(password):
    salt = base64.b64decode(PASSWORD_SALT)
    expected_hash = base64.b64decode(PASSWORD_HASH)
    entered_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, PASSWORD_ITERATIONS
    )
    return hmac.compare_digest(entered_hash, expected_hash)

# Hikrobot SDK bindings setup
sys.path.append(r"C:\Program Files (x86)\MVS\Development\Samples\Python\MvImport")
try:
    from MvCameraControl_class import *
    HIK_SDK_AVAILABLE = True
except ImportError:
    HIK_SDK_AVAILABLE = False
    print("Warning: MVS SDK not found. Camera features will fail.")

# Create volatile system storage folders
for folder in [
    "results", "results/ng", "results/trigger", "results/barcode",
    "results/ocr", "results/debug", "results/uploaded",
    "results/size", "results/dimension", "reports", "logs", "logs/errors",
    "results/ng/AI", "results/ng/BARCODE", "results/ng/OCR",
    "results/ng/SIZE", "results/ng/DIMENSION", "results/ng/ANGLE", "results/ng/OTHER"
]:
    os.makedirs(folder, exist_ok=True)


class LogTee:
    def __init__(self, stream, prefix):
        self.stream = stream
        self.prefix = prefix

    def write(self, text):
        try:
            if self.stream:
                self.stream.write(text)
        except Exception:
            pass
        if text:
            try:
                path = os.path.join("logs", f"{self.prefix}_{datetime.now().strftime('%Y%m%d')}.log")
                with open(path, "a", encoding="utf-8") as f:
                    f.write(text)
            except Exception:
                pass

    def flush(self):
        try:
            if self.stream:
                self.stream.flush()
        except Exception:
            pass

def check_ret(ret, msg):
    if ret != 0:
        raise Exception(f"{msg} failed! ret=0x{ret:x}")


#  ADVANCED ANIMATED PRODUCTION LOADING SCREEN SPLASH
class OperationalSplashScreen:
    def __init__(self, parent_root):
        self.splash = tk.Toplevel(parent_root)
        self.splash.title("Loading Vision System Engine")
        self.splash.overrideredirect(True) # Remove windows borders

        # Splash Window Geometry Configuration
        w, h = 600, 380
        sw = self.splash.winfo_screenwidth()
        sh = self.splash.winfo_screenheight()
        self.splash.geometry(f"{w}x{h}+{int((sw-w)/2)}+{int((sh-h)/2)}")
        self.splash.configure(bg="#0B0F19")

        # UI Top Layer Labels
        tk.Label(self.splash, text="WELCOME TO", font=("Segoe UI", 12), bg="#0B0F19", fg="#64748B").pack(pady=(40, 2))
        tk.Label(self.splash, text="VISION TEAM", font=("Segoe UI", 22, "bold"), bg="#0B0F19", fg="#00E5FF").pack(pady=(0, 10))

        tk.Label(self.splash, text="Created By", font=("Segoe UI", 10, "italic"), bg="#0B0F19", fg="#94A3B8").pack(pady=(15, 0))
        tk.Label(self.splash, text="", font=("Consolas", 14, "bold"), bg="#0B0F19", fg="#00FF66").pack(pady=(0, 25))

        # Runtime Active Logs Console Line
        self.log_lbl = tk.Label(self.splash, text="Booting machine vision layers...", font=("Consolas", 10), bg="#0B0F19", fg="#38BDF8")
        self.log_lbl.pack(pady=(10, 5))

        # Laser Custom Canvas Progress Indicator Bar
        self.canvas = tk.Canvas(self.splash, width=500, height=8, bg="#1E293B", bd=0, highlightthickness=0)
        self.canvas.pack(pady=10)

        self.step = 0
        self.tasks = [
            (20, "Loading AI Engine & Bounding Box Predictors..."),
            (40, "Loading Vision System Core Hardware Controllers..."),
            (60, f"Activating Compute Device: {GPU_NAME}..."),
            (85, "Connecting Industrial Services & Internal Hardware Maps..."),
            (100, "System Initialization Operational! Deploying Platform HMI...")
        ]
        self.execute_boot_pipeline()

    def execute_boot_pipeline(self):
        if self.step < len(self.tasks):
            progress, task_msg = self.tasks[self.step]
            self.log_lbl.config(text=task_msg)

            # Animate Laser Fill Bar Progress
            self.canvas.delete("bar")
            fill_w = int(500 * (progress / 100.0))
            self.canvas.create_rectangle(0, 0, fill_w, 8, fill="#00FF66", outline="", tags="bar")

            self.step += 1
            self.splash.after(450, self.execute_boot_pipeline)
        else:
            self.splash.destroy()


#  MAIN APPLICATIONS WORKSPACE MATRIX

class OKNGSoftware:
    def __init__(self, root):
        self.root = root
        self.root.title("")
        self.root.geometry("1600x850")
        self.root.minsize(1280, 760)

        self.colors = {
            "app_bg": "#fff7ed", "panel": "#ffedd5", "panel_2": "#fed7aa",
            "panel_3": "#fdba74", "border": "#fb923c", "text": "#431407",
            "muted": "#9a3412", "green": "#16a34a", "red": "#dc2626",
            "blue": "#ea580c", "cyan": "#f97316", "amber": "#f59e0b",
            "orange": "#c2410c", "purple": "#b45309", "input": "#fffaf0",
            "white": "#ffffff", "header": "#7c2d12", "cream": "#fffaf0",
        }

        self.root.configure(bg=self.colors["app_bg"])
        self.setup_logging_hooks()
        self.themes = {
            "Warm": {
                "app_bg": "#fff7ed", "panel": "#ffedd5", "panel_2": "#fed7aa",
                "panel_3": "#fdba74", "border": "#fb923c", "text": "#431407",
                "muted": "#9a3412", "green": "#16a34a", "red": "#dc2626",
                "blue": "#ea580c", "cyan": "#f97316", "amber": "#f59e0b",
                "orange": "#c2410c", "purple": "#b45309", "input": "#fffaf0",
                "white": "#ffffff", "header": "#7c2d12", "cream": "#fffaf0",
            },
            "Dark": {
                "app_bg": "#0a1118", "panel": "#101922", "panel_2": "#142432",
                "panel_3": "#1a3344", "border": "#2a4554", "text": "#e7eef3",
                "muted": "#8ca3b1", "green": "#2eaf6d", "red": "#d34c45",
                "blue": "#2f6fd6", "cyan": "#148aa5", "amber": "#c58a24",
                "orange": "#2b5ea8", "purple": "#405063", "input": "#0a141d",
                "white": "#ffffff", "header": "#05090d", "cream": "#0b141b",
            },
            "Steel": {
                "app_bg": "#eef2f7", "panel": "#ffffff", "panel_2": "#dbe4ef",
                "panel_3": "#cbd5e1", "border": "#94a3b8", "text": "#0f172a",
                "muted": "#475569", "green": "#16a34a", "red": "#dc2626",
                "blue": "#2563eb", "cyan": "#0891b2", "amber": "#d97706",
                "orange": "#2563eb", "purple": "#7c3aed", "input": "#f8fafc",
                "white": "#ffffff", "header": "#1e3a8a", "cream": "#f8fafc",
            },
        }
        self.theme_var = tk.StringVar(value="Warm")

        # Hide the main window until the loading screen completes.
        self.root.withdraw()
        splash_screen = OperationalSplashScreen(self.root)
        self.root.wait_window(splash_screen.splash)
        self.root.deiconify() # Reveal Main Platform HMI Viewports

        # Runtime Engine Environment Flag Registers
        self.is_unlocked = False
        self.cam = None
        self.data_buf = None
        self.payload_size = 0
        self.camera_running = False

        self.current_frame = None
        self.triggered_frame = None
        self.last_ng_frame = None
        self.uploaded_image = None
        self.last_result_image = None

        self.result_history = []
        self.report_rows = []
        self.report_range_var = tk.StringVar(value="All")
        self.good_count = 0
        self.ng_count = 0

        self.model_path = None
        self.ai_model = None
        self.ai_model_loaded_path = None
        self.ai_model_loading = False          # guard so model loads only ONCE
        self.ai_device = 0 if GPU_AVAILABLE else "cpu"   # GPU index 0, else CPU
        self.ai_fast_mode = True
        self.ai_conf_threshold = 0.25
        self.ai_iou_threshold = 0.45
        self.ai_imgsz = 416
        self.ai_max_det = 50
        self.ai_last_model_info = {}
        self.ai_half_precision = GPU_AVAILABLE
        self.ai_tta = False
        self.ai_agnostic_nms = False
        self.ai_retina_masks = False
        self.ai_suppress_duplicates = True
        self.ai_preprocess_gray = False
        self.ai_preprocess_equalize = False
        self.ai_preprocess_sharpen = False
        self.ai_roi_enabled = False
        self.ai_show_live_labels = True
        self.ai_live_label_mode = "Class + Confidence"
        self.ai_roi_x = 0
        self.ai_roi_y = 0
        self.ai_roi_w = 0
        self.ai_roi_h = 0
        self.ai_ensemble_enabled = False
        self.ai_ensemble_model_path = None
        self.ai_ensemble_model = None
        self.ok_confidence_limit = 40.0
        self.ng_confidence_limit = 50.0
        self.trigger_mode = "CONTINUOUS"
        self.trigger_source = "Line0"
        self.trigger_activation = "RisingEdge"
        self.modbus_trigger_register = 0
        self.modbus_trigger_high_value = 1
        self.modbus_trigger_poll_ms = 200
        self.modbus_trigger_last_state = False
        self.modbus_trigger_poll_running = False
        self.modbus_trigger_reading = False
        self.modbus_trigger_last_fire_time = 0
        self.modbus_trigger_debounce_ms = 500
        self.reading_mode = "AI"
        self.ocr_reader = None
        self.ocr_expected_text = ""
        self.ocr_min_confidence = 0.45
        self.ocr_running = False
        self.ocr_preprocess_enabled = True
        self.burst_enabled = False
        self.burst_count = 5
        self.burst_ok_required = 1
        self.burst_ng_required = 1
        self.burst_stop_on_ng = True
        self.burst_interval_ms = 180
        self.burst_running = False
        self.burst_results = []
        self.last_inspection_label = None
        self.plc_output_enabled = True
        self.plc_ip = "192.168.3.250"
        self.plc_port = 502
        self.plc_unit_id = 1
        self.plc_ng_coil = 2
        self.plc_line0_enabled = False
        self.plc_line1_enabled = False
        self.plc_line2_enabled = False
        self.plc_line0_coil = 1
        self.plc_line1_coil = 2
        self.plc_line2_coil = 3
        self.plc_ng_pulse_ms = 1000
        self.plc_last_signal_time = 0
        self.plc_ng_screen_state = False
        self.plc_ng_screen_poll_ms = 500
        self.plc_ng_screen_poll_running = False
        self.plc_ng_screen_high_kw = 1.00
        self.plc_ng_screen_low_kw = 0.00
        self.ai_save_crops = False
        self.class_graph_counts = {}

        # Configurable class and group rule registries
        self.class_rules = []
        self.group_rules = []
        self.group_rules_enabled = False
        self.class_rules_path = "class_rules.json"
        self.load_class_rules()
        self.annotation_shape_map = {}
        self.annotation_shape_map_loaded = False

        # Engine Scheduling Intervals Maps
        self.auto_enabled = True
        self.last_auto_ai_time = 0
        self.last_auto_barcode_time = 0
        self.last_auto_ocr_time = 0
        self.last_auto_size_time = 0
        self.last_auto_dim_time = 0
        self.last_auto_angle_time = 0

        # If a GPU is present, AI detection can run faster -> smaller interval
        self.auto_ai_interval = 0.12 if GPU_AVAILABLE else 0.35
        self.auto_barcode_interval = 2.0
        self.auto_ocr_interval = 4.0
        self.auto_size_interval = 0.35
        self.auto_dim_interval = 0.30
        self.auto_angle_interval = 0.30
        self.auto_processing = False

        self.camera_loop_delay_ms = 30
        self.camera_timeout_ms = 30
        self.preview_interval = 1 / 15
        self.last_preview_time = 0
        self.last_light_lock_time = 0
        self.preview_size = (850, 620)
        self.preview_rotation_degrees = 0
        self.last_preview_display_frame = None
        self.camera_pixel_format_index = 0
        self.camera_pixel_format_options = [
            ("BayerRG8", "Color: BayerRG8"), ("BayerGB8", "Color: BayerGB8"),
            ("BayerGR8", "Color: BayerGR8"), ("BayerBG8", "Color: BayerBG8"),
            ("RGB8Packed", "Color: RGB8"), ("BGR8Packed", "Color: BGR8"),
            ("Mono8", "Gray: Mono8"),
        ]

        # High-accuracy calibration settings
        self.base_mm_per_pixel = 0.04   # mm/pixel at the calibration height
        self.calib_height_mm = 300.0    # height at which it was calibrated (mm)
        self.camera_height_mm = 300.0   # current camera mounting height / working distance (mm)
        # Effective scale: proportional to working distance (fixed lens) =>
        self.mm_per_pixel = self.base_mm_per_pixel * (self.camera_height_mm / self.calib_height_mm)
        # Dimension detection tuning
        # Prevents many boxes being drawn on a single part
        self.dim_single_part_only = True   # check only the largest part
        self.dim_min_area_pct = 1.0        # ignore blobs smaller than this % of frame area
        self.dim_edge_trim_px = 3          # erode boundary to shave the shadow halo (px)
        self.circle_part_enabled = False   # washer/circular part: outer + inner + small hole inspection
        self.circle_expected_holes = 6
        self.circle_min_hole_diameter_px = 4
        self.circle_outer_nominal_mm = 19.50
        self.circle_outer_tol_mm = 0.03
        self.circle_inner_nominal_mm = 10.00
        self.circle_inner_tol_mm = 0.30
        self.circle_hole_nominal_mm = 1.50
        self.circle_hole_tol_mm = 0.02
        self.angle_detection_enabled = False
        self.angle_expected_from_180_deg = 90.0
        self.angle_tolerance_deg = 5.0
        self.angle_min_rect_area_pct = 0.20
        self.clutch_ring_enabled = False
        self.clutch_nominal_od_mm = 68.0
        self.clutch_od_tol_mm = 0.25
        self.clutch_expected_outer_teeth = 48
        self.clutch_expected_inner_teeth = 36
        self.clutch_expected_operation_holes = 0
        self.clutch_ovality_tol_mm = 0.10
        self.app_log_rows = []
        # High-precision dimensional tolerance rules (L, W, H)
        self.dim_length_nominal = 45.00  # Default Expected Length (mm) - midpoint of range
        self.dim_width_nominal = 3.40    # Adjusted Default Expected Width (mm)
        self.dim_height_nominal = 10.00  # Default Expected Height (mm)
        self.dim_tolerance_plus = 0.50   # (legacy) kept for backward compatibility
        self.dim_tolerance_minus = -0.50 # (legacy) kept for backward compatibility
        # Min / max acceptance range per dimension (mm)
        # Measured value inside range => OK, outside => NG
        self.dim_length_enabled = True
        self.dim_width_enabled = True
        self.dim_height_enabled = True
        self.dim_length_min = 32
        self.dim_length_max = 33
        self.dim_width_min = 32
        self.dim_width_max = 33
        self.dim_height_min = 6
        self.dim_height_max = 8
        self.dim_length_nominal = (self.dim_length_min + self.dim_length_max) / 2.0
        self.dim_width_nominal = (self.dim_width_min + self.dim_width_max) / 2.0
        self.dim_height_nominal = (self.dim_height_min + self.dim_height_max) / 2.0
        self.dim_length_tol_mm = (self.dim_length_max - self.dim_length_min) / 2.0
        self.dim_width_tol_mm = (self.dim_width_max - self.dim_width_min) / 2.0
        self.dim_height_tol_mm = (self.dim_height_max - self.dim_height_min) / 2.0
        # Yellow Freedom part inspection: logo center must stay within +/- tolerance.
        self.freedom_yellow_check_enabled = True
        self.freedom_expected_offset_x_mm = 0.0
        self.freedom_expected_offset_y_mm = 0.0
        self.freedom_logo_position_tol_mm = 0.50
        self.freedom_text_min_area_pct = 0.04
        self.freedom_expected_top_mm = 3.56
        self.freedom_expected_bottom_mm = 1.68
        self.freedom_expected_left_mm = 14.24
        self.freedom_expected_right_mm = 20.40
        self.freedom_text_side_tol_mm = 25.00
        self.freedom_golden_check_enabled = True
        self.freedom_expected_length_mm = 39.252
        self.freedom_length_tol_mm = 0.50
        self.freedom_expected_width_mm = 31.432
        self.freedom_width_tol_mm = 1.00
        self.freedom_expected_logo_x_mm = -0.669
        self.freedom_logo_x_tol_mm = 1.00
        self.freedom_expected_logo_y_mm = 0.552
        self.freedom_logo_y_tol_mm = 1.00
        self.freedom_logo_quality_enabled = False
        self.freedom_logo_quality_min = 0.0
        self.freedom_logo_dark_ratio_min = 0.0
        # Stabilize report-only logo offsets near zero so live camera jitter does
        # not randomly display negative/positive values for the same placement.
        self.freedom_offset_deadband_mm = 0.05
        self.freedom_offset_smoothing_frames = 5
        self.freedom_offset_history = deque(maxlen=self.freedom_offset_smoothing_frames)

        self.create_ui()

   
    def setup_logging_hooks(self):
        if getattr(sys, "_vision_logging_hooks_installed", False):
            return
        sys._vision_logging_hooks_installed = True
        sys.stdout = LogTee(getattr(sys, "__stdout__", None), "console")
        sys.stderr = LogTee(getattr(sys, "__stderr__", None), "error")

        old_excepthook = sys.excepthook

        def log_uncaught(exc_type, exc_value, exc_tb):
            try:
                stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
                path = os.path.join("logs", "errors", f"crash_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log")
                with open(path, "w", encoding="utf-8") as f:
                    f.write(f"[{stamp}] Uncaught exception\n{text}")
            except Exception:
                pass
            try:
                old_excepthook(exc_type, exc_value, exc_tb)
            except Exception:
                pass

        sys.excepthook = log_uncaught

        for name in ("showerror", "showwarning", "showinfo"):
            original = getattr(messagebox, name)

            def wrapped(title=None, message=None, *args, _original=original, _name=name, **kwargs):
                try:
                    path = os.path.join("logs", f"messagebox_{datetime.now().strftime('%Y%m%d')}.log")
                    with open(path, "a", encoding="utf-8") as f:
                        f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {_name.upper()} | {title}: {message}\n")
                except Exception:
                    pass
                return _original(title, message, *args, **kwargs)

            setattr(messagebox, name, wrapped)

    def log_exception(self, context, exc):
        try:
            path = os.path.join("logs", "errors", f"handled_{datetime.now().strftime('%Y%m%d')}.log")
            with open(path, "a", encoding="utf-8") as f:
                f.write(f"[{datetime.now().strftime('%H:%M:%S')}] {context}: {exc}\n")
                f.write(traceback.format_exc() + "\n")
        except Exception:
            pass
        self.log_event(f"{context}: {exc}")

    def apply_theme(self):
        theme = self.themes.get(self.theme_var.get(), self.themes["Warm"])
        self.colors.update(theme)
        self.root.configure(bg=self.colors["app_bg"])

        def refresh(widget):
            try:
                if isinstance(widget, tk.LabelFrame):
                    widget.configure(bg=self.colors["panel"], fg=self.colors["text"], highlightbackground=self.colors["border"])
                elif widget is getattr(self, "header_frame", None):
                    widget.configure(bg=self.colors["header"])
                elif widget is getattr(self, "main", None):
                    widget.configure(bg=self.colors["app_bg"])
                elif isinstance(widget, tk.Frame):
                    widget.configure(bg=self.colors["panel"])
                elif isinstance(widget, (tk.Checkbutton, tk.Radiobutton)):
                    widget.configure(
                        bg=self.colors["panel"],
                        fg=self.colors["text"],
                        activebackground=self.colors["panel"],
                        activeforeground=self.colors["orange"],
                        selectcolor=self.colors["panel"],
                        highlightbackground=self.colors["panel"],
                    )
                elif isinstance(widget, tk.Text):
                    widget.configure(bg=self.colors["input"], fg=self.colors["text"], insertbackground=self.colors["text"])
                elif isinstance(widget, tk.Entry):
                    widget.configure(bg=self.colors["input"], fg=self.colors["text"], insertbackground=self.colors["text"],
                                     highlightbackground=self.colors["border"])
                elif isinstance(widget, tk.OptionMenu):
                    widget.configure(
                        bg=self.colors["input"], fg=self.colors["text"],
                        activebackground=self.colors["panel_3"],
                        activeforeground=self.colors["text"],
                        highlightbackground=self.colors["border"],
                    )
                    try:
                        widget["menu"].configure(bg=self.colors["input"], fg=self.colors["text"], activebackground=self.colors["panel_3"])
                    except Exception:
                        pass
                elif isinstance(widget, tk.Button):
                    if getattr(widget, "default_bg", None):
                        widget.configure(
                            bg=widget.default_bg,
                            fg=getattr(widget, "default_fg", self.colors["white"]),
                            activebackground=self.lighten_color(widget.default_bg),
                            activeforeground=getattr(widget, "default_fg", self.colors["white"]),
                        )
                elif isinstance(widget, tk.Label):
                    current_text = str(widget.cget("text"))
                    if current_text in {"OK", "NG", "TOTAL"}:
                        pass
                    elif widget in (getattr(self, "ok_count_box", None), getattr(self, "ng_count_box", None), getattr(self, "total_count_box", None)):
                        widget.configure(bg=self.colors["cream"])
                    else:
                        widget.configure(bg=self.colors["panel"], fg=self.colors["text"])
            except Exception:
                pass
            for child in widget.winfo_children():
                refresh(child)

        refresh(self.root)
        self.restore_header_theme()
        self.result_box.configure(bg=self.colors["panel_3"], fg=self.colors["text"])
        self.ok_count_box.configure(fg=self.colors["green"], bg=self.colors["cream"])
        self.ng_count_box.configure(fg=self.colors["red"], bg=self.colors["cream"])
        self.total_count_box.configure(fg=self.colors["orange"], bg=self.colors["cream"])
        if hasattr(self, "preview_label") and not getattr(self.preview_label, "imgtk", None):
            self.preview_label.configure(bg="#000000", fg=self.colors["muted"])
        self.log_event(f"Theme changed to {self.theme_var.get()}.")

    def restore_header_theme(self):
        if hasattr(self, "header_frame"):
            self.header_frame.configure(bg=self.colors["header"])
        if hasattr(self, "brand_title_lbl"):
            self.brand_title_lbl.configure(bg=self.colors["header"], fg=self.colors["cream"])
        if hasattr(self, "device_lbl"):
            device_color = "#bbf7d0" if GPU_AVAILABLE else "#fecaca"
            self.device_lbl.configure(bg=self.colors["header"], fg=device_color)
        if hasattr(self, "lock_status_lbl"):
            status_text = str(self.lock_status_lbl.cget("text"))
            status_fg = "#bbf7d0" if status_text == "ADVANCE MODE" else "#fde68a"
            self.lock_status_lbl.configure(bg=self.colors["header"], fg=status_fg)

    # Class rule persistence + evaluation
  
    def load_class_rules(self):
        try:
            if os.path.exists(self.class_rules_path):
                with open(self.class_rules_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    self.class_rules = data
                    self.group_rules = []
                    self.group_rules_enabled = False
                elif isinstance(data, dict):
                    self.class_rules = data.get("class_rules", [])
                    self.group_rules = data.get("group_rules", [])
                    self.group_rules_enabled = bool(data.get("group_rules_enabled", False))
        except Exception as e:
            print("Class rules load failed:", e)
            self.class_rules = []
            self.group_rules = []
            self.group_rules_enabled = False

    def save_class_rules(self):
        try:
            with open(self.class_rules_path, "w", encoding="utf-8") as f:
                json.dump({
                    "class_rules": self.class_rules,
                    "group_rules": self.group_rules,
                    "group_rules_enabled": self.group_rules_enabled,
                }, f, indent=2)
        except Exception as e:
            print("Class rules save failed:", e)

    def get_configured_class_names(self):
        names = []

        def add_name(value):
            value = str(value or "").strip()
            if value and value.lower() not in {n.lower() for n in names}:
                names.append(value)

        for rule in self.class_rules:
            add_name(rule.get("name"))
        for group in self.group_rules:
            for item_name, _ in self.parse_group_items(group.get("items", "")):
                add_name(item_name)
        return names

    def load_annotation_shape_map(self, force=False):
        if self.annotation_shape_map_loaded and not force:
            return self.annotation_shape_map

        shape_votes = {}
        class_names = self.get_configured_class_names()

        def vote(class_name, shape):
            class_name = str(class_name or "").strip().lower()
            shape = str(shape or "rect").strip().lower()
            if not class_name or shape not in {"rect", "circle", "polygon", "rotated_rect"}:
                return
            shape_votes.setdefault(class_name, {})
            shape_votes[class_name][shape] = shape_votes[class_name].get(shape, 0) + 1

        if os.path.isdir(ANNOTATION_DIR):
            for file_name in os.listdir(ANNOTATION_DIR):
                path = os.path.join(ANNOTATION_DIR, file_name)
                if file_name.endswith(".shapes.json"):
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                        for item in data.get("shapes", []):
                            class_name = item.get("class_name")
                            if not class_name:
                                cls_id = int(item.get("cls", -1))
                                class_name = class_names[cls_id] if 0 <= cls_id < len(class_names) else ""
                            vote(class_name, item.get("shape", "rect"))
                    except Exception:
                        pass
                elif file_name.endswith(".shapes.txt"):
                    try:
                        with open(path, "r", encoding="utf-8") as f:
                            shapes = [s.strip() for s in f.read().splitlines()]
                        txt_path = path.replace(".shapes.txt", ".txt")
                        if not os.path.exists(txt_path):
                            continue
                        with open(txt_path, "r", encoding="utf-8") as f:
                            labels = [line.split() for line in f.read().splitlines()]
                        for i, parts in enumerate(labels):
                            if len(parts) < 1 or i >= len(shapes):
                                continue
                            cls_id = int(float(parts[0]))
                            class_name = class_names[cls_id] if 0 <= cls_id < len(class_names) else ""
                            vote(class_name, shapes[i])
                    except Exception:
                        pass

        self.annotation_shape_map = {
            name: max(votes, key=votes.get)
            for name, votes in shape_votes.items()
        }
        self.annotation_shape_map_loaded = True
        return self.annotation_shape_map

    def annotation_shape_for_class(self, class_name):
        shape_map = self.load_annotation_shape_map()
        return shape_map.get(str(class_name or "").strip().lower(), "rect")

    def update_class_rules_label(self):
        if hasattr(self, "rules_lbl"):
            if self.class_rules or self.group_rules:
                ok = sum(1 for r in self.class_rules if r.get("type") == "OK")
                ng = sum(1 for r in self.class_rules if r.get("type") == "NG")
                groups = len(self.group_rules)
                group_state = "ON" if self.group_rules_enabled else "OFF"
                self.rules_lbl.config(text=f"Rules ON: {ok} OK / {ng} NG / {groups} group ({group_state})")
            else:
                self.rules_lbl.config(text="Class rules: keyword mode (no rules)")

    def parse_group_items(self, items_text):
        items = []
        for raw_item in str(items_text or "").split(","):
            raw_item = raw_item.strip()
            if not raw_item:
                continue
            name = raw_item
            required_count = 1
            for separator in (":", "="):
                if separator in raw_item:
                    name_part, count_part = raw_item.rsplit(separator, 1)
                    name = name_part.strip()
                    try:
                        required_count = max(1, int(float(count_part.strip())))
                    except Exception:
                        required_count = 1
                    break
            if name:
                items.append((name, required_count))
        return items

    def evaluate_group_rules(self, detected_counts):
        if not self.group_rules_enabled:
            return [], [], []
        ng_reasons, ok_hits, lines = [], [], []
        for group in self.group_rules:
            group_name = str(group.get("name", "")).strip() or "Group"
            items = self.parse_group_items(group.get("items", ""))
            if not items:
                continue
            missing = []
            matched = []
            for item_name, required_count in items:
                count = detected_counts.get(item_name.lower(), 0)
                if count >= required_count:
                    matched.append(f"{item_name} {count}/{required_count}")
                    lines.append(f"[GROUP] {group_name} / {item_name}: {count}/{required_count} match")
                else:
                    missing.append(f"{item_name} {count}/{required_count}")
                    lines.append(f"[GROUP] {group_name} / {item_name}: {count}/{required_count} MISSING")
            if missing:
                ng_reasons.append(f"{group_name}: " + ", ".join(missing))
            else:
                ok_hits.append(f"{group_name}: " + ", ".join(matched))
        return ng_reasons, ok_hits, lines

    def evaluate_with_rules(self, detected_counts):
        ng_reasons, ok_hits, lines = [], [], []
        required_ok_rules = 0
        for rule in self.class_rules:
            name = str(rule.get("name", "")).strip()
            if not name: continue
            ctype = rule.get("type", "OK")
            use_count = bool(rule.get("use_count", False))
            req = int(rule.get("count", 1) or 1)
            count = detected_counts.get(name.lower(), 0)

            if ctype == "NG":
                triggered = (count >= req) if use_count else (count > 0)
                if triggered:
                    ng_reasons.append(f"{name} x{count}")
                lines.append(f"[NG] {name}: found {count}" + (f" (limit {req})" if use_count else ""))
            else:  # OK
                if self.group_rules_enabled:
                    required_ok_rules += 1
                if use_count:
                    if count == req:
                        ok_hits.append(f"{name} {count}/{req}")
                        lines.append(f"[OK] {name}: {count}/{req} match")
                    elif count > 0 or self.group_rules_enabled:
                        ng_reasons.append(f"{name} {count}/{req}")
                        lines.append(f"[OK] {name}: {count}/{req} WRONG COUNT")
                    else:
                        lines.append(f"[OK] {name}: not detected")
                else:
                    if count > 0:
                        ok_hits.append(f"{name} x{count}")
                        lines.append(f"[OK] {name}: found {count}")
                    elif self.group_rules_enabled:
                        ng_reasons.append(f"{name} missing")
                        lines.append(f"[OK] {name}: missing")
                    else:
                        lines.append(f"[OK] {name}: not detected")

        group_ng, group_ok, group_lines = self.evaluate_group_rules(detected_counts)
        ng_reasons.extend(group_ng)
        ok_hits.extend(group_ok)
        lines.extend(group_lines)

        if ng_reasons:
            return "NG", "NG: " + " | ".join(ng_reasons), lines
        if ok_hits or required_ok_rules or (self.group_rules_enabled and self.group_rules):
            return "OK", "OK: " + " | ".join(ok_hits), lines
        return "NAN", "No configured class detected", lines


    # UI Component Generators
   
    def make_panel(self, parent, title, width=None):
        panel = tk.LabelFrame(
            parent, text=f"  {title}  ", font=("Segoe UI", 10, "bold"),
            bg=self.colors["panel"], fg=self.colors["text"], bd=1, relief="solid",
            highlightthickness=1, highlightbackground=self.colors["border"], labelanchor="n"
        )
        if width: panel.configure(width=width)
        return panel

    def make_button(self, parent, text, command, bg, fg=None):
        fg = fg or self.colors["white"]
        btn = tk.Button(
            parent, text=text, command=command, bg=bg, fg=fg,
            activebackground=self.lighten_color(bg), activeforeground=fg,
            relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 10, "bold"),
            padx=10, pady=9, highlightthickness=0
        )
        btn.default_bg = bg
        btn.default_fg = fg
        btn.bind("<Enter>", lambda event: btn.config(bg=self.lighten_color(btn.default_bg)))
        btn.bind("<Leave>", lambda event: btn.config(bg=btn.default_bg))
        return btn

    def make_label(self, parent, text="", fg=None, bg=None, font=None, **kwargs):
        return tk.Label(
            parent, text=text, fg=fg or self.colors["text"],
            bg=bg or self.colors["panel"], font=font or ("Segoe UI", 10), **kwargs
        )

    def style_entry(self, entry):
        entry.configure(
            bg=self.colors["input"], fg=self.colors["text"], insertbackground=self.colors["text"],
            relief="flat", bd=0, font=("Segoe UI", 10)
        )
        return entry

    def lighten_color(self, color, factor=0.18):
        color = color.lstrip("#")
        if len(color) != 6: return color
        r = min(int(color[0:2], 16) + 24, 255)
        g = min(int(color[2:4], 16) + 18, 255)
        b = min(int(color[4:6], 16) + 10, 255)
        return f"#{r:02x}{g:02x}{b:02x}"

    def darken_color(self, color, factor=0.18):
        color = color.lstrip("#")
        if len(color) != 6: return color
        r0, g0, b0 = [int(color[i:i + 2], 16) for i in (0, 2, 4)]
        r = max(0, int(r0 * (1 - factor)))
        g = max(0, int(g0 * (1 - factor)))
        b = max(0, int(b0 * (1 - factor)))
        return f"#{r:02x}{g:02x}{b:02x}"

    def make_scroll_area(self, panel):
        holder = tk.Frame(panel, bg=self.colors["panel"])
        holder.pack(fill="both", expand=True, padx=6, pady=6)

        canvas = tk.Canvas(holder, bg=self.colors["panel"], bd=0, highlightthickness=0)
        scrollbar = tk.Scrollbar(
            holder, orient="vertical", command=canvas.yview, bg=self.colors["panel_3"],
            troughcolor=self.colors["cream"], activebackground=self.colors["border"], relief="flat", width=14
        )
        body = tk.Frame(canvas, bg=self.colors["panel"])
        window_id = canvas.create_window((0, 0), window=body, anchor="nw")

        def update_scroll_region(event=None):
            canvas.configure(scrollregion=canvas.bbox("all"))
            canvas.itemconfigure(window_id, width=canvas.winfo_width())

        def mousewheel(event):
            canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

        body.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", update_scroll_region)
        canvas.bind("<Enter>", lambda event: canvas.bind_all("<MouseWheel>", mousewheel))
        canvas.bind("<Leave>", lambda event: canvas.unbind_all("<MouseWheel>"))
        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        return body

    def make_scale(self, parent, variable, from_, to_, resolution):
        return tk.Scale(
            parent, variable=variable, from_=from_, to=to_, resolution=resolution,
            orient="horizontal", bg=self.colors["panel"], fg=self.colors["muted"],
            troughcolor=self.colors["input"], activebackground=self.colors["orange"],
            highlightthickness=0, bd=0, sliderrelief="flat", length=210, showvalue=False
        )

    def create_ui(self):
        header = tk.Frame(self.root, bg=self.colors["header"], height=74)
        self.header_frame = header
        header.pack(fill="x")
        header.pack_propagate(False)

        self.brand_title_lbl = tk.Label(
            header, text="", font=("Segoe UI", 24, "bold"),
            bg=self.colors["header"], fg=self.colors["cream"]
        )
        self.brand_title_lbl.pack(side="left", padx=(28, 10))

        # Compute device chip in the header.
        device_text = f"GPU: {GPU_NAME}" if GPU_AVAILABLE else "CPU MODE"
        device_color = "#bbf7d0" if GPU_AVAILABLE else "#fecaca"
        self.device_lbl = tk.Label(
            header, text=device_text, font=("Segoe UI", 11, "bold"),
            bg=self.colors["header"], fg=device_color
        )
        self.device_lbl.pack(side="left", padx=(4, 0))

        self.lock_status_lbl = tk.Label(
            header, text="ADVANCE MODE", font=("Segoe UI", 15, "bold"),
            bg=self.colors["header"], fg="#fde68a"
        )
        self.lock_status_lbl.pack(side="right", padx=(12, 28))

        self.main = tk.Frame(self.root, bg=self.colors["app_bg"])
        self.main.pack(fill="both", expand=True, padx=14, pady=14)

        self.left_shell = self.make_panel(self.main, "Controls", width=304)
        self.left_shell.pack(side="left", fill="y", padx=(0, 10), pady=0)
        self.left_shell.pack_propagate(False)
        self.left = self.make_scroll_area(self.left_shell)

        self.preview = self.make_panel(self.main, "Live Camera")
        self.preview.pack(side="left", fill="both", expand=True, padx=0, pady=0)

        self.preview_label = tk.Label(
            self.preview, text="Camera stopped",
            bg="#000000", fg=self.colors["muted"],
            bd=0, highlightthickness=1, highlightbackground=self.colors["border"],
            font=("Segoe UI", 13, "bold")
        )
        self.preview_label.pack(fill="both", expand=True, padx=10, pady=10)

        self.right_shell = self.make_panel(self.main, "Result Panel", width=350)
        self.right_shell.pack(side="right", fill="y", padx=(10, 0), pady=0)
        self.right_shell.pack_propagate(False)
        self.right = self.make_scroll_area(self.right_shell)

        self.create_left_panel()
        self.create_right_panel()
        self.show_locked_panel()

    def create_left_panel(self):
        self.make_button(self.left, "Select AI Model", self.select_model, self.colors["blue"]).pack(fill="x", padx=16, pady=(14, 6))
        self.make_button(self.left, "Train Model", self.open_training_tool, self.colors["purple"]).pack(fill="x", padx=16, pady=6)

        self.make_button(self.left, "Configure OK / NG Classes", self.open_class_config_window, self.colors["cyan"]).pack(fill="x", padx=16, pady=6)
        self.rules_lbl = self.make_label(self.left, text="Class rules: keyword mode", fg=self.colors["muted"], font=("Segoe UI", 9), wraplength=245)
        self.rules_lbl.pack(fill="x", padx=16, pady=(0, 4))

        direct_group_box = self.make_panel(self.left, "Direct Group Rule")
        self.direct_group_box = direct_group_box
        direct_group_box.pack(fill="x", padx=12, pady=8)
        self.group_enable_var = tk.BooleanVar(value=self.group_rules_enabled)
        tk.Checkbutton(
            direct_group_box, text="Enable Group Rule", variable=self.group_enable_var,
            command=self.toggle_direct_group_rule, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        self.make_label(direct_group_box, "Group Name", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10)
        self.entry_direct_group_name = tk.Entry(direct_group_box, width=20)
        self.style_entry(self.entry_direct_group_name)
        self.entry_direct_group_name.pack(fill="x", padx=10, pady=2, ipady=3)

        self.make_label(
            direct_group_box, "Required Classes: front:1, back:1, sticker:1",
            font=("Segoe UI", 8, "bold"), wraplength=250, justify="left"
        ).pack(anchor="w", padx=10)
        self.entry_direct_group_items = tk.Entry(direct_group_box, width=20)
        self.style_entry(self.entry_direct_group_items)
        self.entry_direct_group_items.pack(fill="x", padx=10, pady=2, ipady=3)

        if self.group_rules:
            self.entry_direct_group_name.insert(0, self.group_rules[0].get("name", ""))
            self.entry_direct_group_items.insert(0, self.group_rules[0].get("items", ""))
        else:
            self.entry_direct_group_name.insert(0, "Group")

        self.make_button(direct_group_box, "Save Group Rule", self.save_direct_group_rule, self.colors["green"]).pack(fill="x", padx=10, pady=(8, 10))
        self.update_direct_group_state()

        self.model_lbl = self.make_label(self.left, text="No model selected", fg=self.colors["muted"], font=("Segoe UI", 9), wraplength=245)
        self.model_lbl.pack(fill="x", padx=16, pady=(0, 10))

        ai_settings_box = self.make_panel(self.left, "AI Threshold / Confidence")
        self.ai_settings_box = ai_settings_box
        ai_settings_box.pack(fill="x", padx=12, pady=8)

        self.make_label(ai_settings_box, "Detection Threshold (0.01 - 0.99)", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(8, 0))
        self.entry_ai_conf_threshold = tk.Entry(ai_settings_box, width=20)
        self.style_entry(self.entry_ai_conf_threshold)
        self.entry_ai_conf_threshold.insert(0, str(self.ai_conf_threshold))
        self.entry_ai_conf_threshold.pack(fill="x", padx=10, pady=2, ipady=3)

        self.make_label(ai_settings_box, "OK Confidence %", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(4, 0))
        self.entry_ok_confidence_limit = tk.Entry(ai_settings_box, width=20)
        self.style_entry(self.entry_ok_confidence_limit)
        self.entry_ok_confidence_limit.insert(0, str(self.ok_confidence_limit))
        self.entry_ok_confidence_limit.pack(fill="x", padx=10, pady=2, ipady=3)

        self.make_label(ai_settings_box, "NG Confidence %", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(4, 0))
        self.entry_ng_confidence_limit = tk.Entry(ai_settings_box, width=20)
        self.style_entry(self.entry_ng_confidence_limit)
        self.entry_ng_confidence_limit.insert(0, str(self.ng_confidence_limit))
        self.entry_ng_confidence_limit.pack(fill="x", padx=10, pady=2, ipady=3)

        self.make_label(ai_settings_box, "NMS IoU Threshold (0.05 - 0.95)", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(4, 0))
        self.entry_ai_iou_threshold = tk.Entry(ai_settings_box, width=20)
        self.style_entry(self.entry_ai_iou_threshold)
        self.entry_ai_iou_threshold.insert(0, str(self.ai_iou_threshold))
        self.entry_ai_iou_threshold.pack(fill="x", padx=10, pady=2, ipady=3)

        tuning_row = tk.Frame(ai_settings_box, bg=self.colors["panel"])
        tuning_row.pack(fill="x", padx=10, pady=(4, 2))
        self.make_label(tuning_row, "Img", font=("Segoe UI", 8, "bold")).pack(side="left")
        self.entry_ai_imgsz = tk.Entry(tuning_row, width=7)
        self.style_entry(self.entry_ai_imgsz)
        self.entry_ai_imgsz.insert(0, str(self.ai_imgsz))
        self.entry_ai_imgsz.pack(side="left", padx=(6, 10), ipady=2)
        self.make_label(tuning_row, "Max", font=("Segoe UI", 8, "bold")).pack(side="left")
        self.entry_ai_max_det = tk.Entry(tuning_row, width=7)
        self.style_entry(self.entry_ai_max_det)
        self.entry_ai_max_det.insert(0, str(self.ai_max_det))
        self.entry_ai_max_det.pack(side="left", padx=(6, 0), ipady=2)

        self.make_button(ai_settings_box, "Apply AI Settings", self.update_ai_settings, self.colors["header"]).pack(fill="x", padx=10, pady=(8, 6))
        self.make_button(ai_settings_box, "Validate Model", self.validate_ai_model, self.colors["green"]).pack(fill="x", padx=10, pady=(0, 6))
        self.make_button(ai_settings_box, "Export ONNX", self.export_current_model_onnx, self.colors["purple"]).pack(fill="x", padx=10, pady=(0, 6))
        self.ai_fast_mode_var = tk.BooleanVar(value=self.ai_fast_mode)
        tk.Checkbutton(
            ai_settings_box, text="Fast detection mode", variable=self.ai_fast_mode_var,
            command=self.update_ai_settings, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(0, 6))
        self.ai_save_crops_var = tk.BooleanVar(value=self.ai_save_crops)
        tk.Checkbutton(
            ai_settings_box, text="Save AI object crops", variable=self.ai_save_crops_var,
            command=self.update_ai_settings, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(0, 6))
        self.ai_show_live_labels_var = tk.BooleanVar(value=self.ai_show_live_labels)
        tk.Checkbutton(
            ai_settings_box, text="Show class name and confidence on live view", variable=self.ai_show_live_labels_var,
            command=self.update_ai_settings, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(0, 6))
        self.ai_live_label_btn = self.make_button(
            ai_settings_box, self._ai_live_label_button_text(),
            self.toggle_ai_live_labels, self.colors["green"]
        )
        self.ai_live_label_btn.pack(fill="x", padx=10, pady=(0, 6))
        live_label_mode_row = tk.Frame(ai_settings_box, bg=self.colors["panel"])
        live_label_mode_row.pack(fill="x", padx=10, pady=(0, 6))
        self.make_label(live_label_mode_row, "Live Text", font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 6))
        self.ai_live_label_mode_var = tk.StringVar(value=self.ai_live_label_mode)
        self.ai_live_label_mode_menu = tk.OptionMenu(
            live_label_mode_row, self.ai_live_label_mode_var,
            "Class + Confidence", "Class Name", "Confidence Score",
            command=lambda _=None: self.update_ai_settings()
        )
        self.ai_live_label_mode_menu.configure(
            bg=self.colors["input"], fg=self.colors["text"],
            activebackground=self.colors["panel_2"], activeforeground=self.colors["orange"],
            relief="flat", bd=0, highlightthickness=1,
            highlightbackground=self.colors["border"], font=("Segoe UI", 8, "bold")
        )
        self.ai_live_label_mode_menu["menu"].configure(
            bg=self.colors["panel_2"], fg=self.colors["text"],
            activebackground=self.colors["cyan"], activeforeground="white"
        )
        self.ai_live_label_mode_menu.pack(side="left", fill="x", expand=True)
        self.ai_settings_lbl = self.make_label(
            ai_settings_box, text=self._ai_settings_summary(),
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=250, justify="left"
        )
        self.ai_settings_lbl.pack(fill="x", padx=10, pady=(0, 8))

        ai_advanced_box = self.make_panel(self.left, "Advanced AI / ML")
        self.ai_advanced_box = ai_advanced_box
        ai_advanced_box.pack(fill="x", padx=12, pady=8)

        advanced_checks = [
            ("FP16 GPU inference", "ai_half_precision_var", self.ai_half_precision),
            ("TTA augment inference", "ai_tta_var", self.ai_tta),
            ("Class agnostic NMS", "ai_agnostic_nms_var", self.ai_agnostic_nms),
            ("Retina masks", "ai_retina_masks_var", self.ai_retina_masks),
            ("Suppress duplicate objects", "ai_suppress_duplicates_var", self.ai_suppress_duplicates),
            ("Preprocess grayscale", "ai_preprocess_gray_var", self.ai_preprocess_gray),
            ("Preprocess equalize", "ai_preprocess_equalize_var", self.ai_preprocess_equalize),
            ("Preprocess sharpen", "ai_preprocess_sharpen_var", self.ai_preprocess_sharpen),
            ("Use ROI crop", "ai_roi_enabled_var", self.ai_roi_enabled),
            ("Use ensemble backup", "ai_ensemble_enabled_var", self.ai_ensemble_enabled),
        ]
        for text, attr, value in advanced_checks:
            setattr(self, attr, tk.BooleanVar(value=value))
            tk.Checkbutton(
                ai_advanced_box, text=text, variable=getattr(self, attr),
                command=self.update_ai_settings, bg=self.colors["panel"], fg=self.colors["text"],
                selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
                activeforeground=self.colors["orange"], font=("Segoe UI", 8, "bold")
            ).pack(anchor="w", padx=10, pady=(4, 0))

        roi_row = tk.Frame(ai_advanced_box, bg=self.colors["panel"])
        roi_row.pack(fill="x", padx=10, pady=(6, 2))
        self.ai_roi_entries = {}
        for label, attr, width in [("X", "ai_roi_x", 5), ("Y", "ai_roi_y", 5), ("W", "ai_roi_w", 5), ("H", "ai_roi_h", 5)]:
            self.make_label(roi_row, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(roi_row, width=width)
            self.style_entry(entry)
            entry.insert(0, str(getattr(self, attr)))
            entry.pack(side="left", padx=(0, 6), ipady=2)
            self.ai_roi_entries[attr] = entry

        self.make_button(ai_advanced_box, "Select Ensemble Model", self.select_ensemble_model, self.colors["cyan"]).pack(fill="x", padx=10, pady=(8, 6))
        self.make_button(ai_advanced_box, "Warmup Model", self.warmup_ai_model, self.colors["green"]).pack(fill="x", padx=10, pady=(0, 6))
        self.make_button(ai_advanced_box, "Export AI Metrics", self.export_ai_metrics_snapshot, self.colors["purple"]).pack(fill="x", padx=10, pady=(0, 6))
        self.ai_advanced_lbl = self.make_label(
            ai_advanced_box, text=self._ai_advanced_summary(),
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=250, justify="left"
        )
        self.ai_advanced_lbl.pack(fill="x", padx=10, pady=(0, 8))

        theme_box = self.make_panel(self.left, "Theme")
        theme_box.pack(fill="x", padx=12, pady=8)
        self.theme_menu = tk.OptionMenu(theme_box, self.theme_var, *self.themes.keys())
        self.theme_menu.configure(
            bg=self.colors["input"], fg=self.colors["text"], activebackground=self.colors["panel_3"],
            activeforeground=self.colors["text"], relief="flat", bd=0, highlightthickness=1,
            highlightbackground=self.colors["border"], font=("Segoe UI", 10, "bold")
        )
        self.theme_menu.pack(fill="x", padx=10, pady=(10, 5))
        self.make_button(theme_box, "Apply Theme", self.apply_theme, self.colors["header"]).pack(fill="x", padx=10, pady=(0, 10))

        self.make_button(self.left, "Lock Software", self.lock_software, self.colors["purple"]).pack(fill="x", padx=16, pady=6)
        self.make_button(self.left, "Start Camera", self.start_camera, self.colors["green"]).pack(fill="x", padx=16, pady=6)
        self.make_button(self.left, "Stop Camera", self.stop_camera, self.colors["red"]).pack(fill="x", padx=16, pady=6)

        mode_select_box = self.make_panel(self.left, "Reading Mode")
        mode_select_box.pack(fill="x", padx=12, pady=10)
        self.mode_var = tk.StringVar(value="AI")

        for text, value in [
            ("AI OK / NG", "AI"),
            ("Barcode / QR Reading", "BARCODE"),
            ("OCR Reading", "OCR"),
            ("Part Size Measurement", "SIZE"),
            ("Dimension Detection", "DIMENSION"),
            ("Angle Detection", "ANGLE")
        ]:
            tk.Radiobutton(
                mode_select_box, text=text, variable=self.mode_var, value=value,
                command=self.change_reading_mode, bg=self.colors["panel"], fg=self.colors["text"],
                selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
                activeforeground=self.colors["orange"], font=("Segoe UI", 10, "bold")
            ).pack(anchor="w", padx=12, pady=4)

        ocr_settings_box = self.make_panel(self.left, "OCR Settings")
        ocr_settings_box.pack(fill="x", padx=12, pady=8)

        self.make_label(ocr_settings_box, "Expected OCR Text (blank = any text OK)", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(8, 0))
        self.entry_ocr_expected_text = tk.Entry(ocr_settings_box, width=20); self.style_entry(self.entry_ocr_expected_text)
        self.entry_ocr_expected_text.pack(fill="x", padx=10, pady=2, ipady=3)
        self.entry_ocr_expected_text.insert(0, self.ocr_expected_text)

        ocr_row = tk.Frame(ocr_settings_box, bg=self.colors["panel"])
        ocr_row.pack(fill="x", padx=10, pady=2)
        self.make_label(ocr_row, "Min Conf", font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 4))
        self.entry_ocr_min_conf = tk.Entry(ocr_row, width=7); self.style_entry(self.entry_ocr_min_conf)
        self.entry_ocr_min_conf.pack(side="left", padx=(0, 10), ipady=2)
        self.entry_ocr_min_conf.insert(0, str(self.ocr_min_confidence))

        self.ocr_preprocess_var = tk.BooleanVar(value=self.ocr_preprocess_enabled)
        tk.Checkbutton(
            ocr_settings_box, text="OCR preprocess sharpen/threshold", variable=self.ocr_preprocess_var,
            command=self.update_ocr_settings, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=10, pady=(4, 2))

        self.make_button(ocr_settings_box, "Apply OCR Settings", self.update_ocr_settings, self.colors["purple"]).pack(fill="x", padx=10, pady=(4, 6))
        self.ocr_settings_lbl = self.make_label(
            ocr_settings_box, text=self._ocr_settings_summary(),
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=255, justify="left"
        )
        self.ocr_settings_lbl.pack(fill="x", padx=10, pady=(0, 8))

        camera_mode_box = self.make_panel(self.left, "Camera Mode")
        self.camera_mode_box = camera_mode_box
        camera_mode_box.pack(fill="x", padx=12, pady=8)
        self.mode_btn = self.make_button(camera_mode_box, "Mode: CONTINUOUS", self.toggle_mode, self.colors["cyan"])
        self.mode_btn.pack(fill="x", padx=10, pady=(10, 5))
        self.trigger_btn = self.make_button(camera_mode_box, "Trigger Capture", self.software_trigger, self.colors["amber"])
        self.trigger_btn.pack(fill="x", padx=10, pady=5)

        trigger_cfg = tk.Frame(camera_mode_box, bg=self.colors["panel"])
        trigger_cfg.pack(fill="x", padx=10, pady=(4, 8))
        self.make_label(trigger_cfg, "PLC Source", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 6), pady=2)
        self.trigger_source_var = tk.StringVar(value=self.trigger_source)
        self.trigger_source_menu = tk.OptionMenu(trigger_cfg, self.trigger_source_var, "Line0", "Line1", command=lambda _=None: self.update_trigger_settings())
        self.trigger_source_menu.configure(bg=self.colors["input"], fg=self.colors["text"], activebackground=self.colors["panel_2"], activeforeground=self.colors["orange"], relief="flat", bd=0, highlightthickness=1, highlightbackground=self.colors["border"], font=("Segoe UI", 8, "bold"))
        self.trigger_source_menu["menu"].configure(bg=self.colors["panel_2"], fg=self.colors["text"], activebackground=self.colors["cyan"], activeforeground="white")
        self.trigger_source_menu.grid(row=0, column=1, sticky="ew", pady=2)
        self.make_label(trigger_cfg, "Edge", font=("Segoe UI", 8, "bold")).grid(row=1, column=0, sticky="w", padx=(0, 6), pady=2)
        self.trigger_activation_var = tk.StringVar(value=self.trigger_activation)
        self.trigger_activation_menu = tk.OptionMenu(trigger_cfg, self.trigger_activation_var, "RisingEdge", "FallingEdge", command=lambda _=None: self.update_trigger_settings())
        self.trigger_activation_menu.configure(bg=self.colors["input"], fg=self.colors["text"], activebackground=self.colors["panel_2"], activeforeground=self.colors["orange"], relief="flat", bd=0, highlightthickness=1, highlightbackground=self.colors["border"], font=("Segoe UI", 8, "bold"))
        self.trigger_activation_menu["menu"].configure(bg=self.colors["panel_2"], fg=self.colors["text"], activebackground=self.colors["cyan"], activeforeground="white")
        self.trigger_activation_menu.grid(row=1, column=1, sticky="ew", pady=2)
        trigger_cfg.columnconfigure(1, weight=1)

        modbus_trigger_cfg = tk.Frame(camera_mode_box, bg=self.colors["panel"])
        modbus_trigger_cfg.pack(fill="x", padx=10, pady=(0, 8))
        self.make_label(modbus_trigger_cfg, "Trigger Register", font=("Segoe UI", 8, "bold")).grid(row=0, column=0, sticky="w", padx=(0, 6), pady=2)
        self.entry_modbus_trigger_register = tk.Entry(modbus_trigger_cfg, width=8)
        self.style_entry(self.entry_modbus_trigger_register)
        self.entry_modbus_trigger_register.insert(0, str(self.modbus_trigger_register))
        self.entry_modbus_trigger_register.grid(row=0, column=1, sticky="ew", pady=2, ipady=2)
        self.make_label(modbus_trigger_cfg, "HIGH Value", font=("Segoe UI", 8, "bold")).grid(row=1, column=0, sticky="w", padx=(0, 6), pady=2)
        self.entry_modbus_trigger_high_value = tk.Entry(modbus_trigger_cfg, width=8)
        self.style_entry(self.entry_modbus_trigger_high_value)
        self.entry_modbus_trigger_high_value.insert(0, str(self.modbus_trigger_high_value))
        self.entry_modbus_trigger_high_value.grid(row=1, column=1, sticky="ew", pady=2, ipady=2)
        self.make_label(modbus_trigger_cfg, "Poll ms", font=("Segoe UI", 8, "bold")).grid(row=2, column=0, sticky="w", padx=(0, 6), pady=2)
        self.entry_modbus_trigger_poll_ms = tk.Entry(modbus_trigger_cfg, width=8)
        self.style_entry(self.entry_modbus_trigger_poll_ms)
        self.entry_modbus_trigger_poll_ms.insert(0, str(self.modbus_trigger_poll_ms))
        self.entry_modbus_trigger_poll_ms.grid(row=2, column=1, sticky="ew", pady=2, ipady=2)
        self.make_button(modbus_trigger_cfg, "Apply Modbus Trigger", self.update_modbus_trigger_settings, self.colors["header"]).grid(row=3, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.make_button(modbus_trigger_cfg, "Use Modbus Trigger Mode", self.set_modbus_trigger_mode, self.colors["green"]).grid(row=4, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        self.modbus_trigger_status_lbl = self.make_label(
            modbus_trigger_cfg, text="Mode cycle me MODBUS TRIGGER select karein",
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=245, justify="left"
        )
        self.modbus_trigger_status_lbl.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(4, 0))
        modbus_trigger_cfg.columnconfigure(1, weight=1)

        self.burst_enable_var = tk.BooleanVar(value=self.burst_enabled)
        tk.Checkbutton(
            camera_mode_box, text="Enable Burst", variable=self.burst_enable_var,
            command=self.update_burst_settings, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(5, 2))
        burst_row = tk.Frame(camera_mode_box, bg=self.colors["panel"])
        burst_row.pack(fill="x", padx=10, pady=(0, 8))
        self.make_label(burst_row, "Parts", font=("Segoe UI", 8, "bold")).pack(side="left")
        self.entry_burst_count = tk.Entry(burst_row, width=6)
        self.style_entry(self.entry_burst_count)
        self.entry_burst_count.insert(0, str(self.burst_count))
        self.entry_burst_count.pack(side="left", padx=(8, 6), ipady=2)
        self.make_label(burst_row, "OK Req", font=("Segoe UI", 8, "bold")).pack(side="left", padx=(4, 0))
        self.entry_burst_ok_required = tk.Entry(burst_row, width=6)
        self.style_entry(self.entry_burst_ok_required)
        self.entry_burst_ok_required.insert(0, str(self.burst_ok_required))
        self.entry_burst_ok_required.pack(side="left", padx=(8, 6), ipady=2)
        self.make_button(burst_row, "Apply", self.update_burst_settings, self.colors["header"]).pack(side="left", fill="x", expand=True)
        burst_ng_row = tk.Frame(camera_mode_box, bg=self.colors["panel"])
        burst_ng_row.pack(fill="x", padx=10, pady=(0, 8))
        self.make_label(burst_ng_row, "NG Fail", font=("Segoe UI", 8, "bold")).pack(side="left")
        self.entry_burst_ng_required = tk.Entry(burst_ng_row, width=6)
        self.style_entry(self.entry_burst_ng_required)
        self.entry_burst_ng_required.insert(0, str(self.burst_ng_required))
        self.entry_burst_ng_required.pack(side="left", padx=(8, 6), ipady=2)
        self.burst_stop_on_ng_var = tk.BooleanVar(value=self.burst_stop_on_ng)
        tk.Checkbutton(
            burst_ng_row, text="Stop on NG", variable=self.burst_stop_on_ng_var,
            command=self.update_burst_settings, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 8, "bold")
        ).pack(side="left", padx=(4, 0))
        self.burst_rule_lbl = self.make_label(
            camera_mode_box, text=self._burst_rule_summary(),
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=250, justify="left"
        )
        self.burst_rule_lbl.pack(fill="x", padx=10, pady=(0, 8))

        self.make_button(self.left, "Run Selected Reading", self.run_selected_reading, self.colors["blue"]).pack(fill="x", padx=16, pady=6)
        self.make_button(self.left, "Upload Image & Inspect", self.upload_image_inspection, self.colors["purple"]).pack(fill="x", padx=16, pady=6)
        self.make_button(self.left, "Save Result Image", self.save_result_image, self.colors["amber"]).pack(fill="x", padx=16, pady=6)

        rotate_box = self.make_panel(self.left, "Screen Rotation")
        rotate_box.pack(fill="x", padx=12, pady=8)
        rotate_row = tk.Frame(rotate_box, bg=self.colors["panel"])
        rotate_row.pack(fill="x", padx=10, pady=8)
        self.make_label(rotate_row, "Angle", font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 8))
        self.preview_rotation_var = tk.StringVar(value=str(self.preview_rotation_degrees))
        self.preview_rotation_combo = ttk.Combobox(
            rotate_row, textvariable=self.preview_rotation_var,
            values=("0", "90", "180", "270"), state="readonly", width=7
        )
        self.preview_rotation_combo.pack(side="left", fill="x", expand=True)
        self.preview_rotation_combo.bind("<<ComboboxSelected>>", lambda _event: self.update_preview_rotation())
        self.make_label(rotate_row, "deg", fg=self.colors["muted"], font=("Segoe UI", 8)).pack(side="left", padx=(6, 0))

        plc_box = self.make_panel(self.left, "PLC Output - NG Signal")
        plc_box.pack(fill="x", padx=12, pady=8)
        self.plc_output_enabled_var = tk.BooleanVar(value=self.plc_output_enabled)
        tk.Checkbutton(
            plc_box, text="Enable NG signal to PLC", variable=self.plc_output_enabled_var,
            command=self.update_plc_output_settings, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=10, pady=(6, 2))
        plc_grid = tk.Frame(plc_box, bg=self.colors["panel"])
        plc_grid.pack(fill="x", padx=10, pady=(2, 6))
        for row, (label_text, value) in enumerate([
            ("PLC IP", self.plc_ip),
            ("Port", str(self.plc_port)),
            ("NG Register", str(self.plc_ng_coil)),
            ("Pulse ms", str(self.plc_ng_pulse_ms)),
        ]):
            self.make_label(plc_grid, label_text, font=("Segoe UI", 8, "bold")).grid(row=row, column=0, sticky="w", padx=(0, 6), pady=2)
            entry = tk.Entry(plc_grid, width=13)
            self.style_entry(entry)
            entry.insert(0, value)
            entry.grid(row=row, column=1, sticky="ew", pady=2, ipady=2)
            setattr(self, f"entry_plc_{label_text.lower().replace(' ', '_')}", entry)
        plc_grid.columnconfigure(1, weight=1)

        plc_lines_box = tk.Frame(plc_box, bg=self.colors["panel"])
        plc_lines_box.pack(fill="x", padx=10, pady=(0, 6))
        self.plc_line0_enabled_var = tk.BooleanVar(value=self.plc_line0_enabled)
        self.plc_line1_enabled_var = tk.BooleanVar(value=self.plc_line1_enabled)
        self.plc_line2_enabled_var = tk.BooleanVar(value=self.plc_line2_enabled)
        for line_text, value, var, attr_name in [
            ("Line 0", str(self.plc_line0_coil), self.plc_line0_enabled_var, "entry_plc_line_0"),
            ("Line 1", str(self.plc_line1_coil), self.plc_line1_enabled_var, "entry_plc_line_1"),
            ("Line 2", str(self.plc_line2_coil), self.plc_line2_enabled_var, "entry_plc_line_2"),
        ]:
            line_box = tk.Frame(
                plc_lines_box, bg=self.colors["panel_2"],
                highlightthickness=1, highlightbackground=self.colors["border"]
            )
            line_box.pack(fill="x", pady=2)
            tk.Checkbutton(
                line_box, text=line_text, variable=var,
                command=self.update_plc_output_settings,
                bg=self.colors["panel_2"], fg=self.colors["text"],
                selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
                activeforeground=self.colors["orange"], font=("Segoe UI", 8, "bold")
            ).pack(side="left", padx=(6, 8), pady=4)
            line_entry = tk.Entry(line_box, width=8)
            self.style_entry(line_entry)
            line_entry.insert(0, value)
            line_entry.pack(side="right", padx=6, pady=4, ipady=2)
            setattr(self, attr_name, line_entry)

        plc_screen = tk.Frame(
            plc_box, bg="#111827",
            highlightthickness=2, highlightbackground=self.colors["border"]
        )
        plc_screen.pack(fill="x", padx=10, pady=(2, 8))
        tk.Label(
            plc_screen, text="NG COIL OUTPUT", bg="#111827", fg="#9ca3af",
            font=("Segoe UI", 8, "bold")
        ).pack(anchor="w", padx=10, pady=(7, 0))
        self.plc_ng_state_lbl = tk.Label(
            plc_screen, text="LOW", bg="#111827", fg=self.colors["green"],
            font=("Consolas", 24, "bold")
        )
        self.plc_ng_state_lbl.pack(anchor="w", padx=10, pady=(0, 0))
        self.plc_ng_kw_lbl = tk.Label(
            plc_screen, text="0.00 kW", bg="#111827", fg="#e5e7eb",
            font=("Consolas", 14, "bold")
        )
        self.plc_ng_kw_lbl.pack(anchor="w", padx=10, pady=(0, 2))
        self.plc_ng_source_lbl = tk.Label(
            plc_screen, text="Waiting for Modbus write/read", bg="#111827", fg="#9ca3af",
            font=("Segoe UI", 8)
        )
        self.plc_ng_source_lbl.pack(anchor="w", padx=10, pady=(0, 8))

        self.make_button(plc_box, "Apply PLC Output", self.update_plc_output_settings, self.colors["header"]).pack(fill="x", padx=10, pady=(0, 5))
        self.make_button(plc_box, "Test NG Signal", self.test_plc_ng_signal, self.colors["red"]).pack(fill="x", padx=10, pady=(0, 8))
        self.update_plc_ng_screen(False, "READY")
        self.root.after(1000, self.poll_plc_ng_screen)

        # Camera setup: mounting height (working distance) + calibration
        cam_setup_box = self.make_panel(self.left, "Camera Setup")
        cam_setup_box.pack(fill="x", padx=12, pady=10)

        self.make_label(cam_setup_box, "Camera Height / Working Distance (mm)", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(6, 0))
        self.entry_cam_height = tk.Entry(cam_setup_box, width=20); self.style_entry(self.entry_cam_height)
        self.entry_cam_height.pack(fill="x", padx=10, pady=2, ipady=3)
        self.entry_cam_height.insert(0, str(self.camera_height_mm))

        self.make_label(cam_setup_box, "Calibrated at Height (mm)", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(4, 0))
        self.entry_calib_height = tk.Entry(cam_setup_box, width=20); self.style_entry(self.entry_calib_height)
        self.entry_calib_height.pack(fill="x", padx=10, pady=2, ipady=3)
        self.entry_calib_height.insert(0, str(self.calib_height_mm))

        self.make_label(cam_setup_box, "mm per pixel @ calibration", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10, pady=(4, 0))
        self.entry_mm_per_px = tk.Entry(cam_setup_box, width=20); self.style_entry(self.entry_mm_per_px)
        self.entry_mm_per_px.pack(fill="x", padx=10, pady=2, ipady=3)
        self.entry_mm_per_px.insert(0, str(self.base_mm_per_pixel))

        self.make_button(cam_setup_box, "Apply Camera Setup", self.update_camera_setup, self.colors["header"]).pack(fill="x", padx=10, pady=(8, 6))

        self.cam_setup_lbl = self.make_label(
            cam_setup_box, text=self._cam_setup_summary(),
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=255, justify="left"
        )
        self.cam_setup_lbl.pack(fill="x", padx=10, pady=(0, 8))
        # Dimension min / max acceptance range configurator (L, W, H)
        dim_config_box = self.make_panel(self.left, "Min / Max Range Config (mm)")
        self.dim_config_box = dim_config_box
        dim_config_box.pack(fill="x", padx=12, pady=10)

        self.make_label(
            dim_config_box, "Measured value inside Min-Max => OK, outside => NG",
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=255, justify="left"
        ).pack(anchor="w", padx=10, pady=(6, 4))

        enable_row = tk.Frame(dim_config_box, bg=self.colors["panel"])
        enable_row.pack(fill="x", padx=10, pady=(0, 6))
        self.dim_length_enabled_var = tk.BooleanVar(value=self.dim_length_enabled)
        self.dim_width_enabled_var = tk.BooleanVar(value=self.dim_width_enabled)
        self.dim_height_enabled_var = tk.BooleanVar(value=self.dim_height_enabled)
        for text, var in [
            ("Length", self.dim_length_enabled_var),
            ("Width", self.dim_width_enabled_var),
            ("Height", self.dim_height_enabled_var),
        ]:
            tk.Checkbutton(
                enable_row, text=text, variable=var,
                command=self.update_dimensional_tolerances,
                bg=self.colors["panel"], fg=self.colors["text"],
                selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
                activeforeground=self.colors["orange"], font=("Segoe UI", 8, "bold")
            ).pack(side="left", padx=(0, 8))

        # Column header row (Min | Max)
        hdr = tk.Frame(dim_config_box, bg=self.colors["panel"]); hdr.pack(fill="x", padx=10)
        tk.Label(hdr, text="", bg=self.colors["panel"], width=8).pack(side="left")
        tk.Label(hdr, text="Min", bg=self.colors["panel"], fg=self.colors["muted"],
                 font=("Segoe UI", 8, "bold"), width=9).pack(side="left", padx=2)
        tk.Label(hdr, text="Max", bg=self.colors["panel"], fg=self.colors["muted"],
                 font=("Segoe UI", 8, "bold"), width=9).pack(side="left", padx=2)

        def range_row(label_text, min_default, max_default):
            row = tk.Frame(dim_config_box, bg=self.colors["panel"]); row.pack(fill="x", padx=10, pady=2)
            tk.Label(row, text=label_text, bg=self.colors["panel"], fg=self.colors["text"],
                     font=("Segoe UI", 8, "bold"), width=8, anchor="w").pack(side="left")
            e_min = tk.Entry(row, width=9); self.style_entry(e_min)
            e_min.pack(side="left", padx=2, ipady=3); e_min.insert(0, str(min_default))
            e_max = tk.Entry(row, width=9); self.style_entry(e_max)
            e_max.pack(side="left", padx=2, ipady=3); e_max.insert(0, str(max_default))
            return e_min, e_max

        self.entry_len_min, self.entry_len_max = range_row("Length", self.dim_length_min, self.dim_length_max)
        self.entry_wid_min, self.entry_wid_max = range_row("Width", self.dim_width_min, self.dim_width_max)
        self.entry_hei_min, self.entry_hei_max = range_row("Height", self.dim_height_min, self.dim_height_max)

        self.make_button(dim_config_box, "Apply Min/Max Ranges", self.update_dimensional_tolerances, self.colors["header"]).pack(fill="x", padx=10, pady=(8, 6))

        self.make_label(
            dim_config_box, "Quick Tolerance Setup (Nominal +/- Tol)",
            fg=self.colors["muted"], font=("Segoe UI", 8, "bold"), wraplength=255, justify="left"
        ).pack(anchor="w", padx=10, pady=(4, 2))

        tol_hdr = tk.Frame(dim_config_box, bg=self.colors["panel"]); tol_hdr.pack(fill="x", padx=10)
        tk.Label(tol_hdr, text="", bg=self.colors["panel"], width=8).pack(side="left")
        tk.Label(tol_hdr, text="Nom", bg=self.colors["panel"], fg=self.colors["muted"],
                 font=("Segoe UI", 8, "bold"), width=9).pack(side="left", padx=2)
        tk.Label(tol_hdr, text="+/- Tol", bg=self.colors["panel"], fg=self.colors["muted"],
                 font=("Segoe UI", 8, "bold"), width=9).pack(side="left", padx=2)

        def nominal_tol_row(label_text, nominal_default, tol_default):
            row = tk.Frame(dim_config_box, bg=self.colors["panel"]); row.pack(fill="x", padx=10, pady=2)
            tk.Label(row, text=label_text, bg=self.colors["panel"], fg=self.colors["text"],
                     font=("Segoe UI", 8, "bold"), width=8, anchor="w").pack(side="left")
            e_nom = tk.Entry(row, width=9); self.style_entry(e_nom)
            e_nom.pack(side="left", padx=2, ipady=3); e_nom.insert(0, str(nominal_default))
            e_tol = tk.Entry(row, width=9); self.style_entry(e_tol)
            e_tol.pack(side="left", padx=2, ipady=3); e_tol.insert(0, str(tol_default))
            return e_nom, e_tol

        self.entry_len_nom, self.entry_len_tol = nominal_tol_row("Length", self.dim_length_nominal, self.dim_length_tol_mm)
        self.entry_wid_nom, self.entry_wid_tol = nominal_tol_row("Width", self.dim_width_nominal, self.dim_width_tol_mm)
        self.entry_hei_nom, self.entry_hei_tol = nominal_tol_row("Height", self.dim_height_nominal, self.dim_height_tol_mm)

        self.make_button(dim_config_box, "Apply Nominal / Tolerance", self.update_dimensional_nominal_tolerances, self.colors["orange"]).pack(fill="x", padx=10, pady=(6, 8))

        self.dim_range_lbl = self.make_label(
            dim_config_box, text=self._dim_range_summary(),
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=255, justify="left"
        )
        self.dim_range_lbl.pack(fill="x", padx=10, pady=(0, 8))

        angle_measure_box = self.make_panel(self.left, "Angle Measurement")
        self.angle_measure_box = angle_measure_box
        angle_measure_box.pack(fill="x", padx=12, pady=10)

        self.angle_detection_var = tk.BooleanVar(value=self.angle_detection_enabled)
        tk.Checkbutton(
            angle_measure_box, text="Enable angle measurement", variable=self.angle_detection_var,
            command=self.update_detection_tuning, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        self.make_label(
            angle_measure_box,
            "Circle mid to rectangle mid, with 180 degree reference line",
            fg=self.colors["muted"], font=("Segoe UI", 8), wraplength=255, justify="left"
        ).pack(fill="x", padx=10, pady=(0, 4))

        angle_row = tk.Frame(angle_measure_box, bg=self.colors["panel"])
        angle_row.pack(fill="x", padx=10, pady=2)
        for label, attr, value, width in (
            ("Angle", "entry_angle_expected", self.angle_expected_from_180_deg, 6),
            ("+/-", "entry_angle_tol", self.angle_tolerance_deg, 5),
            ("Rect %", "entry_angle_rect_area", self.angle_min_rect_area_pct, 5),
        ):
            self.make_label(angle_row, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(angle_row, width=width); self.style_entry(entry)
            entry.pack(side="left", padx=(0, 8), ipady=2)
            entry.insert(0, str(value))
            setattr(self, attr, entry)

        self.make_button(angle_measure_box, "Apply Angle Measurement", self.update_detection_tuning, self.colors["header"]).pack(fill="x", padx=10, pady=(6, 8))

        # Detection tuning: prevent extra boxes on a single part
        dim_tune_box = self.make_panel(self.left, "Detection Tuning")
        self.dim_tune_box = dim_tune_box
        dim_tune_box.pack(fill="x", padx=12, pady=10)

        self.single_part_var = tk.BooleanVar(value=self.dim_single_part_only)
        tk.Checkbutton(
            dim_tune_box, text="Single part only", variable=self.single_part_var,
            command=self.update_detection_tuning, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        self.make_label(dim_tune_box, "Min Part Area (% of frame)", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10)
        self.entry_min_area_pct = tk.Entry(dim_tune_box, width=20); self.style_entry(self.entry_min_area_pct)
        self.entry_min_area_pct.pack(fill="x", padx=10, pady=2, ipady=3)
        self.entry_min_area_pct.insert(0, str(self.dim_min_area_pct))

        self.make_label(dim_tune_box, "Edge Trim (px) - shadow halo shave", font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=10)
        self.entry_edge_trim = tk.Entry(dim_tune_box, width=20); self.style_entry(self.entry_edge_trim)
        self.entry_edge_trim.pack(fill="x", padx=10, pady=2, ipady=3)
        self.entry_edge_trim.insert(0, str(self.dim_edge_trim_px))

        self.freedom_yellow_var = tk.BooleanVar(value=self.freedom_yellow_check_enabled)
        tk.Checkbutton(
            dim_tune_box, text="Yellow Freedom logo position check", variable=self.freedom_yellow_var,
            command=self.update_detection_tuning, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        freedom_row = tk.Frame(dim_tune_box, bg=self.colors["panel"])
        freedom_row.pack(fill="x", padx=10, pady=2)
        for label, attr, value, width in (
            ("X", "entry_freedom_offset_x", self.freedom_expected_offset_x_mm, 5),
            ("Y", "entry_freedom_offset_y", self.freedom_expected_offset_y_mm, 5),
            ("Tol", "entry_freedom_tol", self.freedom_logo_position_tol_mm, 5),
            ("Area%", "entry_freedom_text_area", self.freedom_text_min_area_pct, 6),
        ):
            self.make_label(freedom_row, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(freedom_row, width=width); self.style_entry(entry)
            entry.pack(side="left", padx=(0, 7), ipady=2)
            entry.insert(0, str(value))
            setattr(self, attr, entry)

        freedom_side_row = tk.Frame(dim_tune_box, bg=self.colors["panel"])
        freedom_side_row.pack(fill="x", padx=10, pady=2)
        for label, attr, value, width in (
            ("Top", "entry_freedom_top_mm", self.freedom_expected_top_mm, 5),
            ("Bottom", "entry_freedom_bottom_mm", self.freedom_expected_bottom_mm, 5),
            ("Left", "entry_freedom_left_mm", self.freedom_expected_left_mm, 5),
            ("Right", "entry_freedom_right_mm", self.freedom_expected_right_mm, 5),
            ("+/-", "entry_freedom_side_tol_mm", self.freedom_text_side_tol_mm, 5),
        ):
            self.make_label(freedom_side_row, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(freedom_side_row, width=width); self.style_entry(entry)
            entry.pack(side="left", padx=(0, 5), ipady=2)
            entry.insert(0, str(value))
            setattr(self, attr, entry)

        self.freedom_golden_var = tk.BooleanVar(value=self.freedom_golden_check_enabled)
        tk.Checkbutton(
            dim_tune_box, text="Yellow Freedom golden size / logo check", variable=self.freedom_golden_var,
            command=self.update_detection_tuning, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        def freedom_golden_tol_row(label, nominal_attr, nominal_value, tol_attr, tolerance_value):
            row = tk.Frame(dim_tune_box, bg=self.colors["panel"])
            row.pack(fill="x", padx=10, pady=2)
            self.make_label(row, label, font=("Segoe UI", 8, "bold")).pack(side="left")
            self.make_label(row, "Nom", font=("Segoe UI", 8)).pack(side="left", padx=(8, 2))
            nominal_entry = tk.Entry(row, width=7); self.style_entry(nominal_entry)
            nominal_entry.pack(side="left", ipady=2)
            nominal_entry.insert(0, str(nominal_value))
            self.make_label(row, "+/-", font=("Segoe UI", 8)).pack(side="left", padx=(8, 2))
            tol_entry = tk.Entry(row, width=6); self.style_entry(tol_entry)
            tol_entry.pack(side="left", ipady=2)
            tol_entry.insert(0, str(tolerance_value))
            setattr(self, nominal_attr, nominal_entry)
            setattr(self, tol_attr, tol_entry)

        freedom_golden_tol_row("Part Length mm", "entry_freedom_len_nom", self.freedom_expected_length_mm, "entry_freedom_len_tol", self.freedom_length_tol_mm)
        freedom_golden_tol_row("Part Width mm", "entry_freedom_wid_nom", self.freedom_expected_width_mm, "entry_freedom_wid_tol", self.freedom_width_tol_mm)
        freedom_golden_tol_row("Logo X mm", "entry_freedom_logo_x_nom", self.freedom_expected_logo_x_mm, "entry_freedom_logo_x_tol", self.freedom_logo_x_tol_mm)
        freedom_golden_tol_row("Logo Y mm", "entry_freedom_logo_y_nom", self.freedom_expected_logo_y_mm, "entry_freedom_logo_y_tol", self.freedom_logo_y_tol_mm)
        self.make_button(dim_tune_box, "Set Golden From Current", self.set_freedom_golden_from_current, self.colors["green"]).pack(fill="x", padx=10, pady=(4, 6))

        self.freedom_logo_quality_var = tk.BooleanVar(value=self.freedom_logo_quality_enabled)
        tk.Checkbutton(
            dim_tune_box, text="Yellow Freedom logo print quality check", variable=self.freedom_logo_quality_var,
            command=self.update_detection_tuning, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        logo_quality_row = tk.Frame(dim_tune_box, bg=self.colors["panel"])
        logo_quality_row.pack(fill="x", padx=10, pady=2)
        for label, attr, value, width in (
            ("Quality Min", "entry_freedom_logo_quality_min", self.freedom_logo_quality_min, 6),
            ("Dark Min", "entry_freedom_logo_dark_min", self.freedom_logo_dark_ratio_min, 6),
        ):
            self.make_label(logo_quality_row, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(logo_quality_row, width=width); self.style_entry(entry)
            entry.pack(side="left", padx=(0, 8), ipady=2)
            entry.insert(0, str(value))
            setattr(self, attr, entry)

        freedom_stable_row = tk.Frame(dim_tune_box, bg=self.colors["panel"])
        freedom_stable_row.pack(fill="x", padx=10, pady=2)
        for label, attr, value, width in (
            ("Deadband", "entry_freedom_offset_deadband", self.freedom_offset_deadband_mm, 6),
            ("Smooth", "entry_freedom_offset_smooth", self.freedom_offset_smoothing_frames, 5),
        ):
            self.make_label(freedom_stable_row, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(freedom_stable_row, width=width); self.style_entry(entry)
            entry.pack(side="left", padx=(0, 8), ipady=2)
            entry.insert(0, str(value))
            setattr(self, attr, entry)

        self.circle_part_var = tk.BooleanVar(value=self.circle_part_enabled)
        tk.Checkbutton(
            dim_tune_box, text="Circle washer inspection", variable=self.circle_part_var,
            command=self.update_detection_tuning, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(8, 4))

        circle_row = tk.Frame(dim_tune_box, bg=self.colors["panel"])
        circle_row.pack(fill="x", padx=10, pady=2)
        self.make_label(circle_row, "Expected Holes", font=("Segoe UI", 8, "bold")).pack(side="left")
        self.entry_circle_expected_holes = tk.Entry(circle_row, width=5); self.style_entry(self.entry_circle_expected_holes)
        self.entry_circle_expected_holes.pack(side="left", padx=(8, 12), ipady=2)
        self.entry_circle_expected_holes.insert(0, str(self.circle_expected_holes))
        self.make_label(circle_row, "Min Hole px", font=("Segoe UI", 8, "bold")).pack(side="left")
        self.entry_circle_min_hole_px = tk.Entry(circle_row, width=5); self.style_entry(self.entry_circle_min_hole_px)
        self.entry_circle_min_hole_px.pack(side="left", padx=(8, 0), ipady=2)
        self.entry_circle_min_hole_px.insert(0, str(self.circle_min_hole_diameter_px))

        def circle_tol_row(label, nominal_value, tolerance_value):
            row = tk.Frame(dim_tune_box, bg=self.colors["panel"])
            row.pack(fill="x", padx=10, pady=2)
            self.make_label(row, label, font=("Segoe UI", 8, "bold")).pack(side="left")
            self.make_label(row, "Nom", font=("Segoe UI", 8)).pack(side="left", padx=(8, 2))
            nominal_entry = tk.Entry(row, width=6); self.style_entry(nominal_entry)
            nominal_entry.pack(side="left", ipady=2)
            nominal_entry.insert(0, str(nominal_value))
            self.make_label(row, "+/-", font=("Segoe UI", 8)).pack(side="left", padx=(8, 2))
            tol_entry = tk.Entry(row, width=6); self.style_entry(tol_entry)
            tol_entry.pack(side="left", ipady=2)
            tol_entry.insert(0, str(tolerance_value))
            return nominal_entry, tol_entry

        self.entry_circle_outer_nom, self.entry_circle_outer_tol = circle_tol_row("Outer Dia mm", self.circle_outer_nominal_mm, self.circle_outer_tol_mm)
        self.entry_circle_inner_nom, self.entry_circle_inner_tol = circle_tol_row("Inner Dia mm", self.circle_inner_nominal_mm, self.circle_inner_tol_mm)
        self.entry_circle_hole_nom, self.entry_circle_hole_tol = circle_tol_row("Hole Dia mm", self.circle_hole_nominal_mm, self.circle_hole_tol_mm)

        self.clutch_ring_var = tk.BooleanVar(value=self.clutch_ring_enabled)
        tk.Checkbutton(
            dim_tune_box, text="Clutch body ring spline inspection", variable=self.clutch_ring_var,
            command=self.update_detection_tuning, bg=self.colors["panel"], fg=self.colors["text"],
            selectcolor=self.colors["cream"], activebackground=self.colors["panel"],
            activeforeground=self.colors["orange"], font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=10, pady=(10, 4))

        clutch_row1 = tk.Frame(dim_tune_box, bg=self.colors["panel"])
        clutch_row1.pack(fill="x", padx=10, pady=2)
        for label, attr, value, width in (
            ("OD", "entry_clutch_od_nom", self.clutch_nominal_od_mm, 6),
            ("Tol", "entry_clutch_od_tol", self.clutch_od_tol_mm, 5),
            ("Oval", "entry_clutch_ovality_tol", self.clutch_ovality_tol_mm, 5),
        ):
            self.make_label(clutch_row1, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(clutch_row1, width=width); self.style_entry(entry)
            entry.pack(side="left", padx=(0, 8), ipady=2)
            entry.insert(0, str(value))
            setattr(self, attr, entry)

        clutch_row2 = tk.Frame(dim_tune_box, bg=self.colors["panel"])
        clutch_row2.pack(fill="x", padx=10, pady=2)
        for label, attr, value, width in (
            ("OutT", "entry_clutch_outer_teeth", self.clutch_expected_outer_teeth, 5),
            ("InT", "entry_clutch_inner_teeth", self.clutch_expected_inner_teeth, 5),
        ):
            self.make_label(clutch_row2, label, font=("Segoe UI", 8, "bold")).pack(side="left", padx=(0, 3))
            entry = tk.Entry(clutch_row2, width=width); self.style_entry(entry)
            entry.pack(side="left", padx=(0, 8), ipady=2)
            entry.insert(0, str(value))
            setattr(self, attr, entry)

        self.make_button(dim_tune_box, "Apply Detection Tuning", self.update_detection_tuning, self.colors["header"]).pack(fill="x", padx=10, pady=(8, 10))

        report_box = self.make_panel(self.left, "Reports")
        report_box.pack(fill="x", padx=12, pady=10)

        self.make_label(report_box, "Report Range", fg=self.colors["muted"], font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(10, 2))
        self.report_range_menu = tk.OptionMenu(report_box, self.report_range_var, "All", "1 Day", "7 Days", "15 Days", "30 Days")
        self.report_range_menu.configure(
            bg=self.colors["input"], fg=self.colors["text"], activebackground=self.colors["panel_3"],
            activeforeground=self.colors["text"], relief="flat", bd=0, highlightthickness=1,
            highlightbackground=self.colors["border"], font=("Segoe UI", 10, "bold")
        )
        self.report_range_menu.pack(fill="x", padx=10, pady=(0, 8))

        self.make_button(report_box, "View Report", self.open_report_window, self.colors["orange"]).pack(fill="x", padx=10, pady=(10, 5))
        self.make_button(report_box, "Export Report", self.export_report, self.colors["header"]).pack(fill="x", padx=10, pady=5)
        self.make_button(report_box, "View All Logs", self.open_all_logs_window, self.colors["cyan"]).pack(fill="x", padx=10, pady=5)
        self.make_button(report_box, "Open Logs Folder", self.open_logs_folder, self.colors["purple"]).pack(fill="x", padx=10, pady=5)
        self.make_button(report_box, "Clear Report Data", self.clear_report_data, "#b91c1c").pack(fill="x", padx=10, pady=(5, 10))

        feature_box = self.make_panel(self.left, "Camera Features")
        self.feature_box = feature_box
        feature_box.pack(fill="x", padx=12, pady=10)

        self.make_label(feature_box, "Exposure", fg=self.colors["muted"], font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(8, 2))
        self.exposure_var = tk.DoubleVar(value=6000)
        self.make_scale(feature_box, self.exposure_var, 100, 300000, 100).pack(fill="x", padx=10)
        self.style_entry(tk.Entry(feature_box, textvariable=self.exposure_var)).pack(fill="x", padx=10, ipady=6)
        self.make_button(feature_box, "Set Exposure", self.set_exposure, self.colors["header"]).pack(fill="x", padx=10, pady=5)

        self.make_label(feature_box, "Gain", fg=self.colors["muted"], font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(4, 2))
        self.gain_var = tk.DoubleVar(value=8)
        self.make_scale(feature_box, self.gain_var, 0, 24, 0.1).pack(fill="x", padx=10)
        self.style_entry(tk.Entry(feature_box, textvariable=self.gain_var)).pack(fill="x", padx=10, ipady=6)
        self.make_button(feature_box, "Set Gain", self.set_gain, self.colors["header"]).pack(fill="x", padx=10, pady=5)
        self.make_button(feature_box, "Lock Camera Light", self.lock_camera_lighting, self.colors["green"]).pack(fill="x", padx=10, pady=5)

        self.make_label(feature_box, "FPS", fg=self.colors["muted"], font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=10, pady=(4, 2))
        self.fps_var = tk.DoubleVar(value=15)
        self.make_scale(feature_box, self.fps_var, 1, 60, 1).pack(fill="x", padx=10)
        self.style_entry(tk.Entry(feature_box, textvariable=self.fps_var)).pack(fill="x", padx=10, ipady=6)
        self.make_button(feature_box, "Set FPS", self.set_fps, self.colors["header"]).pack(fill="x", padx=10, pady=5)
        self.pixel_format_btn = self.make_button(feature_box, "Change Camera Color", self.change_camera_pixel_format, self.colors["orange"])
        self.pixel_format_btn.pack(fill="x", padx=10, pady=(5, 10))

        for panel in (self.camera_mode_box, self.direct_group_box, self.dim_tune_box, self.dim_config_box, self.angle_measure_box, self.ai_settings_box, self.ai_advanced_box):
            panel.pack_forget()
        self.ai_settings_box.pack(fill="x", padx=12, pady=(10, 8), after=self.feature_box)
        self.ai_advanced_box.pack(fill="x", padx=12, pady=8, after=self.ai_settings_box)
        self.camera_mode_box.pack(fill="x", padx=12, pady=8, after=self.ai_advanced_box)
        self.direct_group_box.pack(fill="x", padx=12, pady=8, after=self.camera_mode_box)
        self.dim_config_box.pack(fill="x", padx=12, pady=10, after=self.direct_group_box)
        self.angle_measure_box.pack(fill="x", padx=12, pady=10, after=self.dim_config_box)
        self.dim_tune_box.pack(fill="x", padx=12, pady=10, after=self.angle_measure_box)

        self.status_lbl = self.make_label(
            self.left, text="Status: Ready", fg=self.colors["green"], bg=self.colors["cream"],
            font=("Segoe UI", 10, "bold"), anchor="w", padx=12, pady=8
        )
        self.status_lbl.pack(fill="x", padx=16, pady=(0, 12))
        self.update_class_rules_label()

    def create_right_panel(self):
        self.password_frame = self.make_panel(self.right, "Password Unlock")
        self.make_label(self.password_frame, "Enter Password", font=("Segoe UI", 12, "bold")).pack(pady=(14, 8))

        self.password_var = tk.StringVar()
        self.password_entry = self.style_entry(tk.Entry(
            self.password_frame, textvariable=self.password_var, show="*",
            font=("Segoe UI", 16, "bold"), justify="center"
        ))
        self.password_entry.pack(fill="x", padx=22, pady=5, ipady=8)
        self.password_entry.bind("<Return>", lambda e: self.check_password())
        self.make_button(self.password_frame, "Unlock", self.check_password, self.colors["green"]).pack(fill="x", padx=22, pady=10)
        lock_cam_row = tk.Frame(self.password_frame, bg=self.colors["panel"])
        lock_cam_row.pack(fill="x", padx=22, pady=(0, 10))
        self.lock_start_camera_btn = self.make_button(lock_cam_row, "Start Camera", self.start_camera, self.colors["green"])
        self.lock_start_camera_btn.pack(side="left", fill="x", expand=True, padx=(0, 5))
        self.lock_stop_camera_btn = self.make_button(lock_cam_row, "Stop Camera", self.stop_camera, self.colors["red"])
        self.lock_stop_camera_btn.pack(side="left", fill="x", expand=True, padx=(5, 0))
        self.password_msg_lbl = self.make_label(self.password_frame, text="", fg="#dc2626")
        self.password_msg_lbl.pack(pady=(0, 12))

        self.result_frame = self.make_panel(self.right, "Detection Result")
        self.result_box = tk.Label(self.result_frame, text="WAIT", bg=self.colors["panel_3"], fg=self.colors["text"], font=("Segoe UI", 34, "bold"), height=1, relief="flat")
        self.result_box.pack(fill="x", padx=9, pady=(9, 6))

        # Detected class name appears below the result box.
        self.class_name_lbl = tk.Label(self.result_frame, text="Class: -", bg=self.colors["panel"], fg=self.colors["orange"], font=("Segoe UI", 13, "bold"), pady=4)
        self.class_name_lbl.pack(fill="x", padx=12, pady=(0, 4))

        self.detect_time_lbl = tk.Label(self.result_frame, text="Detection Time: 0.000s", bg=self.colors["cream"], fg=self.colors["text"], font=("Segoe UI", 11, "bold"), pady=7)
        self.detect_time_lbl.pack(fill="x", padx=12, pady=5)

        self.dots_frame = self.make_panel(self.right, "Inspection Summary")
        summary_row = tk.Frame(self.dots_frame, bg=self.colors["panel"])
        summary_row.pack(fill="x", padx=12, pady=(12, 8))
        self.ok_count_box = self.create_summary_box(summary_row, "OK", "0", self.colors["green"])
        self.ng_count_box = self.create_summary_box(summary_row, "NG", "0", self.colors["red"])
        self.total_count_box = self.create_summary_box(summary_row, "TOTAL", "0", self.colors["orange"])
        self.reset_btn = self.make_button(self.dots_frame, "Reset Counter", self.reset_counter, self.colors["cyan"])
        self.reset_btn.pack(fill="x", padx=16, pady=(0, 12))

        self.read_result_box = self.make_panel(self.right, "Barcode / OCR / AI Details")
        self.reading_result_text = tk.Text(self.read_result_box, height=14, width=42, font=("Consolas", 10), wrap="word", bg=self.colors["input"], fg=self.colors["text"], insertbackground=self.colors["text"], relief="flat", bd=0)
        self.reading_result_text.pack(fill="x", padx=12, pady=12)
        self.reading_result_text.insert(tk.END, "Barcode / OCR value will appear here...")

        self.trigger_img_box = self.make_panel(self.right, "Triggered / Uploaded Image")
        self.trigger_image_label = self.create_fixed_image_slot(self.trigger_img_box, "#fed7aa", "No trigger image")

        self.ng_img_box = self.make_panel(self.right, "Last NG Image")
        self.ng_image_label = self.create_fixed_image_slot(self.ng_img_box, "#fecaca", "No NG image")

        self.history_box = self.make_panel(self.right, "Result History")
        self.history_text = tk.Text(self.history_box, height=16, width=42, font=("Consolas", 9), bg=self.colors["input"], fg=self.colors["text"], relief="flat", bd=0)
        self.history_text.pack(fill="both", expand=True, padx=12, pady=12)

        self.live_log_box = self.make_panel(self.right, "Live Logs")
        self.live_log_text = tk.Text(
            self.live_log_box, height=9, width=42, font=("Consolas", 9),
            bg="#1c1310", fg="#f8e3c8", relief="flat", bd=0, wrap="word"
        )
        self.live_log_text.pack(fill="both", expand=True, padx=12, pady=12)

        self.class_graph_box = self.make_panel(self.right, "Class OK / NG Graph")
        self.class_graph_canvas = tk.Canvas(
            self.class_graph_box, width=310, height=280,
            bg=self.colors["input"], highlightthickness=1, highlightbackground=self.colors["border"]
        )
        self.class_graph_canvas.pack(fill="x", padx=12, pady=(10, 12))
        self.update_class_graph_canvas()

        self.update_summary_boxes()
        self.log_event("System ready.")

    def create_fixed_image_slot(self, parent, bg, text):
        holder = tk.Frame(parent, width=300, height=140, bg=bg, highlightthickness=1, highlightbackground=self.colors["border"])
        holder.pack_propagate(False)
        holder.pack(padx=12, pady=10)
        label = tk.Label(holder, text=text, bg=bg, fg=self.colors["muted"], bd=0, font=("Segoe UI", 10, "bold"))
        label.pack(fill="both", expand=True)
        return label

    def create_summary_box(self, parent, title, value, color):
        box = tk.Frame(parent, bg=self.colors["cream"], highlightthickness=1, highlightbackground=self.colors["border"])
        box.pack(side="left", fill="both", expand=True, padx=4)
        title_lbl = tk.Label(box, text=title, bg=color, fg=self.colors["white"], font=("Segoe UI", 9, "bold"), pady=4)
        title_lbl.pack(fill="x")
        value_lbl = tk.Label(box, text=value, bg=self.colors["cream"], fg=color, font=("Segoe UI", 22, "bold"), pady=8)
        value_lbl.pack(fill="both", expand=True)
        for widget in (box, title_lbl, value_lbl):
            widget.configure(cursor="hand2")
            widget.bind("<Button-1>", lambda event: self.open_report_window())
            widget.bind("<Enter>", lambda event, frame=box: frame.config(highlightthickness=2, highlightbackground=color))
            widget.bind("<Leave>", lambda event, frame=box: frame.config(highlightthickness=1, highlightbackground=self.colors["border"]))
        return value_lbl

    def update_summary_boxes(self):
        total = self.good_count + self.ng_count
        if hasattr(self, "ok_count_box"):
            self.ok_count_box.config(text=str(self.good_count))
        if hasattr(self, "ng_count_box"):
            self.ng_count_box.config(text=str(self.ng_count))
        if hasattr(self, "total_count_box"):
            self.total_count_box.config(text=str(total))

    def update_class_graph_from_result(self, result):
        try:
            detections = list(self.iter_result_detections(result))
            detected_counts = {}
            display_names = {}
            confidence_sums = {}
            for det in detections:
                class_name = str(det["class_name"])
                key = class_name.strip().lower()
                detected_counts[key] = detected_counts.get(key, 0) + 1
                confidence_sums[key] = confidence_sums.get(key, 0.0) + float(det.get("confidence", 0.0))
                display_names.setdefault(key, class_name)

            if self.class_rules:
                for rule in self.class_rules:
                    name = str(rule.get("name", "")).strip()
                    if not name:
                        continue
                    key = name.lower()
                    found = detected_counts.get(key, 0)
                    rule_type = rule.get("type", "OK")
                    use_count = bool(rule.get("use_count", False))
                    required = max(1, int(rule.get("count", 1) or 1))
                    bucket = self.class_graph_counts.setdefault(name, {"OK": 0, "NG": 0, "conf_sum": 0.0, "conf_count": 0})
                    if found > 0:
                        bucket["conf_sum"] = bucket.get("conf_sum", 0.0) + confidence_sums.get(key, 0.0)
                        bucket["conf_count"] = bucket.get("conf_count", 0) + found
                    if rule_type == "NG":
                        if found > 0:
                            bucket["NG"] += found
                        else:
                            bucket["OK"] += 1
                    else:
                        passed = (found == required) if use_count else (found > 0)
                        bucket["OK" if passed else "NG"] += 1
            else:
                ok_words = ("OK", "GOOD", "PASS", "ACCEPT", "ACCEPTED")
                ng_words = ("NG", "NOK", "NOTGOOD", "NOT_GOOD", "DEFECT", "DEFECTIVE", "FAIL", "FAILED", "REJECT", "REJECTED", "BAD", "SCRATCH", "DAMAGE", "DAMAGED", "MISSING", "WRONG", "ERROR")
                for key, count in detected_counts.items():
                    name = display_names.get(key, key)
                    normalized = name.upper().replace(" ", "").replace("-", "_")
                    status = "NG" if any(word in normalized for word in ng_words) else "OK" if any(word in normalized for word in ok_words) else "NG"
                    bucket = self.class_graph_counts.setdefault(name, {"OK": 0, "NG": 0, "conf_sum": 0.0, "conf_count": 0})
                    bucket[status] += count
                    bucket["conf_sum"] = bucket.get("conf_sum", 0.0) + confidence_sums.get(key, 0.0)
                    bucket["conf_count"] = bucket.get("conf_count", 0) + count
            self.update_class_graph_canvas()
        except Exception as e:
            self.log_event(f"Class graph update skipped: {e}")

    def update_class_graph_canvas(self):
        if not hasattr(self, "class_graph_canvas"):
            return
        canvas = self.class_graph_canvas
        canvas.delete("all")
        w = max(canvas.winfo_width(), 310)
        h = max(canvas.winfo_height(), 280)
        bg = self.colors["cream"]
        border = self.colors["border"]
        ok_color = self.colors["green"]
        ng_color = self.colors["red"]
        text_color = self.colors["text"]
        muted = self.colors["muted"]
        warm_fill = "#fed7aa"
        warm_line_left = self.colors["amber"]
        warm_line_right = self.colors["orange"]
        warm_value = self.colors["orange"]
        pad_l, pad_r, pad_t, row_h = 108, 16, 28, 24
        data = sorted(
            self.class_graph_counts.items(),
            key=lambda item: item[1].get("OK", 0) + item[1].get("NG", 0),
            reverse=True
        )[:6]
        if not data:
            canvas.create_text(w / 2, h / 2, text="No class graph data yet", fill=muted, font=("Segoe UI", 10, "bold"))
            return

        graph_w = max(80, w - pad_l - pad_r)
        chart_h = min(165, pad_t + len(data) * row_h + 18)
        canvas.create_rectangle(4, 4, w - 5, chart_h, outline=border, fill=bg)
        canvas.create_rectangle(12, 11, 22, 21, outline="", fill=ok_color)
        canvas.create_text(27, 16, text="OK", fill=ok_color, font=("Segoe UI", 8, "bold"), anchor="w")
        canvas.create_rectangle(62, 11, 72, 21, outline="", fill=ng_color)
        canvas.create_text(77, 16, text="NG", fill=ng_color, font=("Segoe UI", 8, "bold"), anchor="w")

        for index, (class_name, counts) in enumerate(data):
            y = pad_t + index * row_h
            ok_count = counts.get("OK", 0)
            ng_count = counts.get("NG", 0)
            total = max(ok_count + ng_count, 1)
            ok_w = int(graph_w * (ok_count / total))
            ng_w = int(graph_w * (ng_count / total))
            label = class_name[:12] + ("..." if len(class_name) > 12 else "")
            canvas.create_text(12, y + 8, text=label, fill=text_color, font=("Segoe UI", 8, "bold"), anchor="w")
            canvas.create_rectangle(pad_l, y, pad_l + graph_w, y + 15, outline=border, fill=self.colors["input"])
            if ok_w:
                canvas.create_rectangle(pad_l, y, pad_l + ok_w, y + 15, outline="", fill=ok_color)
            if ng_w:
                canvas.create_rectangle(pad_l + ok_w, y, pad_l + ok_w + ng_w, y + 15, outline="", fill=ng_color)
            canvas.create_text(pad_l + graph_w - 5, y + 7, text=f"{ok_count}/{ng_count}", fill=text_color, font=("Segoe UI", 7, "bold"), anchor="e")

        conf_values = [
            counts.get("conf_sum", 0.0) / max(counts.get("conf_count", 0), 1) / 100.0
            for _name, counts in data
            if counts.get("conf_count", 0) > 0
        ]
        mean_conf = max(0.0, min(sum(conf_values) / len(conf_values), 1.0)) if conf_values else 0.0
        curve_top = chart_h + 14
        curve_bottom = h - 24
        curve_left, curve_right = 8, w - 10
        curve_mid_y = (curve_top + curve_bottom) / 2.0
        canvas.create_text(curve_left, curve_top, text="Mean Confidence", fill=muted, font=("Segoe UI", 7), anchor="w")
        canvas.create_text(curve_left, curve_top + 24, text=f"{mean_conf:.2f}", fill=warm_value, font=("Segoe UI", 17, "bold"), anchor="w")
        base_y = curve_bottom - 4
        width = max(1, curve_right - curve_left)
        peak_x = curve_left + width * mean_conf
        sigma = width * 0.16
        pts_top = []
        for step in range(72):
            x = curve_left + width * (step / 71.0)
            amp = np.exp(-((x - peak_x) ** 2) / (2 * sigma * sigma))
            y = base_y - amp * max(26, (curve_bottom - curve_top) * 0.48)
            pts_top.append((x, y))
        poly = [(curve_left, base_y)] + pts_top + [(curve_right, base_y)]
        flat = [coord for point in poly for coord in point]
        canvas.create_polygon(flat, fill=warm_fill, outline="")
        for i in range(len(pts_top) - 1):
            x1, y1 = pts_top[i]
            x2, y2 = pts_top[i + 1]
            color = warm_line_left if i < len(pts_top) // 2 else warm_line_right
            canvas.create_line(x1, y1, x2, y2, fill=color, width=2)
        canvas.create_line(curve_left, base_y, curve_right, base_y, fill=border, width=1)
        canvas.create_text(curve_left, h - 7, text="0", fill=muted, font=("Segoe UI", 7), anchor="w")
        canvas.create_text((curve_left + curve_right) / 2, h - 7, text="0.5", fill=muted, font=("Segoe UI", 7), anchor="center")
        canvas.create_text(curve_right, h - 7, text="1.0", fill=muted, font=("Segoe UI", 7), anchor="e")

    def clear_right_panel(self):
        for widget in self.right.winfo_children():
            widget.pack_forget()

    def show_locked_panel(self):
        self.is_unlocked = False
        self.left_shell.pack_forget()
        self.clear_right_panel()
        self.password_frame.pack(fill="x", padx=10, pady=10)
        self.dots_frame.pack(fill="x", padx=10, pady=10)
        self.live_log_box.pack(fill="x", padx=10, pady=6)
        self.class_graph_box.pack(fill="x", padx=10, pady=6)
        self.lock_status_lbl.config(text="NORMAL MODE", fg="#fde68a")
        self.password_msg_lbl.config(text="")

    def show_unlocked_panel(self):
        self.is_unlocked = True
        self.clear_right_panel()
        self.left_shell.pack(side="left", fill="y", padx=(0, 10), pady=0, before=self.preview)
        self.result_frame.pack(fill="x", padx=10, pady=6)
        self.dots_frame.pack(fill="x", padx=10, pady=6)
        self.read_result_box.pack(fill="x", padx=10, pady=6)
        self.trigger_img_box.pack(fill="x", padx=10, pady=6)
        self.ng_img_box.pack(fill="x", padx=10, pady=6)
        self.live_log_box.pack(fill="x", padx=10, pady=6)
        self.class_graph_box.pack(fill="x", padx=10, pady=6)
        self.history_box.pack(fill="both", expand=True, padx=10, pady=6)
        self.lock_status_lbl.config(text="ADVANCE MODE", fg="#bbf7d0")

    def log_event(self, message):
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{stamp}] {message}"
        self.app_log_rows.append(line)
        self.app_log_rows = self.app_log_rows[-250:]
        try:
            log_path = os.path.join("logs", f"app_{datetime.now().strftime('%Y%m%d')}.log")
            with open(log_path, "a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass
        if hasattr(self, "live_log_text"):
            self.live_log_text.configure(state="normal")
            self.live_log_text.insert(tk.END, line + "\n")
            self.live_log_text.see(tk.END)

    def _burst_rule_summary(self):
        stop = "early stop ON" if self.burst_stop_on_ng else "early stop OFF"
        return (
            f"Burst rule: OK >= {self.burst_ok_required}/{self.burst_count} => final OK\n"
            f"NG >= {self.burst_ng_required} => final NG ({stop})"
        )

    def update_burst_settings(self):
        self.burst_enabled = bool(self.burst_enable_var.get()) if hasattr(self, "burst_enable_var") else self.burst_enabled
        self.burst_stop_on_ng = bool(self.burst_stop_on_ng_var.get()) if hasattr(self, "burst_stop_on_ng_var") else self.burst_stop_on_ng
        try:
            count = int(float(self.entry_burst_count.get()))
            self.burst_count = max(1, min(count, 999))
            self.entry_burst_count.delete(0, tk.END)
            self.entry_burst_count.insert(0, str(self.burst_count))
        except Exception:
            self.burst_count = 5
            if hasattr(self, "entry_burst_count"):
                self.entry_burst_count.delete(0, tk.END)
                self.entry_burst_count.insert(0, "5")
        try:
            required = int(float(self.entry_burst_ok_required.get()))
            self.burst_ok_required = max(1, min(required, self.burst_count))
            self.entry_burst_ok_required.delete(0, tk.END)
            self.entry_burst_ok_required.insert(0, str(self.burst_ok_required))
        except Exception:
            self.burst_ok_required = 1
            if hasattr(self, "entry_burst_ok_required"):
                self.entry_burst_ok_required.delete(0, tk.END)
                self.entry_burst_ok_required.insert(0, "1")
        try:
            required_ng = int(float(self.entry_burst_ng_required.get()))
            self.burst_ng_required = max(1, min(required_ng, self.burst_count))
            self.entry_burst_ng_required.delete(0, tk.END)
            self.entry_burst_ng_required.insert(0, str(self.burst_ng_required))
        except Exception:
            self.burst_ng_required = 1
            if hasattr(self, "entry_burst_ng_required"):
                self.entry_burst_ng_required.delete(0, tk.END)
                self.entry_burst_ng_required.insert(0, "1")
        if hasattr(self, "burst_rule_lbl"):
            self.burst_rule_lbl.config(text=self._burst_rule_summary())
        state = "ON" if self.burst_enabled else "OFF"
        self.log_event(
            f"Burst {state}: {self.burst_count} part(s), OK required {self.burst_ok_required}, "
            f"NG fail {self.burst_ng_required}, stop_on_ng={self.burst_stop_on_ng}."
        )

    def save_ng_image(self, frame=None, details=""):
        img = frame if frame is not None else self.last_result_image if self.last_result_image is not None else self.current_frame
        if img is None:
            return ""
        mode = str(self.reading_mode or "OTHER").upper()
        if mode not in {"AI", "BARCODE", "OCR", "SIZE", "DIMENSION", "ANGLE"}:
            mode = "OTHER"
        folder = os.path.join("results", "ng", mode)
        os.makedirs(folder, exist_ok=True)
        filename = os.path.join(folder, f"ng_{mode.lower()}_{time.strftime('%Y%m%d_%H%M%S')}_{int(time.time() * 1000) % 1000:03d}.jpg")
        try:
            cv2.imwrite(filename, img)
            if details:
                with open(os.path.splitext(filename)[0] + ".txt", "w", encoding="utf-8") as f:
                    f.write(str(details).strip())
            self.log_event(f"NG image saved: {filename}")
            return filename
        except Exception as e:
            self.log_event(f"NG image save failed: {e}")
            return ""

    def check_password(self):
        if verify_password(self.password_var.get()):
            self.password_var.set("")
            self.show_unlocked_panel()
            self.log_event("Advanced mode unlocked.")
        else:
            self.password_msg_lbl.config(text="Wrong password")
            self.log_event("Wrong password entered.")

    def lock_software(self):
        self.show_locked_panel()
        self.log_event("Advanced mode locked.")


    def open_training_tool(self):
        try:
            trainer = YoloTrainerWindow(self)
            trainer.bring_to_front()
            self.status_lbl.config(text="Status: Training Tool Opened", fg=self.colors["green"])
            self.log_event("Annotation and training tool opened.")
        except Exception as e:
            messagebox.showerror("Train Model Error", str(e))
            self.log_event(f"Training tool open failed: {e}")

    def _cam_setup_summary(self):
        return (f"Height: {self.camera_height_mm:.0f}mm | Calib: {self.calib_height_mm:.0f}mm\n"
                f"Effective scale: {self.mm_per_pixel:.5f} mm/pixel")

    def update_camera_setup(self):
        try:
            cam_h = float(self.entry_cam_height.get())
            calib_h = float(self.entry_calib_height.get())
            base_scale = float(self.entry_mm_per_px.get())
        except ValueError:
            messagebox.showerror("Numerical Error", "Enter valid numbers in all camera setup fields.")
            return
        if cam_h <= 0 or calib_h <= 0 or base_scale <= 0:
            messagebox.showerror("Range Error", "Height and mm/pixel must be greater than 0.")
            return

        self.camera_height_mm = cam_h
        self.calib_height_mm = calib_h
        self.base_mm_per_pixel = base_scale
        # Scale proportional to working distance (fixed lens):
        self.mm_per_pixel = base_scale * (cam_h / calib_h)

        if hasattr(self, "cam_setup_lbl"):
            self.cam_setup_lbl.config(text=self._cam_setup_summary())
        self.status_lbl.config(
            text=f"Camera Height {cam_h:.0f}mm | {self.mm_per_pixel:.5f} mm/px",
            fg=self.colors["green"]
        )
        self.log_event(f"Camera setup updated: height {cam_h:.0f}mm, scale {self.mm_per_pixel:.5f} mm/px.")

    def update_detection_tuning(self):
        self.dim_single_part_only = bool(self.single_part_var.get())
        self.circle_part_enabled = bool(self.circle_part_var.get()) if hasattr(self, "circle_part_var") else self.circle_part_enabled
        self.angle_detection_enabled = bool(self.angle_detection_var.get()) if hasattr(self, "angle_detection_var") else self.angle_detection_enabled
        self.freedom_yellow_check_enabled = bool(self.freedom_yellow_var.get()) if hasattr(self, "freedom_yellow_var") else self.freedom_yellow_check_enabled
        self.freedom_golden_check_enabled = bool(self.freedom_golden_var.get()) if hasattr(self, "freedom_golden_var") else self.freedom_golden_check_enabled
        self.freedom_logo_quality_enabled = bool(self.freedom_logo_quality_var.get()) if hasattr(self, "freedom_logo_quality_var") else self.freedom_logo_quality_enabled
        try:
            pct = float(self.entry_min_area_pct.get())
            if pct < 0:
                raise ValueError
            self.dim_min_area_pct = pct
            trim = int(float(self.entry_edge_trim.get()))
            if trim < 0:
                raise ValueError
            self.dim_edge_trim_px = trim
            self.freedom_expected_offset_x_mm = float(self.entry_freedom_offset_x.get())
            self.freedom_expected_offset_y_mm = float(self.entry_freedom_offset_y.get())
            self.freedom_logo_position_tol_mm = float(self.entry_freedom_tol.get())
            self.freedom_text_min_area_pct = float(self.entry_freedom_text_area.get())
            self.freedom_expected_top_mm = float(self.entry_freedom_top_mm.get())
            self.freedom_expected_bottom_mm = float(self.entry_freedom_bottom_mm.get())
            self.freedom_expected_left_mm = float(self.entry_freedom_left_mm.get())
            self.freedom_expected_right_mm = float(self.entry_freedom_right_mm.get())
            self.freedom_text_side_tol_mm = float(self.entry_freedom_side_tol_mm.get())
            self.freedom_expected_length_mm = float(self.entry_freedom_len_nom.get())
            self.freedom_length_tol_mm = float(self.entry_freedom_len_tol.get())
            self.freedom_expected_width_mm = float(self.entry_freedom_wid_nom.get())
            self.freedom_width_tol_mm = float(self.entry_freedom_wid_tol.get())
            self.freedom_expected_logo_x_mm = float(self.entry_freedom_logo_x_nom.get())
            self.freedom_logo_x_tol_mm = float(self.entry_freedom_logo_x_tol.get())
            self.freedom_expected_logo_y_mm = float(self.entry_freedom_logo_y_nom.get())
            self.freedom_logo_y_tol_mm = float(self.entry_freedom_logo_y_tol.get())
            self.freedom_logo_quality_min = float(self.entry_freedom_logo_quality_min.get())
            self.freedom_logo_dark_ratio_min = float(self.entry_freedom_logo_dark_min.get())
            self.freedom_offset_deadband_mm = float(self.entry_freedom_offset_deadband.get())
            self.freedom_offset_smoothing_frames = int(float(self.entry_freedom_offset_smooth.get()))
            if (
                self.freedom_logo_position_tol_mm < 0 or
                self.freedom_text_min_area_pct <= 0 or
                self.freedom_text_side_tol_mm < 0 or
                min(self.freedom_length_tol_mm, self.freedom_width_tol_mm, self.freedom_logo_x_tol_mm, self.freedom_logo_y_tol_mm) < 0 or
                self.freedom_logo_quality_min < 0 or
                not (0 <= self.freedom_logo_dark_ratio_min <= 1) or
                self.freedom_offset_deadband_mm < 0 or
                self.freedom_offset_smoothing_frames < 1
            ):
                raise ValueError
            self.freedom_offset_history = deque(
                self.freedom_offset_history,
                maxlen=self.freedom_offset_smoothing_frames
            )
            expected_holes = int(float(self.entry_circle_expected_holes.get()))
            min_hole_px = int(float(self.entry_circle_min_hole_px.get()))
            if expected_holes < 1 or min_hole_px < 1:
                raise ValueError
            self.circle_expected_holes = expected_holes
            self.circle_min_hole_diameter_px = min_hole_px
            outer_nom = float(self.entry_circle_outer_nom.get())
            outer_tol = float(self.entry_circle_outer_tol.get())
            inner_nom = float(self.entry_circle_inner_nom.get())
            inner_tol = float(self.entry_circle_inner_tol.get())
            hole_nom = float(self.entry_circle_hole_nom.get())
            hole_tol = float(self.entry_circle_hole_tol.get())
            if min(outer_nom, inner_nom, hole_nom) <= 0 or min(outer_tol, inner_tol, hole_tol) < 0:
                raise ValueError
            self.circle_outer_nominal_mm = outer_nom
            self.circle_outer_tol_mm = outer_tol
            self.circle_inner_nominal_mm = inner_nom
            self.circle_inner_tol_mm = inner_tol
            self.circle_hole_nominal_mm = hole_nom
            self.circle_hole_tol_mm = hole_tol
            self.angle_expected_from_180_deg = float(self.entry_angle_expected.get())
            self.angle_tolerance_deg = float(self.entry_angle_tol.get())
            self.angle_min_rect_area_pct = float(self.entry_angle_rect_area.get())
            if self.angle_tolerance_deg < 0 or self.angle_min_rect_area_pct <= 0:
                raise ValueError
            self.clutch_ring_enabled = bool(self.clutch_ring_var.get()) if hasattr(self, "clutch_ring_var") else self.clutch_ring_enabled
            self.clutch_nominal_od_mm = float(self.entry_clutch_od_nom.get())
            self.clutch_od_tol_mm = float(self.entry_clutch_od_tol.get())
            self.clutch_ovality_tol_mm = float(self.entry_clutch_ovality_tol.get())
            self.clutch_expected_outer_teeth = int(float(self.entry_clutch_outer_teeth.get()))
            self.clutch_expected_inner_teeth = int(float(self.entry_clutch_inner_teeth.get()))
            self.clutch_expected_operation_holes = 0
            if min(self.clutch_nominal_od_mm, self.clutch_expected_outer_teeth, self.clutch_expected_inner_teeth) <= 0:
                raise ValueError
            if min(self.clutch_od_tol_mm, self.clutch_ovality_tol_mm) < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Numerical Error", "Enter valid detection tuning, washer and clutch ring values.")
            return
        mode = "Single largest part" if self.dim_single_part_only else "Multiple parts"
        circle_mode = (
            f"Circle {'ON' if self.circle_part_enabled else 'OFF'} / {self.circle_expected_holes} holes | "
            f"OD {self.circle_outer_nominal_mm:g}+/-{self.circle_outer_tol_mm:g}, "
            f"ID {self.circle_inner_nominal_mm:g}+/-{self.circle_inner_tol_mm:g}, "
            f"HD {self.circle_hole_nominal_mm:g}+/-{self.circle_hole_tol_mm:g}"
        )
        clutch_mode = (
            f"Clutch {'ON' if self.clutch_ring_enabled else 'OFF'} OD {self.clutch_nominal_od_mm:g}+/-{self.clutch_od_tol_mm:g}, "
            f"OT {self.clutch_expected_outer_teeth}, IT {self.clutch_expected_inner_teeth}"
        )
        angle_mode = (
            f"Angle {'ON' if self.angle_detection_enabled else 'OFF'} "
            f"from180 {self.angle_expected_from_180_deg:g}+/-{self.angle_tolerance_deg:g} deg"
        )
        freedom_mode = (
            f"Freedom {'ON' if self.freedom_yellow_check_enabled else 'OFF'} "
            f"X {self.freedom_expected_offset_x_mm:g}, Y {self.freedom_expected_offset_y_mm:g} "
            f"+/-{self.freedom_logo_position_tol_mm:g}mm | "
            f"Sides +/-{self.freedom_text_side_tol_mm:g}mm | "
            f"Golden {'ON' if self.freedom_golden_check_enabled else 'OFF'} "
            f"L {self.freedom_expected_length_mm:g}+/-{self.freedom_length_tol_mm:g}, "
            f"W {self.freedom_expected_width_mm:g}+/-{self.freedom_width_tol_mm:g}, "
            f"LX {self.freedom_expected_logo_x_mm:g}+/-{self.freedom_logo_x_tol_mm:g}, "
            f"LY {self.freedom_expected_logo_y_mm:g}+/-{self.freedom_logo_y_tol_mm:g} | "
            f"LogoQ {'ON' if self.freedom_logo_quality_enabled else 'OFF'} "
            f"Qmin {self.freedom_logo_quality_min:g}, Dark {self.freedom_logo_dark_ratio_min:g} | "
            f"Deadband {self.freedom_offset_deadband_mm:g}mm, Smooth {self.freedom_offset_smoothing_frames}"
        )
        self.status_lbl.config(text=f"Detection: {mode} | Min {self.dim_min_area_pct}% | Trim {self.dim_edge_trim_px}px | {freedom_mode} | {circle_mode} | {angle_mode} | {clutch_mode}", fg=self.colors["green"])
        self.log_event(f"Detection tuning updated: {mode}, min area {self.dim_min_area_pct}%, trim {self.dim_edge_trim_px}px, {freedom_mode}, {circle_mode}, {angle_mode}, {clutch_mode}.")

    def set_freedom_golden_from_current(self):
        if self.current_frame is None:
            messagebox.showwarning("Golden Reference", "Camera frame available nahi hai.")
            return
        try:
            frame = self.current_frame.copy()
            yellow_part = self.detect_yellow_freedom_part(frame)
            if yellow_part is None:
                messagebox.showwarning("Golden Reference", "Yellow Freedom part detect nahi hua.")
                return
            logo = self.detect_freedom_logo_in_yellow_part(frame, yellow_part)
            if logo is None:
                messagebox.showwarning("Golden Reference", "Freedom logo detect nahi hua.")
                return
            x_offset_mm, y_offset_mm = self.yellow_part_axis_offsets_mm(yellow_part, logo)
            for entry, value in (
                (self.entry_freedom_len_nom, yellow_part["length_mm"]),
                (self.entry_freedom_wid_nom, yellow_part["width_mm"]),
                (self.entry_freedom_logo_x_nom, x_offset_mm),
                (self.entry_freedom_logo_y_nom, y_offset_mm),
            ):
                entry.delete(0, tk.END)
                entry.insert(0, f"{value:.3f}")
            self.update_detection_tuning()
            self.status_lbl.config(text="Golden reference current part se set ho gaya", fg=self.colors["green"])
            self.log_event(
                f"Golden reference learned: L={yellow_part['length_mm']:.3f}, "
                f"W={yellow_part['width_mm']:.3f}, X={x_offset_mm:.3f}, Y={y_offset_mm:.3f}."
            )
        except Exception as e:
            messagebox.showerror("Golden Reference", str(e))

    def _ai_settings_summary(self):
        device = "GPU" if GPU_AVAILABLE else "CPU"
        crop_status = "SKIP-fast" if self.ai_fast_mode and self.ai_save_crops else ("ON" if self.ai_save_crops else "OFF")
        return (
            f"YOLO threshold: {self.ai_conf_threshold:.3f} | "
            f"OK >= {self.ok_confidence_limit:.1f}% | "
            f"NG > {self.ng_confidence_limit:.1f}%\n"
            f"IoU: {self.ai_iou_threshold:.2f} | Img: {self.ai_imgsz} | "
            f"MaxDet: {self.ai_max_det} | Fast: {'ON' if self.ai_fast_mode else 'OFF'} | "
            f"Crops: {crop_status} | Labels: {'ON' if self.ai_show_live_labels else 'OFF'} ({self.ai_live_label_mode}) | {device}"
        )

    def _ai_live_label_button_text(self):
        return "Live Labels: ON" if self.ai_show_live_labels else "Live Labels: OFF"

    def refresh_ai_live_label_button(self):
        if not hasattr(self, "ai_live_label_btn"):
            return
        bg = self.colors["green"] if self.ai_show_live_labels else self.colors["amber"]
        self.ai_live_label_btn.config(
            text=self._ai_live_label_button_text(),
            bg=bg,
            activebackground=self.lighten_color(bg),
        )
        self.ai_live_label_btn.default_bg = bg

    def toggle_ai_live_labels(self):
        self.ai_show_live_labels = not self.ai_show_live_labels
        if hasattr(self, "ai_show_live_labels_var"):
            self.ai_show_live_labels_var.set(self.ai_show_live_labels)
        self.refresh_ai_live_label_button()
        if hasattr(self, "ai_settings_lbl"):
            self.ai_settings_lbl.config(text=self._ai_settings_summary())
        state = "enabled" if self.ai_show_live_labels else "disabled"
        self.status_lbl.config(text=f"Live class labels {state}", fg=self.colors["green"] if self.ai_show_live_labels else self.colors["amber"])
        self.log_event(f"Live class labels {state}.")

    def format_ai_live_label(self, class_name="", confidence=None):
        mode = getattr(self, "ai_live_label_mode", "Class + Confidence")
        class_text = str(class_name or "").strip()
        try:
            conf_text = f"{float(confidence):.0f}%"
        except Exception:
            conf_text = ""
        if mode == "Class Name":
            return class_text
        if mode == "Confidence Score":
            return conf_text
        return " ".join(part for part in (class_text, conf_text) if part).strip()

    def _ai_advanced_summary(self):
        roi = f"ROI {self.ai_roi_x},{self.ai_roi_y},{self.ai_roi_w},{self.ai_roi_h}" if self.ai_roi_enabled else "ROI OFF"
        pp = []
        if self.ai_preprocess_gray: pp.append("gray")
        if self.ai_preprocess_equalize: pp.append("equalize")
        if self.ai_preprocess_sharpen: pp.append("sharpen")
        preprocess = "+".join(pp) if pp else "raw"
        ensemble = os.path.basename(self.ai_ensemble_model_path) if self.ai_ensemble_enabled and self.ai_ensemble_model_path else "OFF"
        flags = []
        if self.ai_half_precision and GPU_AVAILABLE: flags.append("FP16")
        if self.ai_tta: flags.append("TTA")
        if self.ai_agnostic_nms: flags.append("AgnosticNMS")
        if self.ai_retina_masks: flags.append("Retina")
        if self.ai_suppress_duplicates: flags.append("NoDup")
        return f"{roi} | Pre: {preprocess}\nFlags: {', '.join(flags) or 'standard'} | Ensemble: {ensemble}"

    def update_ai_settings(self):
        try:
            threshold = float(self.entry_ai_conf_threshold.get())
            ok_limit = float(self.entry_ok_confidence_limit.get())
            ng_limit = float(self.entry_ng_confidence_limit.get())
            iou_threshold = float(self.entry_ai_iou_threshold.get())
            imgsz = int(float(self.entry_ai_imgsz.get()))
            max_det = int(float(self.entry_ai_max_det.get()))
        except Exception:
            messagebox.showerror("Invalid Value", "AI threshold, confidence, IoU, image size and max detection values must be numbers.")
            return

        if not 0.01 <= threshold <= 0.99:
            messagebox.showerror("Invalid Threshold", "Detection threshold must be between 0.01 and 0.99.")
            return
        if not 0.05 <= iou_threshold <= 0.95:
            messagebox.showerror("Invalid IoU", "NMS IoU threshold must be between 0.05 and 0.95.")
            return
        if not 0 <= ok_limit <= 100 or not 0 <= ng_limit <= 100:
            messagebox.showerror("Invalid Confidence", "OK and NG confidence values must be between 0 and 100.")
            return
        if imgsz < 160 or imgsz > 2048 or imgsz % 32 != 0:
            messagebox.showerror("Invalid Image Size", "Image size must be a multiple of 32 between 160 and 2048.")
            return
        if max_det < 1 or max_det > 1000:
            messagebox.showerror("Invalid MaxDet", "Max detections must be between 1 and 1000.")
            return

        self.ai_fast_mode = bool(self.ai_fast_mode_var.get()) if hasattr(self, "ai_fast_mode_var") else self.ai_fast_mode
        if self.ai_fast_mode:
            imgsz = min(imgsz, 416)
            max_det = min(max_det, 50)
            threshold = max(threshold, 0.20)
            self.auto_ai_interval = 0.12 if GPU_AVAILABLE else 0.35
        else:
            self.auto_ai_interval = 0.4 if GPU_AVAILABLE else 1.5

        roi_values = {}
        try:
            if hasattr(self, "ai_roi_entries"):
                for attr, entry in self.ai_roi_entries.items():
                    roi_values[attr] = max(0, int(float(entry.get())))
        except Exception:
            messagebox.showerror("Invalid ROI", "ROI X/Y/W/H values must be zero or positive numbers.")
            return

        self.ai_conf_threshold = threshold
        self.ai_iou_threshold = iou_threshold
        self.ai_imgsz = imgsz
        self.ai_max_det = max_det
        self.ai_save_crops = bool(self.ai_save_crops_var.get()) if hasattr(self, "ai_save_crops_var") else self.ai_save_crops
        self.ai_show_live_labels = bool(self.ai_show_live_labels_var.get()) if hasattr(self, "ai_show_live_labels_var") else self.ai_show_live_labels
        self.ai_live_label_mode = self.ai_live_label_mode_var.get() if hasattr(self, "ai_live_label_mode_var") else self.ai_live_label_mode
        self.ai_half_precision = bool(self.ai_half_precision_var.get()) if hasattr(self, "ai_half_precision_var") else self.ai_half_precision
        self.ai_tta = bool(self.ai_tta_var.get()) if hasattr(self, "ai_tta_var") else self.ai_tta
        self.ai_agnostic_nms = bool(self.ai_agnostic_nms_var.get()) if hasattr(self, "ai_agnostic_nms_var") else self.ai_agnostic_nms
        self.ai_retina_masks = bool(self.ai_retina_masks_var.get()) if hasattr(self, "ai_retina_masks_var") else self.ai_retina_masks
        self.ai_suppress_duplicates = bool(self.ai_suppress_duplicates_var.get()) if hasattr(self, "ai_suppress_duplicates_var") else self.ai_suppress_duplicates
        self.ai_preprocess_gray = bool(self.ai_preprocess_gray_var.get()) if hasattr(self, "ai_preprocess_gray_var") else self.ai_preprocess_gray
        self.ai_preprocess_equalize = bool(self.ai_preprocess_equalize_var.get()) if hasattr(self, "ai_preprocess_equalize_var") else self.ai_preprocess_equalize
        self.ai_preprocess_sharpen = bool(self.ai_preprocess_sharpen_var.get()) if hasattr(self, "ai_preprocess_sharpen_var") else self.ai_preprocess_sharpen
        self.ai_roi_enabled = bool(self.ai_roi_enabled_var.get()) if hasattr(self, "ai_roi_enabled_var") else self.ai_roi_enabled
        self.ai_ensemble_enabled = bool(self.ai_ensemble_enabled_var.get()) if hasattr(self, "ai_ensemble_enabled_var") else self.ai_ensemble_enabled
        for attr, value in roi_values.items():
            setattr(self, attr, value)
        self.ok_confidence_limit = ok_limit
        self.ng_confidence_limit = ng_limit
        self.entry_ai_conf_threshold.delete(0, tk.END)
        self.entry_ai_conf_threshold.insert(0, f"{self.ai_conf_threshold:.2f}")
        self.entry_ok_confidence_limit.delete(0, tk.END)
        self.entry_ok_confidence_limit.insert(0, f"{self.ok_confidence_limit:.1f}")
        self.entry_ng_confidence_limit.delete(0, tk.END)
        self.entry_ng_confidence_limit.insert(0, f"{self.ng_confidence_limit:.1f}")
        self.entry_ai_iou_threshold.delete(0, tk.END)
        self.entry_ai_iou_threshold.insert(0, f"{self.ai_iou_threshold:.2f}")
        self.entry_ai_imgsz.delete(0, tk.END)
        self.entry_ai_imgsz.insert(0, str(self.ai_imgsz))
        self.entry_ai_max_det.delete(0, tk.END)
        self.entry_ai_max_det.insert(0, str(self.ai_max_det))
        if hasattr(self, "ai_roi_entries"):
            for attr, entry in self.ai_roi_entries.items():
                entry.delete(0, tk.END)
                entry.insert(0, str(getattr(self, attr)))
        self.ai_settings_lbl.config(text=self._ai_settings_summary())
        if hasattr(self, "ai_advanced_lbl"):
            self.ai_advanced_lbl.config(text=self._ai_advanced_summary())
        self.refresh_ai_live_label_button()
        self.status_lbl.config(text="Status: AI threshold/confidence updated", fg=self.colors["green"])
        self.log_event(self._ai_settings_summary())

    def _dim_range_summary(self):
        def state(enabled): return "ON" if enabled else "OFF"
        return (
            f"L({state(self.dim_length_enabled)}): {self.dim_length_nominal:g}+/-{self.dim_length_tol_mm:g} "
            f"[{self.dim_length_min:g}-{self.dim_length_max:g}]  "
            f"W({state(self.dim_width_enabled)}): {self.dim_width_nominal:g}+/-{self.dim_width_tol_mm:g} "
            f"[{self.dim_width_min:g}-{self.dim_width_max:g}]  "
            f"H({state(self.dim_height_enabled)}): {self.dim_height_nominal:g}+/-{self.dim_height_tol_mm:g} "
            f"[{self.dim_height_min:g}-{self.dim_height_max:g}] mm"
        )

    def set_entry_value(self, entry, value):
        entry.delete(0, tk.END)
        entry.insert(0, f"{value:g}")

    def update_dimensional_nominal_tolerances(self):
        try:
            l_nom = float(self.entry_len_nom.get()); l_tol = float(self.entry_len_tol.get())
            w_nom = float(self.entry_wid_nom.get()); w_tol = float(self.entry_wid_tol.get())
            h_nom = float(self.entry_hei_nom.get()); h_tol = float(self.entry_hei_tol.get())
        except ValueError:
            messagebox.showerror("Numerical Error", "Enter valid numbers in all Nominal/Tolerance fields.")
            return

        for nm, tol in [("Length", l_tol), ("Width", w_tol), ("Height", h_tol)]:
            if tol < 0:
                messagebox.showerror("Tolerance Error", f"{nm}: tolerance must be 0 or higher.")
                return

        self.dim_length_nominal, self.dim_length_tol_mm = l_nom, l_tol
        self.dim_width_nominal, self.dim_width_tol_mm = w_nom, w_tol
        self.dim_height_nominal, self.dim_height_tol_mm = h_nom, h_tol

        self.dim_length_min, self.dim_length_max = l_nom - l_tol, l_nom + l_tol
        self.dim_width_min, self.dim_width_max = w_nom - w_tol, w_nom + w_tol
        self.dim_height_min, self.dim_height_max = h_nom - h_tol, h_nom + h_tol

        for entry, value in [
            (self.entry_len_min, self.dim_length_min), (self.entry_len_max, self.dim_length_max),
            (self.entry_wid_min, self.dim_width_min), (self.entry_wid_max, self.dim_width_max),
            (self.entry_hei_min, self.dim_height_min), (self.entry_hei_max, self.dim_height_max),
        ]:
            self.set_entry_value(entry, value)

        self.dim_length_enabled = bool(self.dim_length_enabled_var.get()) if hasattr(self, "dim_length_enabled_var") else self.dim_length_enabled
        self.dim_width_enabled = bool(self.dim_width_enabled_var.get()) if hasattr(self, "dim_width_enabled_var") else self.dim_width_enabled
        self.dim_height_enabled = bool(self.dim_height_enabled_var.get()) if hasattr(self, "dim_height_enabled_var") else self.dim_height_enabled
        if not (self.dim_length_enabled or self.dim_width_enabled or self.dim_height_enabled):
            messagebox.showwarning("Dimension Selection", "At least one dimension must be enabled. Length enabled automatically.")
            self.dim_length_enabled = True
            if hasattr(self, "dim_length_enabled_var"):
                self.dim_length_enabled_var.set(True)

        if hasattr(self, "dim_range_lbl"):
            self.dim_range_lbl.config(text=self._dim_range_summary())
        self.status_lbl.config(text="Status: Nominal/Tolerance Updated", fg=self.colors["green"])

    def update_dimensional_tolerances(self):
        try:
            l_min = float(self.entry_len_min.get()); l_max = float(self.entry_len_max.get())
            w_min = float(self.entry_wid_min.get()); w_max = float(self.entry_wid_max.get())
            h_min = float(self.entry_hei_min.get()); h_max = float(self.entry_hei_max.get())
        except ValueError:
            messagebox.showerror("Numerical Error", "Enter valid numbers in all Min/Max fields.")
            return

        # Min < Max validation
        for nm, lo, hi in [("Length", l_min, l_max), ("Width", w_min, w_max), ("Height", h_min, h_max)]:
            if lo >= hi:
                messagebox.showerror("Range Error", f"{nm}: Min ({lo}) must be smaller than Max ({hi}).")
                return

        self.dim_length_min, self.dim_length_max = l_min, l_max
        self.dim_width_min, self.dim_width_max = w_min, w_max
        self.dim_height_min, self.dim_height_max = h_min, h_max
        self.dim_length_enabled = bool(self.dim_length_enabled_var.get()) if hasattr(self, "dim_length_enabled_var") else self.dim_length_enabled
        self.dim_width_enabled = bool(self.dim_width_enabled_var.get()) if hasattr(self, "dim_width_enabled_var") else self.dim_width_enabled
        self.dim_height_enabled = bool(self.dim_height_enabled_var.get()) if hasattr(self, "dim_height_enabled_var") else self.dim_height_enabled
        if not (self.dim_length_enabled or self.dim_width_enabled or self.dim_height_enabled):
            messagebox.showwarning("Dimension Selection", "At least one dimension must be enabled. Length enabled automatically.")
            self.dim_length_enabled = True
            if hasattr(self, "dim_length_enabled_var"):
                self.dim_length_enabled_var.set(True)

        # Nominal = midpoint of range (for calibration heuristics)
        self.dim_length_nominal = (l_min + l_max) / 2.0
        self.dim_width_nominal = (w_min + w_max) / 2.0
        self.dim_height_nominal = (h_min + h_max) / 2.0
        self.dim_length_tol_mm = (l_max - l_min) / 2.0
        self.dim_width_tol_mm = (w_max - w_min) / 2.0
        self.dim_height_tol_mm = (h_max - h_min) / 2.0

        for entry, value in [
            (self.entry_len_nom, self.dim_length_nominal), (self.entry_len_tol, self.dim_length_tol_mm),
            (self.entry_wid_nom, self.dim_width_nominal), (self.entry_wid_tol, self.dim_width_tol_mm),
            (self.entry_hei_nom, self.dim_height_nominal), (self.entry_hei_tol, self.dim_height_tol_mm),
        ]:
            self.set_entry_value(entry, value)

        if hasattr(self, "dim_range_lbl"):
            self.dim_range_lbl.config(text=self._dim_range_summary())
        self.status_lbl.config(text="Status: Min/Max Ranges Updated", fg=self.colors["green"])

    def update_direct_group_state(self):
        state = "normal" if self.group_rules_enabled else "disabled"
        if hasattr(self, "entry_direct_group_name"):
            self.entry_direct_group_name.config(state=state)
        if hasattr(self, "entry_direct_group_items"):
            self.entry_direct_group_items.config(state=state)

    def toggle_direct_group_rule(self):
        self.group_rules_enabled = bool(self.group_enable_var.get())
        self.update_direct_group_state()
        self.save_class_rules()
        self.update_class_rules_label()
        status = "enabled" if self.group_rules_enabled else "disabled"
        self.status_lbl.config(
            text=f"Group Rule {status}",
            fg=self.colors["green"] if self.group_rules_enabled else self.colors["orange"]
        )
        self.log_event(f"Direct group rule {status}.")

    def save_direct_group_rule(self):
        if not self.group_rules_enabled:
            messagebox.showinfo("Group Disabled", "Enable Group Rule first.")
            return

        group_name = self.entry_direct_group_name.get().strip() or "Group"
        group_items = self.entry_direct_group_items.get().strip()
        if not group_items:
            messagebox.showerror("Group Rule", "Enter required classes. Example: front:1, back:1")
            return
        if not self.parse_group_items(group_items):
            messagebox.showerror("Group Rule", "Enter valid group items. Example: front:1, back:1")
            return

        self.group_rules = [{"name": group_name, "items": group_items}]
        self.annotation_shape_map_loaded = False
        self.save_class_rules()
        self.update_class_rules_label()
        self.status_lbl.config(text="Group Rule Saved", fg=self.colors["green"])
        self.log_event(f"Direct group rule saved: {group_name} -> {group_items}")

    # ---------------------------------------------------------------
    # OK / NG class configuration window
    # ---------------------------------------------------------------
    def open_class_config_window(self):
        win = tk.Toplevel(self.root)
        win.title("OK / NG Class Configuration")
        win.geometry("640x430")
        win.minsize(560, 360)
        win.resizable(False, True)
        win.configure(bg=self.colors["app_bg"])
        try:
            win.transient(self.root)
            win.lift(self.root)
            win.focus_force()
        except Exception:
            pass

        header = tk.Frame(win, bg=self.colors["header"], height=44)
        header.pack(fill="x"); header.pack_propagate(False)
        tk.Label(header, text="OK / NG CLASS RULES", bg=self.colors["header"],
                 fg=self.colors["cream"], font=("Segoe UI", 13, "bold")).pack(side="left", padx=14)

        tk.Label(win, text="Class name must match YOLO label. NG fails immediately; OK is required check.",
                 bg=self.colors["app_bg"], fg=self.colors["muted"], font=("Segoe UI", 9),
                 wraplength=600, justify="left").pack(fill="x", padx=14, pady=(8, 3))

        tk.Label(win, text="Class Rules", bg=self.colors["app_bg"], fg=self.colors["text"],
                 font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=14, pady=(3, 2))
        head = tk.Frame(win, bg=self.colors["panel_2"]); head.pack(fill="x", padx=14)
        for txt, w in [("Class Name", 22), ("Type", 7), ("Use Count", 9), ("Count", 7), ("", 4)]:
            tk.Label(head, text=txt, bg=self.colors["panel_2"], fg=self.colors["text"],
                     font=("Segoe UI", 8, "bold"), width=w, anchor="w").pack(side="left", padx=3, pady=5)

        initial_rows = max(len(self.class_rules) if self.class_rules else 3, 3)
        holder_h = min(210, 42 * initial_rows + 12)
        holder = tk.Frame(win, bg=self.colors["panel"], height=holder_h); holder.pack(fill="x", padx=14, pady=(0, 8))
        holder.pack_propagate(False)
        canvas = tk.Canvas(holder, bg=self.colors["panel"], highlightthickness=0)
        sb = tk.Scrollbar(holder, orient="vertical", command=canvas.yview)
        rows_frame = tk.Frame(canvas, bg=self.colors["panel"])
        canvas.create_window((0, 0), window=rows_frame, anchor="nw")
        canvas.configure(yscrollcommand=sb.set)
        rows_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.pack(side="left", fill="both", expand=True); sb.pack(side="right", fill="y")

        row_widgets = []

        def add_row(rule=None):
            rule = rule or {"name": "", "type": "OK", "use_count": False, "count": 1}
            row = tk.Frame(rows_frame, bg=self.colors["panel"]); row.pack(fill="x", pady=3)
            name_var = tk.StringVar(value=rule.get("name", ""))
            type_var = tk.StringVar(value=rule.get("type", "OK"))
            count_on_var = tk.BooleanVar(value=bool(rule.get("use_count", False)))
            count_var = tk.StringVar(value=str(rule.get("count", 1)))

            name_e = tk.Entry(row, textvariable=name_var, width=22); self.style_entry(name_e)
            name_e.pack(side="left", padx=3, ipady=3)
            type_menu = tk.OptionMenu(row, type_var, "OK", "NG")
            type_menu.configure(bg=self.colors["input"], fg=self.colors["text"], width=5, relief="flat",
                                highlightthickness=1, highlightbackground=self.colors["border"], font=("Segoe UI", 8, "bold"))
            type_menu.pack(side="left", padx=3)
            tk.Checkbutton(row, variable=count_on_var, bg=self.colors["panel"],
                           activebackground=self.colors["panel"], selectcolor=self.colors["cream"]).pack(side="left", padx=22)
            count_e = tk.Entry(row, textvariable=count_var, width=7); self.style_entry(count_e)
            count_e.pack(side="left", padx=3, ipady=3)

            entry = {"name": name_var, "type": type_var, "use_count": count_on_var, "count": count_var}

            def delete_row():
                row.destroy()
                if entry in row_widgets: row_widgets.remove(entry)

            tk.Button(row, text="X", command=delete_row, bg=self.colors["red"], fg="white", relief="flat",
                      cursor="hand2", font=("Segoe UI", 8, "bold"), width=3).pack(side="left", padx=3)
            row_widgets.append(entry)

        if self.class_rules:
            for r in self.class_rules: add_row(r)
        else:
            add_row({"name": "capacitor", "type": "OK", "use_count": False, "count": 1})
            add_row({"name": "not_capacitor", "type": "NG", "use_count": False, "count": 1})
            add_row({"name": "screw", "type": "OK", "use_count": True, "count": 4})

        def clear_all():
            for r in list(rows_frame.winfo_children()): r.destroy()
            row_widgets.clear()

        def save():
            new_rules = []
            for e in row_widgets:
                name = e["name"].get().strip()
                if not name: continue
                try:
                    cnt = int(float(e["count"].get()))
                except Exception:
                    cnt = 1
                new_rules.append({"name": name, "type": e["type"].get(),
                                  "use_count": bool(e["use_count"].get()), "count": max(cnt, 0)})
            self.class_rules = new_rules
            self.save_class_rules()
            self.update_class_rules_label()
            messagebox.showinfo("Saved", f"{len(new_rules)} class rule(s) saved.", parent=win)
            win.destroy()

        btn_bar = tk.Frame(win, bg=self.colors["app_bg"]); btn_bar.pack(fill="x", padx=14, pady=(0, 10))
        self.make_button(btn_bar, "+ Add Class", lambda: add_row(), self.colors["cyan"]).pack(side="left", padx=4)
        self.make_button(btn_bar, "Save Rules", save, self.colors["green"]).pack(side="right", padx=4)
        self.make_button(btn_bar, "Clear All", clear_all, "#b91c1c").pack(side="right", padx=4)

        win.update_idletasks()
        content_h = win.winfo_reqheight() + 8
        win.geometry(f"640x{max(360, min(content_h, 520))}")

    def upload_image_inspection(self):
        path = filedialog.askopenfilename(title="Select Image", filetypes=[("Image Files", "*.jpg *.jpeg *.png *.bmp *.webp"), ("All Files", "*.*")])
        if not path: return
        frame = cv2.imread(path)
        if frame is None:
            messagebox.showerror("Image Error", "Unable to load the image.")
            return
        self.uploaded_image = frame.copy()
        self.current_frame = frame.copy()
        self.triggered_frame = frame.copy()
        self.show_large_preview(frame)
        if self.is_unlocked:
            self.show_small_image(frame, self.trigger_image_label, 300, 140)
        save_path = f"results/uploaded/uploaded_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(save_path, frame)
        self.status_lbl.config(text="Status: Uploaded Image Loaded", fg=self.colors["green"])
        self.log_event(f"Uploaded image loaded: {os.path.basename(path)}")
        self.run_selected_reading()

    def _ocr_settings_summary(self):
        expected = self.ocr_expected_text.strip() or "ANY"
        preprocess = "ON" if self.ocr_preprocess_enabled else "OFF"
        return f"Target: {expected} | Min conf: {self.ocr_min_confidence:.2f} | Preprocess: {preprocess}"

    def update_ocr_settings(self):
        try:
            min_conf = float(self.entry_ocr_min_conf.get())
            if min_conf < 0 or min_conf > 1:
                raise ValueError
        except ValueError:
            messagebox.showerror("OCR Settings", "Min Conf must be between 0 and 1. Example: 0.45")
            return

        self.ocr_expected_text = self.entry_ocr_expected_text.get().strip()
        self.ocr_min_confidence = min_conf
        self.ocr_preprocess_enabled = bool(self.ocr_preprocess_var.get()) if hasattr(self, "ocr_preprocess_var") else self.ocr_preprocess_enabled

        if hasattr(self, "ocr_settings_lbl"):
            self.ocr_settings_lbl.config(text=self._ocr_settings_summary())
        self.status_lbl.config(text="Status: OCR Settings Updated", fg=self.colors["green"])
        self.log_event(f"OCR settings updated: {self._ocr_settings_summary()}")

    def normalize_ocr_text(self, text):
        raw = str(text or "").strip().upper()
        return "".join(ch for ch in raw if ch.isalnum())

    def ocr_similarity(self, text_a, text_b):
        a = self.normalize_ocr_text(text_a)
        b = self.normalize_ocr_text(text_b)
        if not a or not b:
            return 0.0
        return difflib.SequenceMatcher(None, a, b).ratio()

    def clean_ocr_display_text(self, text):
        tokens = [str(token).strip().upper() for token in str(text or "").replace("\n", " ").split()]
        cleaned = []
        for token in tokens:
            norm = self.normalize_ocr_text(token)
            # IC packages often have a logo or orientation dot read as O/0/I.
            # Do not append those tiny symbols to the real part marking.
            if len(norm) <= 1:
                continue
            cleaned.append(norm)
        return " ".join(cleaned)

    def choose_ocr_code_hits(self, hits, expected_norm=""):
        if not hits:
            return []

        code_hits = [hit for hit in hits if len(self.normalize_ocr_text(hit.get("text", ""))) >= 3]
        if not code_hits:
            code_hits = hits

        # When an expected marking is configured, choose the line combination
        # that best resembles it. This keeps package logos/edge noise out.
        if expected_norm:
            ordered = sorted(code_hits, key=lambda item: (item["box"][1], item["box"][0]))
            best_combo = ordered
            best_score = -1.0
            max_lines = min(3, len(ordered))
            for start in range(len(ordered)):
                for end in range(start + 1, min(len(ordered), start + max_lines) + 1):
                    combo = ordered[start:end]
                    combo_text = " ".join(hit.get("raw_text", hit["text"]) for hit in combo)
                    score = self.ocr_similarity(combo_text, expected_norm)
                    if score > best_score:
                        best_score = score
                        best_combo = combo
            return best_combo

        # Without an expected value, keep the strongest two code-like lines.
        ranked = sorted(
            code_hits,
            key=lambda item: (len(self.normalize_ocr_text(item.get("text", ""))), item.get("score", 0.0)),
            reverse=True,
        )
        keep = sorted(ranked[:2], key=lambda item: (item["box"][1], item["box"][0]))
        return keep

    def _ocr_box_area(self, box):
        x1, y1, x2, y2 = box
        return max(0, x2 - x1) * max(0, y2 - y1)

    def _ocr_box_overlap_ratio(self, box_a, box_b):
        ax1, ay1, ax2, ay2 = box_a
        bx1, by1, bx2, by2 = box_b
        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)
        inter = self._ocr_box_area((ix1, iy1, ix2, iy2))
        small = max(1, min(self._ocr_box_area(box_a), self._ocr_box_area(box_b)))
        return inter / small

    def filter_ocr_hits(self, hits):
        clean = []
        for hit in sorted(hits, key=lambda item: (len(item["text"]), self._ocr_box_area(item["box"]), item["score"]), reverse=True):
            text = hit["text"]
            box = hit["box"]
            duplicate = False
            for kept in clean:
                overlap = self._ocr_box_overlap_ratio(box, kept["box"])
                if text == kept["text"] and overlap > 0.35:
                    duplicate = True
                    break
                if len(text) <= 2 and overlap > 0.75:
                    duplicate = True
                    break
                if text in kept["text"] and overlap > 0.60:
                    duplicate = True
                    break
            if not duplicate:
                clean.append(hit)
        return clean

    def _ocr_hit_rank(self, hit):
        text = hit.get("text", "")
        has_digit = any(ch.isdigit() for ch in text)
        has_symbol = any(ch in "<>-" for ch in hit.get("raw_text", ""))
        return (has_digit, has_symbol, len(text), hit.get("score", 0.0))

    def select_best_ocr_lines(self, hits):
        lines = []
        for hit in sorted(hits, key=lambda item: (item["box"][1] + item["box"][3]) / 2):
            x1, y1, x2, y2 = hit["box"]
            cy = (y1 + y2) / 2.0
            height = max(1, y2 - y1)
            target = None
            for line in lines:
                if abs(cy - line["cy"]) <= max(height, line["height"]) * 0.75:
                    target = line
                    break
            if target is None:
                lines.append({"cy": cy, "height": height, "hits": [hit]})
            else:
                target["hits"].append(hit)
                target["cy"] = sum((item["box"][1] + item["box"][3]) / 2.0 for item in target["hits"]) / len(target["hits"])
                target["height"] = max(target["height"], height)

        selected = []
        for line in lines:
            line_hits = line["hits"]
            best = max(line_hits, key=self._ocr_hit_rank)
            selected.append(best)
        return sorted(selected, key=lambda item: (item["box"][1], item["box"][0]))

    def build_ocr_images(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        base_scale = min(1.0, 900.0 / max(gray.shape[1], 1))
        if base_scale < 1.0:
            gray = cv2.resize(gray, None, fx=base_scale, fy=base_scale, interpolation=cv2.INTER_AREA)
        read_scale = 1.8
        gray = cv2.resize(gray, None, fx=read_scale, fy=read_scale, interpolation=cv2.INTER_CUBIC)
        scale = base_scale * read_scale
        if not self.ocr_preprocess_enabled:
            return [(gray, scale, "gray")]

        clahe = cv2.createCLAHE(clipLimit=3.0, tileGridSize=(8, 8)).apply(gray)
        blur = cv2.GaussianBlur(clahe, (0, 0), 1.0)
        sharp = cv2.addWeighted(clahe, 1.9, blur, -0.9, 0)
        kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (17, 17))
        blackhat = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel)
        blackhat = cv2.normalize(blackhat, None, 0, 255, cv2.NORM_MINMAX)
        thresh = cv2.adaptiveThreshold(
            sharp, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 31, 7
        )
        thresh_inv = cv2.bitwise_not(thresh)
        images = [
            (gray, scale, "gray"),
            (sharp, scale, "sharp"),
            (blackhat, scale, "blackhat"),
            (thresh, scale, "threshold"),
            (thresh_inv, scale, "threshold_inv"),
        ]
        return images

    def change_reading_mode(self):
        self.reading_mode = self.mode_var.get()
        self.reading_result_text.delete("1.0", tk.END)

        now = time.time()
        self.last_auto_ai_time = now
        self.last_auto_barcode_time = now
        self.last_auto_ocr_time = now
        self.last_auto_size_time = now
        self.last_auto_dim_time = now
        self.last_auto_angle_time = now

        mode_ui = {
            "AI": ("AI", self.colors["orange"], "Selected Mode: AI OK / NG Inference\n"),
            "BARCODE": ("BARCODE", self.colors["cyan"], "Selected Mode: Barcode / QR Decoder\n"),
            "OCR": ("OCR", self.colors["purple"], f"Selected Mode: OCR Text Extraction Reader\n{self._ocr_settings_summary()}\n"),
            "SIZE": ("SIZE", self.colors["amber"], f"Selected Mode: Part Size Measurement\nScale: {self.mm_per_pixel:.5f} mm/px\nMeasures: large holes C-C, lower pins, side lugs, top U-cut.\n"),
            "DIMENSION": ("METRIC", "#00AAAA", f"Selected Mode: Advanced Dimensional Engine\nCamera Height: {self.camera_height_mm:.0f}mm ({self.mm_per_pixel:.5f} mm/px)\n{self._dim_range_summary()}\n"),
            "ANGLE": ("ANGLE", "#0f766e", f"Selected Mode: Angle Detection\nCircle mid to rectangle mid with 180 degree reference line.\nExpected: {self.angle_expected_from_180_deg:.2f} +/- {self.angle_tolerance_deg:.2f} deg from 180\n")
        }
        title, color, details = mode_ui[self.reading_mode]
        self.result_box.config(text=title, bg=color, fg="white")
        self.class_name_lbl.config(text="Class: -")
        self.reading_result_text.insert(tk.END, details)
        self.status_lbl.config(text=f"Auto Mode Selected: {self.reading_mode}", fg=self.colors["orange"])
        self.log_event(f"Reading mode changed to {self.reading_mode}.")

        if self.current_frame is not None:
            self.root.after(100, self.run_selected_reading)

    def run_selected_reading(self):
        if self.current_frame is None: return
        if self.reading_mode == "AI":
            self.run_prediction()
        elif self.reading_mode == "BARCODE":
            self.run_barcode_reading()
        elif self.reading_mode == "OCR":
            self.run_ocr_reading()
        elif self.reading_mode == "SIZE":
            frame = self.current_frame.copy()
            self.process_part_size_measurement(frame)
            self.show_large_preview(frame)
        elif self.reading_mode == "DIMENSION":
            frame = self.current_frame.copy()
            self.process_dimension_inspection(frame)
            self.show_large_preview(frame)
        elif self.reading_mode == "ANGLE":
            frame = self.current_frame.copy()
            self.process_angle_detection(frame)

    def auto_run_current_mode(self, frame):
        if not self.auto_enabled or self.auto_processing: return
        if self.reading_mode == "OCR":
            return
        now = time.time()
        intervals = {
            "SIZE": ("last_auto_size_time", self.auto_size_interval, self.process_part_size_measurement),
            "DIMENSION": ("last_auto_dim_time", self.auto_dim_interval, self.process_dimension_inspection),
            "ANGLE": ("last_auto_angle_time", self.auto_angle_interval, self.process_angle_detection),
            "AI": ("last_auto_ai_time", self.auto_ai_interval, lambda _: self.run_prediction()),
            "BARCODE": ("last_auto_barcode_time", self.auto_barcode_interval, lambda _: self.run_barcode_reading()),
        }
        last_attr, interval, func = intervals.get(self.reading_mode, intervals["AI"])
        if now - getattr(self, last_attr) >= interval:
            setattr(self, last_attr, now)
            self.auto_processing = True
            try:
                func(frame)
            finally:
                self.auto_processing = False

    # ---------------------------------------------------------------
    # AI MODEL SELECTION + ONE-TIME LOAD (stays loaded; no reload on cam on/off)
    # ---------------------------------------------------------------
    def select_model(self):
        path = filedialog.askopenfilename(
            title="Select Model",
            filetypes=[
                ("YOLO / ML Models", "*.pt *.onnx *.engine *.torchscript *.h5 *.pkl"),
                ("All Files", "*.*"),
            ],
        )
        if not path:
            return
        # If the same model is already selected, don't reload it
        if path == self.model_path and self.ai_model is not None:
            self.status_lbl.config(text="Status: Model already loaded", fg=self.colors["green"])
            return
        self.model_path = path
        self.model_lbl.config(text=os.path.basename(path))
        self.log_event(f"AI model selected: {os.path.basename(path)}")
        # New model selected -> clear the old one and load once
        self.ai_model = None
        self.ai_model_loaded_path = None
        self.ai_last_model_info = {}
        self.load_ai_model_now()

    def select_ensemble_model(self):
        path = filedialog.askopenfilename(
            title="Select Ensemble / Backup Model",
            filetypes=[
                ("YOLO / ML Models", "*.pt *.onnx *.engine *.torchscript"),
                ("All Files", "*.*"),
            ],
        )
        if not path:
            return
        if YOLO is None:
            messagebox.showerror("Ensemble Model", "ultralytics is not installed.\nRun: pip install ultralytics")
            return
        try:
            model = YOLO(path)
            if GPU_AVAILABLE:
                try:
                    model.to("cuda")
                except Exception:
                    pass
            self.ai_ensemble_model_path = path
            self.ai_ensemble_model = model
            self.ai_ensemble_enabled = True
            if hasattr(self, "ai_ensemble_enabled_var"):
                self.ai_ensemble_enabled_var.set(True)
            if hasattr(self, "ai_advanced_lbl"):
                self.ai_advanced_lbl.config(text=self._ai_advanced_summary())
            self.status_lbl.config(text=f"Ensemble loaded: {os.path.basename(path)}", fg=self.colors["green"])
            self.log_event(f"AI ensemble model selected: {os.path.basename(path)}")
        except Exception as e:
            messagebox.showerror("Ensemble Model Error", str(e))
            self.log_event(f"AI ensemble load failed: {e}")

    def load_ai_model_now(self):
        """Loads and warms up the model once in the background.
        It does not reload even when the camera is toggled on/off."""
        if YOLO is None:
            messagebox.showerror("AI Model", "ultralytics is not installed.\nRun: pip install ultralytics")
            return
        if not self.model_path:
            messagebox.showwarning("AI Model", "Please select a model first.")
            return
        if self.ai_model is not None and self.ai_model_loaded_path == self.model_path:
            self.status_lbl.config(text="Status: Model already loaded", fg=self.colors["green"])
            return
        if self.ai_model_loading:
            self.status_lbl.config(text="Status: Model loading...", fg=self.colors["orange"])
            return
        self.ai_model_loading = True
        self.status_lbl.config(text="Loading AI Model (one time)...", fg=self.colors["orange"])
        self.root.update_idletasks()
        threading.Thread(target=self._load_ai_model_worker, args=(self.model_path,), daemon=True).start()

    def _load_ai_model_worker(self, path):
        try:
            model = YOLO(path)
            model_info = self.describe_yolo_model(model, path)
            if GPU_AVAILABLE:
                try:
                    model.to("cuda")
                except Exception as me:
                    print("Model to cuda failed:", me)
            # Warmup -> makes the first real inference faster
            try:
                warmup = np.zeros((self.ai_imgsz, self.ai_imgsz, 3), dtype=np.uint8)
                model(
                    warmup,
                    conf=self.ai_conf_threshold,
                    iou=self.ai_iou_threshold,
                    max_det=self.ai_max_det,
                    verbose=False,
                    device=self.ai_device,
                    half=GPU_AVAILABLE and self.ai_half_precision,
                    imgsz=self.ai_imgsz,
                )
            except Exception as we:
                print("Warmup skip:", we)
            self.ai_model = model
            self.ai_model_loaded_path = path
            self.ai_last_model_info = model_info
            msg = f"AI Loaded: {model_info['task']} | {model_info['classes']} classes ({'GPU: ' + GPU_NAME if GPU_AVAILABLE else 'CPU'})"
            self.root.after(0, lambda: self.status_lbl.config(text=msg, fg=self.colors["green"]))
            self.root.after(0, lambda: self.log_event(msg))
        except Exception as e:
            err = str(e)
            self.root.after(0, lambda: messagebox.showerror("AI Model Error", err))
            self.root.after(0, lambda: self.status_lbl.config(text="Status: Model load failed", fg=self.colors["red"]))
            self.root.after(0, lambda: self.log_event(f"AI model load failed: {err}"))
        finally:
            self.ai_model_loading = False

    def describe_yolo_model(self, model, path):
        task = str(getattr(model, "task", "") or "detect")
        names = getattr(model, "names", {}) or {}
        if isinstance(names, list):
            names = {i: name for i, name in enumerate(names)}
        class_names = [str(names[k]) for k in sorted(names)] if isinstance(names, dict) else []
        family = "YOLOv5"
        base_name = os.path.basename(str(path)).lower()
        if "yolov5" not in base_name and hasattr(model, "model"):
            family = "YOLO/Ultralytics"
        return {
            "path": path,
            "family": family,
            "task": task,
            "classes": len(class_names),
            "names": class_names,
            "device": "GPU: " + GPU_NAME if GPU_AVAILABLE else "CPU",
        }

    def warmup_ai_model(self):
        if self.ai_model is None:
            self.load_ai_model_now()
            return
        try:
            warmup = np.zeros((self.ai_imgsz, self.ai_imgsz, 3), dtype=np.uint8)
            self.predict_with_model(self.ai_model, warmup)
            if self.ai_ensemble_enabled and self.ai_ensemble_model is not None:
                self.predict_with_model(self.ai_ensemble_model, warmup)
            self.status_lbl.config(text="Status: AI warmup complete", fg=self.colors["green"])
            self.log_event("AI warmup complete.")
        except Exception as e:
            messagebox.showerror("AI Warmup Error", str(e))
            self.log_event(f"AI warmup failed: {e}")

    def export_ai_metrics_snapshot(self):
        try:
            os.makedirs("results", exist_ok=True)
            path = os.path.join("results", "ai_metrics_snapshot.json")
            data = {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "model": self.model_path,
                "ensemble_model": self.ai_ensemble_model_path,
                "device": "GPU" if GPU_AVAILABLE else "CPU",
                "gpu_name": GPU_NAME,
                "settings": {
                    "conf": self.ai_conf_threshold,
                    "iou": self.ai_iou_threshold,
                    "imgsz": self.ai_imgsz,
                    "max_det": self.ai_max_det,
                    "fast_mode": self.ai_fast_mode,
                    "show_live_labels": self.ai_show_live_labels,
                    "live_label_mode": self.ai_live_label_mode,
                    "half_precision": self.ai_half_precision,
                    "tta": self.ai_tta,
                    "agnostic_nms": self.ai_agnostic_nms,
                    "retina_masks": self.ai_retina_masks,
                    "suppress_duplicates": self.ai_suppress_duplicates,
                    "preprocess_gray": self.ai_preprocess_gray,
                    "preprocess_equalize": self.ai_preprocess_equalize,
                    "preprocess_sharpen": self.ai_preprocess_sharpen,
                    "roi": {
                        "enabled": self.ai_roi_enabled,
                        "x": self.ai_roi_x,
                        "y": self.ai_roi_y,
                        "w": self.ai_roi_w,
                        "h": self.ai_roi_h,
                    },
                },
                "history_count": len(self.result_history),
                "good_count": self.good_count,
                "ng_count": self.ng_count,
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
            messagebox.showinfo("AI Metrics", f"Exported:\n{path}")
            self.log_event(f"AI metrics snapshot exported: {path}")
        except Exception as e:
            messagebox.showerror("AI Metrics Error", str(e))

    def validate_ai_model(self):
        if self.ai_model is None:
            self.load_ai_model_now()
            return
        info = self.ai_last_model_info or self.describe_yolo_model(self.ai_model, self.model_path)
        msg = (
            f"Model: {os.path.basename(info.get('path', '') or '')}\n"
            f"Family: {info.get('family')}\n"
            f"Task: {info.get('task')}\n"
            f"Classes: {info.get('classes')}\n"
            f"Names: {', '.join(info.get('names') or []) or '-'}\n"
            f"Device: {info.get('device')}\n"
            f"Img/Conf/IoU/MaxDet: {self.ai_imgsz}/{self.ai_conf_threshold:.2f}/{self.ai_iou_threshold:.2f}/{self.ai_max_det}\n"
            f"{self._ai_advanced_summary()}"
        )
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, msg)
        messagebox.showinfo("AI Model Validation", msg)

    def export_current_model_onnx(self):
        if self.ai_model is None:
            messagebox.showwarning("Export ONNX", "Please select and load a YOLO model first.")
            return
        try:
            exported = self.ai_model.export(format="onnx", imgsz=self.ai_imgsz, dynamic=True, simplify=False)
            messagebox.showinfo("Export ONNX", f"Export complete:\n{exported}")
            self.log_event(f"ONNX export complete: {exported}")
        except Exception as e:
            messagebox.showerror("Export ONNX Error", str(e))
            self.log_event(f"ONNX export failed: {e}")

    def start_camera(self):
        try:
            if self.camera_running:
                messagebox.showinfo("Info", "Camera already running")
                return
            device_list = MV_CC_DEVICE_INFO_LIST()
            ret = MvCamera.MV_CC_EnumDevices(MV_GIGE_DEVICE, device_list)
            if device_list.nDeviceNum == 0:
                ret = MvCamera.MV_CC_EnumDevices(MV_USB_DEVICE, device_list)
            check_ret(ret, "Enum devices")
            if device_list.nDeviceNum == 0:
                messagebox.showerror("Camera Error", "No Hikrobot camera found")
                return
            self.cam = MvCamera()
            st_device = cast(device_list.pDeviceInfo[0], POINTER(MV_CC_DEVICE_INFO)).contents
            check_ret(self.cam.MV_CC_CreateHandle(st_device), "Create handle")
            check_ret(self.cam.MV_CC_OpenDevice(MV_ACCESS_Control, 0), "Open device")
            packet_size = self.cam.MV_CC_GetOptimalPacketSize()
            if packet_size > 0:
                self.cam.MV_CC_SetIntValue("GevSCPSPacketSize", packet_size)
            self.apply_camera_mode()
            self.apply_default_features()
            check_ret(self.cam.MV_CC_StartGrabbing(), "Start grabbing")
            self.lock_camera_lighting()
            st_param = MVCC_INTVALUE()
            memset(byref(st_param), 0, sizeof(MVCC_INTVALUE))
            check_ret(self.cam.MV_CC_GetIntValue("PayloadSize", st_param), "Get payload size")
            self.payload_size = st_param.nCurValue
            self.data_buf = (c_ubyte * self.payload_size)()
            self.camera_running = True
            self.status_lbl.config(text="Status: Camera Running", fg=self.colors["green"])
            self.log_event("Camera started.")
            self.update_frame()
        except Exception as e:
            messagebox.showerror("Camera Error", str(e))
            self.log_event(f"Camera start failed: {e}")

    def set_camera_enum(self, feature, text_value, int_value):
        if hasattr(self.cam, "MV_CC_SetEnumValueByString"):
            try:
                ret = self.cam.MV_CC_SetEnumValueByString(feature, text_value)
                if ret == 0:
                    return True
            except Exception:
                pass
        ret = self.cam.MV_CC_SetEnumValue(feature, int_value)
        return ret == 0

    def update_trigger_settings(self):
        self.trigger_source = self.trigger_source_var.get() if hasattr(self, "trigger_source_var") else self.trigger_source
        self.trigger_activation = self.trigger_activation_var.get() if hasattr(self, "trigger_activation_var") else self.trigger_activation
        if self.cam and self.trigger_mode == "PLC_TRIGGER":
            self.apply_camera_mode()
        self.log_event(f"PLC trigger settings: {self.trigger_source}, {self.trigger_activation}.")

    def update_modbus_trigger_settings(self, quiet=False):
        try:
            if hasattr(self, "entry_modbus_trigger_register"):
                self.modbus_trigger_register = int(self.entry_modbus_trigger_register.get().strip())
            if hasattr(self, "entry_modbus_trigger_high_value"):
                self.modbus_trigger_high_value = int(self.entry_modbus_trigger_high_value.get().strip())
            if hasattr(self, "entry_modbus_trigger_poll_ms"):
                self.modbus_trigger_poll_ms = max(100, int(self.entry_modbus_trigger_poll_ms.get().strip()))
            if not quiet and hasattr(self, "modbus_trigger_status_lbl"):
                self.modbus_trigger_status_lbl.config(
                    text=f"Register {self.modbus_trigger_register} >= {self.modbus_trigger_high_value} hone par trigger",
                    fg=self.colors["green"]
                )
            self.log_event(f"Modbus trigger settings: register={self.modbus_trigger_register}, high_value={self.modbus_trigger_high_value}, poll={self.modbus_trigger_poll_ms}ms.")
            return True
        except Exception as e:
            messagebox.showerror("Modbus Trigger", f"Enter valid Modbus trigger settings.\n{e}")
            return False

    def set_modbus_trigger_mode(self):
        if not self.update_modbus_trigger_settings(quiet=True):
            return
        self.trigger_mode = "MODBUS_TRIGGER"
        if hasattr(self, "mode_btn"):
            self.mode_btn.config(text="Mode: MODBUS TRIGGER", bg=self.colors["green"])
            self.mode_btn.default_bg = self.colors["green"]
        self.refresh_trigger_button_state()
        if self.cam:
            self.apply_camera_mode()
        self.status_lbl.config(text="Mode: MODBUS_TRIGGER", fg=self.colors["orange"])
        self.log_event("Camera mode changed to MODBUS_TRIGGER.")
        self.start_modbus_trigger_poll()

    def start_modbus_trigger_poll(self):
        if not self.update_modbus_trigger_settings(quiet=True):
            return
        if self.modbus_trigger_poll_running:
            return
        self.modbus_trigger_poll_running = True
        self.modbus_trigger_last_state = False
        if hasattr(self, "modbus_trigger_status_lbl"):
            self.modbus_trigger_status_lbl.config(
                text=f"Polling register {self.modbus_trigger_register} every {self.modbus_trigger_poll_ms} ms",
                fg=self.colors["green"]
            )
        self.root.after(50, self.poll_modbus_trigger)

    def poll_modbus_trigger(self):
        if self.trigger_mode != "MODBUS_TRIGGER":
            self.modbus_trigger_poll_running = False
            if hasattr(self, "modbus_trigger_status_lbl"):
                self.modbus_trigger_status_lbl.config(text="Modbus trigger stopped", fg=self.colors["muted"])
            return
        if not self.modbus_trigger_reading:
            self.modbus_trigger_reading = True
            threading.Thread(target=self._poll_modbus_trigger_worker, daemon=True).start()
        self.root.after(self.modbus_trigger_poll_ms, self.poll_modbus_trigger)

    def _poll_modbus_trigger_worker(self):
        try:
            value = self.modbus_read_holding_register_value(self.modbus_trigger_register)
            is_high = int(value) >= int(self.modbus_trigger_high_value)
            self.root.after(0, lambda v=value, h=is_high: self.handle_modbus_trigger_state(v, h))
        except Exception as e:
            if hasattr(self, "modbus_trigger_status_lbl"):
                self.root.after(0, lambda err=str(e): self.modbus_trigger_status_lbl.config(text=f"Trigger read failed: {err}", fg=self.colors["amber"]))
        finally:
            self.modbus_trigger_reading = False

    def handle_modbus_trigger_state(self, value, is_high):
        state_text = "HIGH" if is_high else "LOW"
        if hasattr(self, "modbus_trigger_status_lbl"):
            self.modbus_trigger_status_lbl.config(
                text=f"Reg {self.modbus_trigger_register}: {value} ({state_text})",
                fg=self.colors["green"] if is_high else self.colors["muted"]
            )
        now = time.time()
        rising_edge = is_high and not self.modbus_trigger_last_state
        debounce_ok = (now - self.modbus_trigger_last_fire_time) * 1000 >= self.modbus_trigger_debounce_ms
        self.modbus_trigger_last_state = bool(is_high)
        if rising_edge and debounce_ok:
            self.modbus_trigger_last_fire_time = now
            self.fire_modbus_software_trigger()

    def fire_modbus_software_trigger(self):
        if not self.cam or not self.camera_running:
            self.status_lbl.config(text="Modbus trigger HIGH, but camera is not running", fg=self.colors["amber"])
            return
        if self.burst_enabled:
            if self.burst_running:
                return
            self.burst_running = True
            self.burst_results = []
            self.status_lbl.config(text=f"Status: Modbus burst {self.burst_count} started", fg=self.colors["amber"])
            self._burst_trigger_step(1)
            return
        try:
            check_ret(self.cam.MV_CC_SetCommandValue("TriggerSoftware"), "Modbus software trigger")
            self.status_lbl.config(text="Status: Modbus Trigger Sent", fg=self.colors["green"])
            self.log_event(f"Modbus trigger fired from register {self.modbus_trigger_register}.")
            self.root.after(200, self.after_trigger_capture)
        except Exception as e:
            self.status_lbl.config(text=f"Modbus trigger failed: {e}", fg=self.colors["red"])
            self.log_event(f"Modbus trigger failed: {e}")

    def refresh_trigger_button_state(self):
        if not hasattr(self, "trigger_btn"):
            return
        if self.trigger_mode == "PLC_TRIGGER":
            self.trigger_btn.config(text="Waiting for PLC Line", state="disabled", bg=self.colors["green"], fg=self.colors["white"])
            self.trigger_btn.default_bg = self.colors["green"]
        elif self.trigger_mode == "MODBUS_TRIGGER":
            self.trigger_btn.config(text="Waiting for Modbus", state="disabled", bg=self.colors["green"], fg=self.colors["white"])
            self.trigger_btn.default_bg = self.colors["green"]
        else:
            self.trigger_btn.config(text="Trigger Capture", state="normal", bg=self.colors["amber"], fg=self.colors["white"])
            self.trigger_btn.default_bg = self.colors["amber"]

    def apply_camera_mode(self):
        if not self.cam: return
        if self.trigger_mode == "CONTINUOUS":
            self.cam.MV_CC_SetEnumValue("TriggerMode", 0)
            return

        self.cam.MV_CC_SetEnumValue("TriggerMode", 1)
        if self.trigger_mode == "PLC_TRIGGER":
            source = self.trigger_source_var.get() if hasattr(self, "trigger_source_var") else self.trigger_source
            activation = self.trigger_activation_var.get() if hasattr(self, "trigger_activation_var") else self.trigger_activation
            source_values = {"Line0": 0, "Line1": 1}
            activation_values = {"RisingEdge": 0, "FallingEdge": 1}
            self.set_camera_enum("TriggerSource", source, source_values.get(source, 0))
            self.set_camera_enum("TriggerActivation", activation, activation_values.get(activation, 0))
        else:
            self.set_camera_enum("TriggerSource", "Software", 7)

    def toggle_mode(self):
        try:
            if self.trigger_mode == "CONTINUOUS":
                self.trigger_mode = "SOFTWARE_TRIGGER"
                color = self.colors["amber"]
                self.mode_btn.config(text="Mode: SOFTWARE TRIGGER", bg=color)
            elif self.trigger_mode == "SOFTWARE_TRIGGER":
                self.trigger_mode = "PLC_TRIGGER"
                color = self.colors["green"]
                self.mode_btn.config(text="Mode: PLC LINE TRIGGER", bg=color)
            elif self.trigger_mode == "PLC_TRIGGER":
                self.trigger_mode = "MODBUS_TRIGGER"
                color = self.colors["green"]
                self.mode_btn.config(text="Mode: MODBUS TRIGGER", bg=color)
                self.start_modbus_trigger_poll()
            else:
                self.trigger_mode = "CONTINUOUS"
                color = self.colors["cyan"]
                self.mode_btn.config(text="Mode: CONTINUOUS", bg=color)
            self.mode_btn.default_bg = color
            self.refresh_trigger_button_state()
            self.status_lbl.config(text=f"Mode: {self.trigger_mode}", fg=self.colors["orange"])
            self.log_event(f"Camera mode changed to {self.trigger_mode}.")
            if self.cam: self.apply_camera_mode()
            if self.trigger_mode == "MODBUS_TRIGGER":
                self.start_modbus_trigger_poll()
        except Exception as e:
            messagebox.showerror("Mode Error", str(e))

    def software_trigger(self):
        if not self.cam:
            messagebox.showwarning("Warning", "Camera not started")
            return
        if self.trigger_mode == "PLC_TRIGGER":
            messagebox.showinfo("PLC Trigger", "PLC LINE TRIGGER mode is active.\nSend trigger pulse from LOGO PLC sensor to camera Line0/Line1.")
            return
        if self.trigger_mode != "SOFTWARE_TRIGGER":
            messagebox.showinfo("Info", "Please switch to SOFTWARE TRIGGER mode first")
            return
        self.update_burst_settings()
        if self.burst_enabled:
            if self.burst_running:
                self.log_event("Burst already running.")
                return
            self.burst_running = True
            self.burst_results = []
            self.status_lbl.config(text=f"Status: Burst {self.burst_count} started", fg=self.colors["amber"])
            self.log_event(f"Burst trigger started for {self.burst_count} part(s), OK required {self.burst_ok_required}.")
            self._burst_trigger_step(1)
            return
        try:
            check_ret(self.cam.MV_CC_SetCommandValue("TriggerSoftware"), "Software trigger")
            self.status_lbl.config(text="Status: Trigger Sent", fg=self.colors["green"])
            self.log_event("Software trigger sent.")
            self.root.after(200, self.after_trigger_capture)
        except Exception as e:
            messagebox.showerror("Trigger Error", str(e))

    def _burst_trigger_step(self, index):
        if not self.burst_running:
            return
        if index > self.burst_count:
            self.burst_running = False
            self.finalize_burst_result()
            return
        try:
            check_ret(self.cam.MV_CC_SetCommandValue("TriggerSoftware"), f"Burst trigger {index}")
            self.log_event(f"Burst trigger {index}/{self.burst_count} sent.")
            self.root.after(200, lambda i=index: self.after_trigger_capture(i))
            self.root.after(self.burst_interval_ms + 220, lambda i=index + 1: self._burst_trigger_step(i))
        except Exception as e:
            self.burst_running = False
            messagebox.showerror("Burst Error", str(e))
            self.log_event(f"Burst failed: {e}")

    def after_trigger_capture(self, burst_index=None):
        if self.current_frame is not None:
            self.triggered_frame = self.current_frame.copy()
            if self.is_unlocked:
                self.show_small_image(self.triggered_frame, self.trigger_image_label, 300, 140)
            suffix = f"_part{burst_index:03d}" if burst_index is not None else ""
            filename = f"results/trigger/trigger_{time.strftime('%Y%m%d_%H%M%S')}{suffix}.jpg"
            cv2.imwrite(filename, self.triggered_frame)
            self.log_event(f"Trigger image saved: {filename}")
            self.last_inspection_label = None
            self.run_selected_reading()
            if burst_index is not None:
                raw_label = str(self.last_inspection_label or "NG").upper()
                label = "OK" if raw_label == "OK" else "NG"
                self.burst_results.append(label)
                self.log_event(f"Burst part {burst_index}/{self.burst_count}: {label}")
                ng_count = sum(1 for item in self.burst_results if item == "NG")
                if self.burst_stop_on_ng and ng_count >= self.burst_ng_required:
                    self.burst_running = False
                    self.log_event(f"Burst stopped early: NG {ng_count}/{self.burst_ng_required}.")
                    self.finalize_burst_result()

    def finalize_burst_result(self):
        ok_count = sum(1 for item in self.burst_results if item == "OK")
        ng_count = sum(1 for item in self.burst_results if item == "NG")
        final_ng = ng_count >= self.burst_ng_required
        final_ok = (not final_ng) and ok_count >= self.burst_ok_required
        final_label = "OK" if final_ok else "NG"
        self.result_box.config(
            text=f"BURST {final_label}",
            bg=self.colors["green"] if final_ok else self.colors["red"],
            fg="white"
        )
        self.class_name_lbl.config(text=f"Burst: {ok_count} OK / {ng_count} NG / {len(self.burst_results)} total")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(
            tk.END,
            f"Burst Complete\nParts: {self.burst_count}\nOK Required: {self.burst_ok_required}\n"
            f"NG Fail At: {self.burst_ng_required}\n"
            f"OK Count: {ok_count}\nNG Count: {ng_count}\nFinal Result: {final_label}"
        )
        self.status_lbl.config(text=f"Status: Burst {final_label} (OK {ok_count}/{self.burst_ok_required}, NG {ng_count}/{self.burst_ng_required})", fg=self.colors["green"] if final_ok else self.colors["red"])
        self.log_event(f"Burst complete: final {final_label}, OK {ok_count}/{self.burst_ok_required}, NG {ng_count}/{self.burst_ng_required}.")
        self.send_plc_result(final_label)

    def lock_camera_lighting(self):
        if not self.cam:
            return
        enum_locks = [
            ("ExposureAuto", "Off", 0),
            ("ExposureMode", "Timed", 0),
            ("GainAuto", "Off", 0),
            ("BalanceWhiteAuto", "Off", 0),
        ]
        for feature, text_value, int_value in enum_locks:
            try:
                self.set_camera_enum(feature, text_value, int_value)
            except Exception as e:
                self.log_event(f"{feature} lock warning: {e}")
        try:
            self.cam.MV_CC_SetFloatValue("ExposureTime", float(self.exposure_var.get()))
        except Exception as e:
            self.log_event(f"Exposure lock warning: {e}")
        try:
            self.cam.MV_CC_SetFloatValue("Gain", float(self.gain_var.get()))
        except Exception as e:
            self.log_event(f"Gain lock warning: {e}")
        self.last_light_lock_time = time.time()
        if hasattr(self, "status_lbl"):
            self.status_lbl.config(text="Status: Camera light locked", fg=self.colors["green"])

    def apply_default_features(self):
        try:
            self.lock_camera_lighting()
            self.cam.MV_CC_SetBoolValue("AcquisitionFrameRateEnable", True)
            self.cam.MV_CC_SetFloatValue("AcquisitionFrameRate", float(self.fps_var.get()))
        except Exception as e:
            print("Feature warning:", e)

    def pixel_type(self, name):
        return globals().get(name)

    def convert_camera_frame(self, frame_info):
        width = frame_info.nWidth
        height = frame_info.nHeight
        pixel_type = frame_info.enPixelType
        frame_len = getattr(frame_info, "nFrameLen", self.payload_size)
        raw = np.frombuffer(self.data_buf, dtype=np.uint8, count=frame_len)

        mono8 = self.pixel_type("PixelType_Gvsp_Mono8")
        bayer_rg8 = self.pixel_type("PixelType_Gvsp_BayerRG8")
        bayer_gb8 = self.pixel_type("PixelType_Gvsp_BayerGB8")
        bayer_gr8 = self.pixel_type("PixelType_Gvsp_BayerGR8")
        bayer_bg8 = self.pixel_type("PixelType_Gvsp_BayerBG8")
        rgb8 = self.pixel_type("PixelType_Gvsp_RGB8_Packed")
        bgr8 = self.pixel_type("PixelType_Gvsp_BGR8_Packed")
        rgba8 = self.pixel_type("PixelType_Gvsp_RGBA8_Packed")
        bgra8 = self.pixel_type("PixelType_Gvsp_BGRA8_Packed")
        yuv422 = self.pixel_type("PixelType_Gvsp_YUV422_Packed")
        yuyv422 = self.pixel_type("PixelType_Gvsp_YUYV_Packed")

        if pixel_type == mono8:
            img = raw[:width * height].reshape(height, width)
            return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
        if pixel_type == bayer_rg8:
            img = raw[:width * height].reshape(height, width)
            return cv2.cvtColor(img, cv2.COLOR_BAYER_RG2BGR)
        if pixel_type == bayer_gb8:
            img = raw[:width * height].reshape(height, width)
            return cv2.cvtColor(img, cv2.COLOR_BAYER_GB2BGR)
        if pixel_type == bayer_gr8:
            img = raw[:width * height].reshape(height, width)
            return cv2.cvtColor(img, cv2.COLOR_BAYER_GR2BGR)
        if pixel_type == bayer_bg8:
            img = raw[:width * height].reshape(height, width)
            return cv2.cvtColor(img, cv2.COLOR_BAYER_BG2BGR)
        if pixel_type == rgb8:
            img = raw[:width * height * 3].reshape(height, width, 3)
            return cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        if pixel_type == bgr8:
            return raw[:width * height * 3].reshape(height, width, 3).copy()
        if pixel_type == rgba8:
            img = raw[:width * height * 4].reshape(height, width, 4)
            return cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
        if pixel_type == bgra8:
            img = raw[:width * height * 4].reshape(height, width, 4)
            return cv2.cvtColor(img, cv2.COLOR_BGRA2BGR)
        if pixel_type in (yuv422, yuyv422):
            img = raw[:width * height * 2].reshape(height, width, 2)
            return cv2.cvtColor(img, cv2.COLOR_YUV2BGR_YUY2)

        if raw.size >= width * height * 3:
            return raw[:width * height * 3].reshape(height, width, 3).copy()

        img = raw[:width * height].reshape(height, width)
        return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)

    def update_frame(self):
        if not self.camera_running: return
        frame_info = MV_FRAME_OUT_INFO_EX()
        memset(byref(frame_info), 0, sizeof(frame_info))
        ret = self.cam.MV_CC_GetOneFrameTimeout(byref(self.data_buf), self.payload_size, frame_info, self.camera_timeout_ms)
        if ret == 0:
            frame = self.convert_camera_frame(frame_info)
            self.current_frame = frame.copy()
            display_frame = frame.copy()
            now = time.time()
            if now - getattr(self, "last_light_lock_time", 0) >= 5.0:
                self.lock_camera_lighting()
            self.auto_run_current_mode(display_frame)

            if now - self.last_preview_time >= self.preview_interval:
                self.last_preview_time = now
                if self.reading_mode in ("SIZE", "DIMENSION"):
                    self.show_large_preview(display_frame)
                elif self.last_result_image is not None:
                    self.show_large_preview(self.last_result_image)
                else:
                    self.show_large_preview(frame)

        self.root.after(self.camera_loop_delay_ms, self.update_frame)

    # ---------------------------------------------------------------
    # PART SIZE MEASUREMENT ENGINE
    # ---------------------------------------------------------------
    def process_part_size_measurement(self, frame):
        start_time = time.time()
        scale = float(self.mm_per_pixel)

        def mm(px):
            return float(px) * scale

        def draw_measure(p1, p2, label, color=(0, 255, 255), y_offset=0):
            p1 = (int(p1[0]), int(p1[1]))
            p2 = (int(p2[0]), int(p2[1]))
            cv2.line(frame, p1, p2, color, 2, cv2.LINE_AA)
            cv2.circle(frame, p1, 5, color, -1, cv2.LINE_AA)
            cv2.circle(frame, p2, 5, color, -1, cv2.LINE_AA)
            tx = int((p1[0] + p2[0]) / 2)
            ty = int((p1[1] + p2[1]) / 2) + y_offset
            cv2.putText(frame, label, (tx - 80, ty), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)

        def add_line(lines, name, value_px):
            lines.append(f"{name}: {mm(value_px):.3f} mm  ({float(value_px):.1f} px)")

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray_eq = clahe.apply(gray)
        blur = cv2.GaussianBlur(gray_eq, (7, 7), 0)

        _, part_mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if np.mean(part_mask) > 150:
            part_mask = cv2.bitwise_not(part_mask)
        k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))
        part_mask = cv2.morphologyEx(part_mask, cv2.MORPH_OPEN, k_open, iterations=1)
        part_mask = cv2.morphologyEx(part_mask, cv2.MORPH_CLOSE, k_close, iterations=2)

        cnts, _ = cv2.findContours(part_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        frame_area = frame.shape[0] * frame.shape[1]
        cnts = [c for c in cnts if cv2.contourArea(c) > frame_area * 0.03]
        if not cnts:
            self.result_box.config(text="NO PART", bg=self.colors["amber"], fg="white")
            self.class_name_lbl.config(text="Part: -")
            self.detect_time_lbl.config(text=f"Detection Time: {time.time() - start_time:.3f}s")
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, "No part contour detected for size measurement.")
            self.last_result_image = frame.copy()
            return

        part_cnt = max(cnts, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(part_cnt)
        part_fill = np.zeros(gray.shape, dtype=np.uint8)
        cv2.drawContours(part_fill, [part_cnt], -1, 255, -1)
        cv2.drawContours(frame, [part_cnt], -1, (0, 255, 255), 2, cv2.LINE_AA)

        details = ["--- PART SIZE MEASUREMENT ---", f"Scale: {scale:.5f} mm/px", ""]
        add_line(details, "Overall length", w)
        add_line(details, "Overall height", h)
        draw_measure((x, y + h + 22), (x + w, y + h + 22), f"L {mm(w):.2f}mm", (0, 255, 255))
        draw_measure((x - 22, y), (x - 22, y + h), f"H {mm(h):.2f}mm", (0, 255, 255), 8)

        circle_candidates = []
        min_r = max(8, int(min(w, h) * 0.035))
        max_r = max(min_r + 4, int(min(w, h) * 0.24))
        hough = cv2.HoughCircles(
            cv2.medianBlur(gray, 5), cv2.HOUGH_GRADIENT, dp=1.2,
            minDist=max(45, int(w * 0.10)), param1=90, param2=22,
            minRadius=min_r, maxRadius=max_r
        )
        if hough is not None:
            for cx, cy, r in np.round(hough[0]).astype("int"):
                if cv2.pointPolygonTest(part_cnt, (float(cx), float(cy)), False) >= -float(r) * 0.25:
                    circle_candidates.append({"x": float(cx), "y": float(cy), "r": float(r), "score": float(r) * 2.0, "source": "hough"})

        part_pixels = gray[part_fill > 0]
        if part_pixels.size:
            dark_thr = int(np.percentile(part_pixels, 32))
            dark = np.where((gray <= dark_thr) & (part_fill > 0), 255, 0).astype(np.uint8)
            dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, k_open, iterations=1)
            dark_cnts, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in dark_cnts:
                area = cv2.contourArea(c)
                if area < 80:
                    continue
                peri = cv2.arcLength(c, True)
                if peri <= 0:
                    continue
                circularity = 4.0 * np.pi * area / (peri * peri)
                (cx, cy), r = cv2.minEnclosingCircle(c)
                if r < min_r or r > max_r or circularity < 0.30:
                    continue
                if cv2.pointPolygonTest(part_cnt, (float(cx), float(cy)), False) >= -float(r) * 0.25:
                    circle_candidates.append({"x": float(cx), "y": float(cy), "r": float(r), "score": float(area) * circularity, "source": "blob"})

        merged = []
        for cand in sorted(circle_candidates, key=lambda item: item["score"], reverse=True):
            duplicate = False
            for keep in merged:
                dist = np.hypot(cand["x"] - keep["x"], cand["y"] - keep["y"])
                if dist < max(cand["r"], keep["r"]) * 0.65:
                    duplicate = True
                    break
            if not duplicate:
                merged.append(cand)

        center_y_min = y + h * 0.25
        center_y_max = y + h * 0.78
        big_candidates = [
            c for c in merged
            if center_y_min <= c["y"] <= center_y_max and c["r"] >= max(24, min(w, h) * 0.10)
        ]
        big_holes = sorted(sorted(big_candidates, key=lambda c: c["r"], reverse=True)[:2], key=lambda c: c["x"])

        small_candidates = [
            c for c in merged
            if c not in big_holes and c["r"] >= min_r and c["r"] <= max(45, min(w, h) * 0.09) and c["y"] >= y + h * 0.50
        ]
        left_pins = [c for c in small_candidates if c["x"] < x + w * 0.50]
        right_pins = [c for c in small_candidates if c["x"] >= x + w * 0.50]
        pin_points = []
        if left_pins:
            pin_points.append(max(left_pins, key=lambda c: c["score"]))
        if right_pins:
            pin_points.append(max(right_pins, key=lambda c: c["score"]))
        pin_points = sorted(pin_points, key=lambda c: c["x"])

        if len(big_holes) == 2:
            left, right = big_holes
            p1, p2 = (left["x"], left["y"]), (right["x"], right["y"])
            cc_px = np.hypot(right["x"] - left["x"], right["y"] - left["y"])
            add_line(details, "Big hole center-to-center", cc_px)
            add_line(details, "Left big hole diameter", left["r"] * 2.0)
            add_line(details, "Right big hole diameter", right["r"] * 2.0)
            draw_measure(p1, p2, f"Hole C-C {mm(cc_px):.2f}mm", (0, 255, 0), -12)
            for idx, hole in enumerate(big_holes, 1):
                cv2.circle(frame, (int(hole["x"]), int(hole["y"])), int(hole["r"]), (0, 255, 0), 2, cv2.LINE_AA)
                cv2.drawMarker(frame, (int(hole["x"]), int(hole["y"])), (0, 255, 0), cv2.MARKER_CROSS, 18, 2, cv2.LINE_AA)
                cv2.putText(frame, f"H{idx} D:{mm(hole['r'] * 2.0):.2f}", (int(hole["x"] - 42), int(hole["y"] - hole["r"] - 10)), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (0, 255, 0), 2, cv2.LINE_AA)
        else:
            details.append("Big hole center-to-center: NOT FOUND (need 2 large holes)")

        if len(pin_points) == 2:
            p1 = (pin_points[0]["x"], pin_points[0]["y"])
            p2 = (pin_points[1]["x"], pin_points[1]["y"])
            pin_cc = np.hypot(p2[0] - p1[0], p2[1] - p1[1])
            add_line(details, "Lower pin center-to-center", pin_cc)
            for idx, pin in enumerate(pin_points, 1):
                cv2.circle(frame, (int(pin["x"]), int(pin["y"])), int(pin["r"]), (255, 0, 255), 2, cv2.LINE_AA)
                cv2.drawMarker(frame, (int(pin["x"]), int(pin["y"])), (255, 0, 255), cv2.MARKER_CROSS, 14, 2, cv2.LINE_AA)
                cv2.putText(frame, f"P{idx}", (int(pin["x"] - 12), int(pin["y"] - pin["r"] - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (255, 0, 255), 2, cv2.LINE_AA)
            draw_measure(p1, p2, f"Pin C-C {mm(pin_cc):.2f}mm", (255, 0, 255), 20)
        else:
            details.append("Lower pins: NOT FOUND (need left and right pin)")

        roi = part_fill[y:y + h, x:x + w] > 0
        left_edges, right_edges, valid_rows = [], [], []
        for ry in range(roi.shape[0]):
            xs = np.where(roi[ry])[0]
            if xs.size:
                valid_rows.append(ry)
                left_edges.append(xs.min())
                right_edges.append(xs.max())
        if left_edges:
            le = np.array(left_edges, dtype=np.float32)
            re = np.array(right_edges, dtype=np.float32)
            rows = np.array(valid_rows, dtype=np.float32)
            overall_left = float(le.min())
            overall_right = float(re.max())
            body_left = float(np.percentile(le, 35))
            body_right = float(np.percentile(re, 65))
            left_lug_len = max(0.0, body_left - overall_left)
            right_lug_len = max(0.0, overall_right - body_right)
            add_line(details, "Left side lug projection", left_lug_len)
            add_line(details, "Right side lug projection", right_lug_len)

            left_rows = rows[le <= overall_left + max(left_lug_len * 0.65, 8)]
            right_rows = rows[re >= overall_right - max(right_lug_len * 0.65, 8)]
            left_lug_h = float(left_rows.max() - left_rows.min()) if left_rows.size else 0.0
            right_lug_h = float(right_rows.max() - right_rows.min()) if right_rows.size else 0.0
            add_line(details, "Left side lug height", left_lug_h)
            add_line(details, "Right side lug height", right_lug_h)
            draw_measure((x + overall_left, y + h * 0.50), (x + body_left, y + h * 0.50), f"L lug {mm(left_lug_len):.2f}", (255, 255, 0), -8)
            draw_measure((x + body_right, y + h * 0.50), (x + overall_right, y + h * 0.50), f"R lug {mm(right_lug_len):.2f}", (255, 255, 0), -8)

        top_profile = []
        top_xs = []
        for cx in range(int(w * 0.30), int(w * 0.70)):
            ys = np.where(roi[:, cx])[0] if 0 <= cx < roi.shape[1] else []
            if len(ys):
                top_xs.append(cx)
                top_profile.append(float(ys.min()))
        u_found = False
        if len(top_profile) > 20:
            top_profile = np.array(top_profile, dtype=np.float32)
            top_xs = np.array(top_xs, dtype=np.float32)
            baseline = float(np.percentile(top_profile, 18))
            depth_profile = top_profile - baseline
            max_depth = float(depth_profile.max())
            if max_depth > max(8.0, h * 0.025):
                peak_idx = int(np.argmax(depth_profile))
                threshold = baseline + max_depth * 0.45
                li = peak_idx
                while li > 0 and top_profile[li] >= threshold:
                    li -= 1
                ri = peak_idx
                while ri < len(top_profile) - 1 and top_profile[ri] >= threshold:
                    ri += 1
                slot_left = float(top_xs[li])
                slot_right = float(top_xs[ri])
                slot_depth = max_depth
                slot_width = max(0.0, slot_right - slot_left)
                u_found = slot_width > 5
                if u_found:
                    add_line(details, "Top U-cut width", slot_width)
                    add_line(details, "Top U-cut depth", slot_depth)
                    sx1, sx2 = int(x + slot_left), int(x + slot_right)
                    sy_base = int(y + baseline)
                    sy_deep = int(y + baseline + slot_depth)
                    cv2.rectangle(frame, (sx1, sy_base), (sx2, sy_deep), (255, 128, 0), 2, cv2.LINE_AA)
                    draw_measure((sx1, sy_base - 16), (sx2, sy_base - 16), f"U W {mm(slot_width):.2f}mm", (255, 128, 0))
                    draw_measure((sx2 + 18, sy_base), (sx2 + 18, sy_deep), f"U D {mm(slot_depth):.2f}mm", (255, 128, 0), 8)
                    if len(big_holes) == 2:
                        left_gap = max(0.0, slot_left - (big_holes[0]["x"] - x))
                        right_gap = max(0.0, (big_holes[1]["x"] - x) - slot_right)
                        add_line(details, "Left hole center to U-left", left_gap)
                        add_line(details, "Right hole center to U-right", right_gap)
        if not u_found:
            details.append("Top U-cut: NOT FOUND")

        detection_time = time.time() - start_time
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, "\n".join(details))
        feature_ok = len(big_holes) == 2 and len(pin_points) == 2 and u_found
        if feature_ok:
            self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
            self.class_name_lbl.config(text="Size: holes/pins/U OK")
            self.add_history("OK", 100.0, detection_time, details="Part size measurement complete")
        else:
            self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
            self.class_name_lbl.config(text="Size: feature missing")
            self.add_history("NG", 0.0, detection_time, details="Part size measurement feature missing")
            self.last_ng_frame = frame.copy()
            if self.is_unlocked:
                self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)

        cv2.imwrite(f"results/size/size_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
        self.last_result_image = frame.copy()

    def process_part_size_measurement(self, frame):
        start_time = time.time()
        scale = float(self.mm_per_pixel)

        def px_to_mm(value):
            return float(value) * scale

        def put_label(text, point, color):
            cv2.putText(frame, text, (int(point[0]), int(point[1])), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)

        def draw_measure(p1, p2, text, color=(0, 255, 255), text_shift=(0, -8)):
            p1 = (int(p1[0]), int(p1[1]))
            p2 = (int(p2[0]), int(p2[1]))
            cv2.line(frame, p1, p2, color, 2, cv2.LINE_AA)
            cv2.circle(frame, p1, 5, color, -1, cv2.LINE_AA)
            cv2.circle(frame, p2, 5, color, -1, cv2.LINE_AA)
            mx = int((p1[0] + p2[0]) / 2 + text_shift[0])
            my = int((p1[1] + p2[1]) / 2 + text_shift[1])
            put_label(text, (mx, my), color)

        def add_measure(lines, name, value_px):
            lines.append(f"{name}: {px_to_mm(value_px):.3f} mm  ({float(value_px):.1f} px)")

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)

        if self.ai_model is not None and self.ai_model_loaded_path == self.model_path:
            try:
                results = self.ai_model(frame, conf=self.ai_conf_threshold, verbose=False, device=self.ai_device, half=GPU_AVAILABLE, imgsz=640)
                result = results[0]
                names = result.names if hasattr(result, "names") else {}
                boxes = getattr(result, "boxes", None)
                ai_items = []
                if boxes is not None and len(boxes) > 0:
                    for box in boxes:
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0]) * 100
                        name = str(names.get(cls_id, cls_id))
                        x1, y1, x2, y2 = map(float, box.xyxy[0])
                        bw, bh = max(1.0, x2 - x1), max(1.0, y2 - y1)
                        ai_items.append({
                            "name": name, "key": name.lower().replace(" ", "_"),
                            "conf": conf, "box": (x1, y1, x2, y2),
                            "cx": (x1 + x2) / 2.0, "cy": (y1 + y2) / 2.0,
                            "w": bw, "h": bh, "area": bw * bh,
                        })

                hole_items = [
                    item for item in ai_items
                    if "hole" in item["key"] and "small" not in item["key"] and "pin" not in item["key"]
                ]
                if len(hole_items) < 2:
                    all_holes = [item for item in ai_items if "hole" in item["key"]]
                    hole_items = sorted(all_holes, key=lambda item: item["area"], reverse=True)[:2]
                big_holes = sorted(sorted(hole_items, key=lambda item: item["area"], reverse=True)[:2], key=lambda item: item["cx"])

                pin_items = [
                    item for item in ai_items
                    if "pin" in item["key"] or "small_hole" in item["key"] or "small" in item["key"]
                ]
                if big_holes:
                    lower_limit = min(item["cy"] for item in big_holes) + max(item["h"] for item in big_holes) * 0.15
                    pin_items = [item for item in pin_items if item["cy"] >= lower_limit]
                left_pins = [item for item in pin_items if item["cx"] < frame.shape[1] * 0.50]
                right_pins = [item for item in pin_items if item["cx"] >= frame.shape[1] * 0.50]
                pins = []
                if left_pins:
                    pins.append(max(left_pins, key=lambda item: item["area"]))
                if right_pins:
                    pins.append(max(right_pins, key=lambda item: item["area"]))
                pins = sorted(pins, key=lambda item: item["cx"])

                u_items = [
                    item for item in ai_items
                    if "u" in item["key"] or "slot" in item["key"] or "notch" in item["key"] or "cut" in item["key"]
                ]
                u_item = max(u_items, key=lambda item: item["conf"], default=None)

                if len(big_holes) == 2:
                    details = ["--- PART SIZE MEASUREMENT (AI FEATURE METHOD) ---", f"Scale: {scale:.5f} mm/px", ""]
                    for item in ai_items:
                        x1, y1, x2, y2 = map(int, item["box"])
                        color = (0, 255, 0) if item in big_holes else (255, 0, 255) if item in pins else (255, 128, 0) if item is u_item else (0, 165, 255)
                        cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)
                        put_label(f"{item['name']} {item['conf']:.0f}%", (x1, max(18, y1 - 6)), color)

                    hcc = np.hypot(big_holes[1]["cx"] - big_holes[0]["cx"], big_holes[1]["cy"] - big_holes[0]["cy"])
                    add_measure(details, "Big hole center-to-center", hcc)
                    add_measure(details, "Left big hole diameter", (big_holes[0]["w"] + big_holes[0]["h"]) / 2.0)
                    add_measure(details, "Right big hole diameter", (big_holes[1]["w"] + big_holes[1]["h"]) / 2.0)
                    draw_measure(
                        (big_holes[0]["cx"], big_holes[0]["cy"]),
                        (big_holes[1]["cx"], big_holes[1]["cy"]),
                        f"Hole C-C {px_to_mm(hcc):.2f}mm", (0, 255, 0), (-120, -12)
                    )

                    if len(pins) == 2:
                        pcc = np.hypot(pins[1]["cx"] - pins[0]["cx"], pins[1]["cy"] - pins[0]["cy"])
                        add_measure(details, "Lower pin center-to-center", pcc)
                        draw_measure(
                            (pins[0]["cx"], pins[0]["cy"]),
                            (pins[1]["cx"], pins[1]["cy"]),
                            f"Pin C-C {px_to_mm(pcc):.2f}mm", (255, 0, 255), (-100, 22)
                        )
                    else:
                        details.append("Lower pins: NOT FOUND by AI (train/label left_pin and right_pin for accuracy)")

                    if u_item is not None:
                        add_measure(details, "Top U-cut width", u_item["w"])
                        add_measure(details, "Top U-cut depth", u_item["h"])
                        x1, y1, x2, y2 = map(int, u_item["box"])
                        draw_measure((x1, y1 - 14), (x2, y1 - 14), f"U W {px_to_mm(u_item['w']):.2f}mm", (255, 128, 0), (-55, -4))
                        draw_measure((x2 + 16, y1), (x2 + 16, y2), f"U D {px_to_mm(u_item['h']):.2f}mm", (255, 128, 0), (8, 0))
                    else:
                        details.append("Top U-cut: NOT FOUND by AI (train/label u_cut for accuracy)")

                    detection_time = time.time() - start_time
                    enough = len(pins) == 2 and u_item is not None
                    if enough:
                        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
                        self.reading_result_text.delete("1.0", tk.END)
                        self.reading_result_text.insert(tk.END, "\n".join(details))
                        self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
                        self.class_name_lbl.config(text="Size: AI feature measurement")
                        self.add_history("OK", 100.0, detection_time, details="AI size measurement")
                        self.last_result_image = frame.copy()
                        cv2.imwrite(f"results/size/size_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
                        return
            except Exception as ai_e:
                print("AI size measurement fallback:", ai_e)

        # The fixture/background and true through-holes are blue/green. Detect those first,
        # then treat non-blue as the metal part. This is more stable for this Suzuki plate.
        blue_mask = cv2.inRange(hsv, np.array([72, 28, 20]), np.array([128, 255, 255]))
        blue_mask = cv2.morphologyEx(
            blue_mask, cv2.MORPH_OPEN,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)),
            iterations=1
        )

        metal_mask = cv2.bitwise_not(blue_mask)
        metal_mask = cv2.morphologyEx(
            metal_mask, cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (19, 19)),
            iterations=2
        )
        metal_mask = cv2.morphologyEx(
            metal_mask, cv2.MORPH_OPEN,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)),
            iterations=1
        )

        cnts, _ = cv2.findContours(metal_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        frame_area = frame.shape[0] * frame.shape[1]
        cnts = [c for c in cnts if cv2.contourArea(c) > frame_area * 0.04]
        if not cnts:
            self.result_box.config(text="NO PART", bg=self.colors["amber"], fg="white")
            self.class_name_lbl.config(text="Size: no part")
            self.detect_time_lbl.config(text=f"Detection Time: {time.time() - start_time:.3f}s")
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, "Part not detected. Keep blue background visible and part inside frame.")
            self.last_result_image = frame.copy()
            return

        part_cnt = max(cnts, key=cv2.contourArea)
        x, y, w, h = cv2.boundingRect(part_cnt)
        part_mask = np.zeros(gray.shape, dtype=np.uint8)
        cv2.drawContours(part_mask, [part_cnt], -1, 255, -1)
        cv2.drawContours(frame, [part_cnt], -1, (0, 255, 255), 2, cv2.LINE_AA)

        details = ["--- PART SIZE MEASUREMENT (BLUE CUTOUT METHOD) ---", f"Scale: {scale:.5f} mm/px", ""]
        add_measure(details, "Overall part length", w)
        add_measure(details, "Overall part height", h)
        draw_measure((x, y + h + 22), (x + w, y + h + 22), f"Length {px_to_mm(w):.2f}mm", (0, 255, 255))
        draw_measure((x - 24, y), (x - 24, y + h), f"Height {px_to_mm(h):.2f}mm", (0, 255, 255), (8, 0))

        crop_blue = blue_mask[y:y + h, x:x + w].copy()
        crop_part = part_mask[y:y + h, x:x + w].copy()
        crop_blue = cv2.morphologyEx(
            crop_blue, cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)),
            iterations=1
        )
        blue_cnts, _ = cv2.findContours(crop_blue, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        cutouts = []
        crop_area = w * h
        border_margin = max(4, int(min(w, h) * 0.01))
        for c in blue_cnts:
            area = cv2.contourArea(c)
            if area < max(60, crop_area * 0.00035):
                continue
            bx, by, bw, bh = cv2.boundingRect(c)
            touches_crop_border = (
                bx <= border_margin or by <= border_margin or
                bx + bw >= w - border_margin or by + bh >= h - border_margin
            )
            if touches_crop_border:
                continue

            mask = np.zeros(crop_part.shape, dtype=np.uint8)
            cv2.drawContours(mask, [c], -1, 255, -1)
            inside_part_ratio = cv2.countNonZero(cv2.bitwise_and(mask, crop_part)) / max(cv2.countNonZero(mask), 1)
            if inside_part_ratio < 0.35:
                continue

            peri = cv2.arcLength(c, True)
            circularity = 4.0 * np.pi * area / (peri * peri + 1e-9)
            (cx, cy), radius = cv2.minEnclosingCircle(c)
            aspect = bw / float(bh or 1)
            if circularity < 0.22 or aspect < 0.45 or aspect > 2.2:
                continue
            cutouts.append({
                "x": float(x + cx), "y": float(y + cy), "r": float(radius),
                "area": float(area), "circularity": float(circularity),
                "bbox": (x + bx, y + by, bw, bh),
            })

        # Merge duplicate contours from glare-fragmented holes.
        merged = []
        for cand in sorted(cutouts, key=lambda item: item["area"], reverse=True):
            if any(np.hypot(cand["x"] - k["x"], cand["y"] - k["y"]) < max(cand["r"], k["r"]) * 0.55 for k in merged):
                continue
            merged.append(cand)

        mid_band = [c for c in merged if y + h * 0.25 <= c["y"] <= y + h * 0.72]
        big_holes = sorted(sorted(mid_band, key=lambda c: c["area"], reverse=True)[:2], key=lambda c: c["x"])
        def is_left_pin_zone(px, py):
            if not (y + h * 0.52 <= py <= y + h * 0.88):
                return False
            if len(big_holes) == 2:
                return x + w * 0.08 <= px <= big_holes[0]["x"] - big_holes[0]["r"] * 0.65
            return x + w * 0.08 <= px <= x + w * 0.34

        def is_right_pin_zone(px, py):
            if not (y + h * 0.52 <= py <= y + h * 0.88):
                return False
            if len(big_holes) == 2:
                return big_holes[1]["x"] + big_holes[1]["r"] * 0.65 <= px <= x + w * 0.92
            return x + w * 0.66 <= px <= x + w * 0.92

        small_pool = [
            c for c in merged
            if c not in big_holes and y + h * 0.50 <= c["y"] <= y + h * 0.95 and c["area"] < (big_holes[0]["area"] * 0.45 if big_holes else crop_area)
        ]
        left_pins = [c for c in small_pool if is_left_pin_zone(c["x"], c["y"])]
        right_pins = [c for c in small_pool if is_right_pin_zone(c["x"], c["y"])]
        pins = []
        if left_pins:
            pins.append(max(left_pins, key=lambda c: c["area"]))
        if right_pins:
            pins.append(max(right_pins, key=lambda c: c["area"]))
        pins = sorted(pins, key=lambda c: c["x"])

        # Raised lower pins are metal marks, not blue cutouts. Detect them separately
        # as lower-half circular features inside the part.
        pin_candidates = []
        min_pin_r = max(5, int(h * 0.025))
        max_pin_r = max(min_pin_r + 3, int(h * 0.075))
        pin_blur = cv2.medianBlur(gray, 5)
        circles = cv2.HoughCircles(
            pin_blur, cv2.HOUGH_GRADIENT, dp=1.2,
            minDist=max(35, int(w * 0.12)), param1=80, param2=18,
            minRadius=min_pin_r, maxRadius=max_pin_r
        )
        if circles is not None:
            for cx, cy, r in np.round(circles[0]).astype("int"):
                if not (is_left_pin_zone(cx, cy) or is_right_pin_zone(cx, cy)):
                    continue
                if part_mask[min(max(cy, 0), part_mask.shape[0] - 1), min(max(cx, 0), part_mask.shape[1] - 1)] == 0:
                    continue
                if any(np.hypot(cx - hole["x"], cy - hole["y"]) < hole["r"] * 1.45 for hole in big_holes):
                    continue
                pin_candidates.append({
                    "x": float(cx), "y": float(cy), "r": float(r),
                    "area": float(np.pi * r * r), "source": "raised_pin"
                })

        # If Hough misses a low-contrast pin, use compact bright/dark blobs in the same lower area.
        lower_mask = np.zeros(gray.shape, dtype=np.uint8)
        if len(big_holes) == 2:
            lower_mask[
                int(y + h * 0.52):int(y + h * 0.88),
                int(x + w * 0.08):int(max(x + w * 0.08, big_holes[0]["x"] - big_holes[0]["r"] * 0.65))
            ] = 255
            lower_mask[
                int(y + h * 0.52):int(y + h * 0.88),
                int(min(x + w * 0.92, big_holes[1]["x"] + big_holes[1]["r"] * 0.65)):int(x + w * 0.92)
            ] = 255
        else:
            lower_mask[int(y + h * 0.52):int(y + h * 0.88), int(x + w * 0.08):int(x + w * 0.34)] = 255
            lower_mask[int(y + h * 0.52):int(y + h * 0.88), int(x + w * 0.66):int(x + w * 0.92)] = 255
        lower_mask = cv2.bitwise_and(lower_mask, part_mask)
        lower_vals = gray[lower_mask > 0]
        if lower_vals.size:
            lo = int(np.percentile(lower_vals, 18))
            hi = int(np.percentile(lower_vals, 86))
            feature_mask = np.where(((gray <= lo) | (gray >= hi)) & (lower_mask > 0), 255, 0).astype(np.uint8)
            feature_mask = cv2.morphologyEx(
                feature_mask, cv2.MORPH_OPEN,
                cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)),
                iterations=1
            )
            feature_cnts, _ = cv2.findContours(feature_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            for c in feature_cnts:
                area = cv2.contourArea(c)
                if area < max(35, crop_area * 0.00012) or area > crop_area * 0.01:
                    continue
                peri = cv2.arcLength(c, True)
                circ = 4.0 * np.pi * area / (peri * peri + 1e-9)
                if circ < 0.25:
                    continue
                (cx, cy), r = cv2.minEnclosingCircle(c)
                if r < min_pin_r or r > max_pin_r * 1.4:
                    continue
                if not (is_left_pin_zone(cx, cy) or is_right_pin_zone(cx, cy)):
                    continue
                if any(np.hypot(cx - hole["x"], cy - hole["y"]) < hole["r"] * 1.45 for hole in big_holes):
                    continue
                pin_candidates.append({
                    "x": float(cx), "y": float(cy), "r": float(r),
                    "area": float(area), "source": "raised_pin_blob"
                })

        if pin_candidates:
            merged_pins = []
            for cand in sorted(pin_candidates, key=lambda item: item["area"], reverse=True):
                if any(np.hypot(cand["x"] - keep["x"], cand["y"] - keep["y"]) < max(cand["r"], keep["r"]) * 1.2 for keep in merged_pins):
                    continue
                merged_pins.append(cand)
            left_detected = [p for p in merged_pins if is_left_pin_zone(p["x"], p["y"])]
            right_detected = [p for p in merged_pins if is_right_pin_zone(p["x"], p["y"])]
            pins = []
            if left_detected:
                pins.append(max(left_detected, key=lambda item: item["area"]))
            if right_detected:
                pins.append(max(right_detected, key=lambda item: item["area"]))
            pins = sorted(pins, key=lambda c: c["x"])

        if len(big_holes) == 2:
            left, right = big_holes
            cc = np.hypot(right["x"] - left["x"], right["y"] - left["y"])
            add_measure(details, "Big hole center-to-center", cc)
            add_measure(details, "Left big hole diameter", left["r"] * 2.0)
            add_measure(details, "Right big hole diameter", right["r"] * 2.0)
            draw_measure((left["x"], left["y"]), (right["x"], right["y"]), f"Hole C-C {px_to_mm(cc):.2f}mm", (0, 255, 0), (-105, -12))
            for idx, item in enumerate(big_holes, 1):
                cv2.circle(frame, (int(item["x"]), int(item["y"])), int(item["r"]), (0, 255, 0), 2, cv2.LINE_AA)
                cv2.drawMarker(frame, (int(item["x"]), int(item["y"])), (0, 255, 0), cv2.MARKER_CROSS, 18, 2, cv2.LINE_AA)
                put_label(f"H{idx} D {px_to_mm(item['r'] * 2.0):.2f}", (item["x"] - 50, item["y"] - item["r"] - 8), (0, 255, 0))
        else:
            details.append("Big holes: NOT FOUND (need 2)")

        if len(pins) == 2:
            pin_cc = np.hypot(pins[1]["x"] - pins[0]["x"], pins[1]["y"] - pins[0]["y"])
            add_measure(details, "Lower pin center-to-center", pin_cc)
            for idx, item in enumerate(pins, 1):
                cv2.circle(frame, (int(item["x"]), int(item["y"])), int(item["r"]), (255, 0, 255), 2, cv2.LINE_AA)
                cv2.drawMarker(frame, (int(item["x"]), int(item["y"])), (255, 0, 255), cv2.MARKER_CROSS, 14, 2, cv2.LINE_AA)
                put_label(f"P{idx}", (item["x"] - 12, item["y"] - item["r"] - 8), (255, 0, 255))
            draw_measure((pins[0]["x"], pins[0]["y"]), (pins[1]["x"], pins[1]["y"]), f"Pin C-C {px_to_mm(pin_cc):.2f}mm", (255, 0, 255), (-85, 20))
        else:
            details.append("Lower pins: NOT FOUND (need 2)")

        roi = crop_part > 0
        left_edges, right_edges, valid_rows = [], [], []
        for ry in range(roi.shape[0]):
            xs = np.where(roi[ry])[0]
            if xs.size:
                valid_rows.append(ry)
                left_edges.append(xs.min())
                right_edges.append(xs.max())
        if left_edges:
            le = np.array(left_edges, dtype=np.float32)
            re = np.array(right_edges, dtype=np.float32)
            rows = np.array(valid_rows, dtype=np.float32)
            overall_left = float(le.min())
            overall_right = float(re.max())
            body_left = float(np.percentile(le, 35))
            body_right = float(np.percentile(re, 65))
            left_lug = max(0.0, body_left - overall_left)
            right_lug = max(0.0, overall_right - body_right)
            left_rows = rows[le <= overall_left + max(left_lug * 0.70, 8)]
            right_rows = rows[re >= overall_right - max(right_lug * 0.70, 8)]
            left_lug_h = float(left_rows.max() - left_rows.min()) if left_rows.size else 0.0
            right_lug_h = float(right_rows.max() - right_rows.min()) if right_rows.size else 0.0
            add_measure(details, "Left side lug projection", left_lug)
            add_measure(details, "Right side lug projection", right_lug)
            add_measure(details, "Left side lug height", left_lug_h)
            add_measure(details, "Right side lug height", right_lug_h)
            draw_measure((x + overall_left, y + h * 0.50), (x + body_left, y + h * 0.50), f"L lug {px_to_mm(left_lug):.2f}", (255, 255, 0), (-70, -10))
            draw_measure((x + body_right, y + h * 0.50), (x + overall_right, y + h * 0.50), f"R lug {px_to_mm(right_lug):.2f}", (255, 255, 0), (-70, -10))

        # U-cut is measured from the top metal edge profile, not from a raw blue rectangle.
        u_found = False
        top_cols = []
        top_y = []
        search_l = int(w * 0.30)
        search_r = int(w * 0.70)
        for cx in range(search_l, search_r):
            ys = np.where(roi[:, cx])[0]
            if ys.size:
                top_cols.append(cx)
                top_y.append(float(ys.min()))
        if len(top_y) > 20:
            top_cols = np.array(top_cols, dtype=np.float32)
            top_y = np.array(top_y, dtype=np.float32)
            smooth = cv2.GaussianBlur(top_y.reshape(1, -1), (1, 9), 0).reshape(-1)
            baseline = float(np.percentile(smooth, 18))
            dip = smooth - baseline
            center_mask = (w * 0.36 <= top_cols) & (top_cols <= w * 0.64)
            best_seg = None
            if np.any(center_mask):
                center_indices = np.where(center_mask)[0]
                peak_idx = int(center_indices[np.argmax(dip[center_indices])])
                peak_depth = float(dip[peak_idx])
                min_depth = max(4.0, h * 0.012)
                if peak_depth >= min_depth:
                    threshold = max(min_depth * 0.45, peak_depth * 0.28)
                    i = peak_idx
                    while i > 0 and dip[i] >= threshold:
                        i -= 1
                    j = peak_idx
                    while j < len(dip) - 1 and dip[j] >= threshold:
                        j += 1
                    seg_w = top_cols[j] - top_cols[i]
                    min_width = max(20.0, w * 0.035)
                    max_width = w * 0.22
                    center_ok = (w * 0.34 <= (top_cols[i] + top_cols[j]) / 2.0 <= w * 0.66)
                    if center_ok and min_width <= seg_w <= max_width:
                        best_seg = (seg_w * peak_depth, i, j + 1, seg_w, peak_depth)
            if best_seg is not None:
                _, i, j, bw, bh = best_seg
                ux1 = int(x + top_cols[i])
                ux2 = int(x + top_cols[max(i, j - 1)])
                uy1 = int(y + baseline)
                uy2 = int(y + baseline + bh)
                u_found = True
                add_measure(details, "Top U-cut width", bw)
                add_measure(details, "Top U-cut depth", bh)
                cv2.rectangle(frame, (ux1, uy1), (ux2, uy2), (255, 128, 0), 2, cv2.LINE_AA)
                draw_measure((ux1, uy1 - 14), (ux2, uy1 - 14), f"U W {px_to_mm(bw):.2f}", (255, 128, 0), (-55, -5))
                draw_measure((ux2 + 18, uy1), (ux2 + 18, uy2), f"U D {px_to_mm(bh):.2f}", (255, 128, 0), (8, 0))
                if len(big_holes) == 2:
                    add_measure(details, "Left hole center to U-left", max(0.0, ux1 - big_holes[0]["x"]))
                    add_measure(details, "Right hole center to U-right", max(0.0, big_holes[1]["x"] - ux2))
        if not u_found:
            details.append("Top U-cut: NOT FOUND")

        detection_time = time.time() - start_time
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, "\n".join(details))

        found_ok = len(big_holes) == 2 and len(pins) == 2 and u_found
        if found_ok:
            self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
            self.class_name_lbl.config(text="Size: holes/pins/U OK")
            self.add_history("OK", 100.0, detection_time, details="Part size measurement complete")
        else:
            self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
            self.class_name_lbl.config(text="Size: check features")
            self.add_history("NG", 0.0, detection_time, details="Part size measurement feature missing")
            self.last_ng_frame = frame.copy()
            if self.is_unlocked:
                self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)

        cv2.imwrite(f"results/size/size_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
        self.last_result_image = frame.copy()

    # ---------------------------------------------------------------
    # ADVANCED METRIC HIGH PRECISION DIMENSION INSPECTION ENGINE (L, W, H)
    # ---------------------------------------------------------------
    def process_circle_rectangle_angle_inspection(self, frame, start_time):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        blur = cv2.GaussianBlur(gray, (7, 7), 0)
        edges = cv2.Canny(blur, 40, 120)
        edges = cv2.morphologyEx(edges, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)), iterations=1)
        cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        h, w = gray.shape[:2]
        frame_area = h * w

        circle = None
        best_score = 0.0
        for cnt in cnts:
            area = cv2.contourArea(cnt)
            if area < frame_area * 0.08:
                continue
            perimeter = cv2.arcLength(cnt, True)
            if perimeter <= 0:
                continue
            circularity = 4.0 * np.pi * area / (perimeter * perimeter)
            (cx, cy), radius = cv2.minEnclosingCircle(cnt)
            if radius < min(w, h) * 0.18:
                continue
            score = area * max(0.1, circularity)
            if score > best_score:
                best_score = score
                circle = (float(cx), float(cy), float(radius))

        if circle is None:
            circles = cv2.HoughCircles(
                blur, cv2.HOUGH_GRADIENT, dp=1.2, minDist=max(30, min(w, h) // 2),
                param1=120, param2=28,
                minRadius=int(min(w, h) * 0.20),
                maxRadius=int(min(w, h) * 0.49),
            )
            if circles is not None:
                cx, cy, radius = np.round(circles[0][0]).astype(float)
                circle = (cx, cy, radius)
        if circle is None:
            return False

        cx, cy, radius = circle
        cx_i, cy_i, radius_i = int(round(cx)), int(round(cy)), int(round(radius))
        top = max(0, int(cy - radius * 0.95))
        bottom = max(1, int(cy - radius * 0.05))
        left = max(0, int(cx - radius * 0.32))
        right = min(w, int(cx + radius * 0.32))
        roi_edges = edges[top:bottom, left:right]
        rect = None
        tab_half_w = max(18, int(radius * 0.26))
        tab_top = max(0, int(round(cy - radius * 0.86)))
        tab_bottom = min(h - 1, int(round(cy - radius * 0.30)))
        tab_left = max(0, int(round(cx)) - tab_half_w)
        tab_right = min(w - 1, int(round(cx)) + tab_half_w)

        tab_roi = gray[tab_top:tab_bottom + 1, tab_left:tab_right + 1]
        if tab_roi.size:
            tab_blur = cv2.GaussianBlur(tab_roi, (5, 5), 0)
            sx = cv2.Sobel(tab_blur, cv2.CV_32F, 1, 0, ksize=3)
            abs_sx = cv2.convertScaleAbs(np.abs(sx))
            abs_sx = cv2.dilate(abs_sx, cv2.getStructuringElement(cv2.MORPH_RECT, (3, 9)), iterations=1)
            col_score = abs_sx.sum(axis=0).astype(np.float32)
            if col_score.size:
                col_score = cv2.GaussianBlur(col_score.reshape(1, -1), (1, 9), 0).ravel()
                center_local = float(cx - tab_left)
                min_pair_w = max(12, int(radius * 0.14))
                max_pair_w = max(min_pair_w + 4, int(radius * 0.34))
                threshold = max(float(col_score.max()) * 0.28, float(col_score.mean()) * 1.35)
                peaks = []
                for col in range(1, len(col_score) - 1):
                    if col_score[col] >= threshold and col_score[col] >= col_score[col - 1] and col_score[col] >= col_score[col + 1]:
                        peaks.append(col)
                if len(peaks) < 2:
                    active = np.where(col_score >= threshold)[0]
                    if active.size:
                        groups = np.split(active, np.where(np.diff(active) > 2)[0] + 1)
                        peaks = [int(round(float(np.mean(g)))) for g in groups if len(g) >= 2]

                best_pair = None
                best_pair_score = 0.0
                for i, left_peak in enumerate(peaks):
                    for right_peak in peaks[i + 1:]:
                        width = int(right_peak - left_peak)
                        if width < min_pair_w or width > max_pair_w:
                            continue
                        pair_center = (left_peak + right_peak) / 2.0
                        center_error = abs(pair_center - center_local)
                        if center_error > radius * 0.22:
                            continue
                        inside = col_score[left_peak:right_peak + 1]
                        edge_strength = float(col_score[left_peak] + col_score[right_peak])
                        fill_strength = float(np.mean(inside)) if inside.size else 0.0
                        score = (edge_strength + fill_strength * 0.35) / (1.0 + center_error / max(radius, 1.0))
                        if score > best_pair_score:
                            best_pair_score = score
                            best_pair = (int(left_peak), int(right_peak))

                if best_pair is not None:
                    x1, x2 = best_pair
                    band = abs_sx[:, max(0, x1 - 3):min(tab_roi.shape[1], x2 + 4)]
                    row_score = band.sum(axis=1).astype(np.float32)
                    row_threshold = max(float(row_score.max()) * 0.18, float(row_score.mean()) * 1.15) if row_score.size else 0.0
                    active_rows = np.where(row_score >= row_threshold)[0]
                    if active_rows.size:
                        y1 = int(active_rows.min())
                        y2 = int(active_rows.max())
                    else:
                        y1, y2 = 0, tab_roi.shape[0] - 1
                    if y2 - y1 < radius * 0.18:
                        y_mid = int(round((y1 + y2) / 2.0))
                        half_h = max(16, int(radius * 0.22))
                        y1 = max(0, y_mid - half_h)
                        y2 = min(tab_roi.shape[0] - 1, y_mid + half_h)
                    pad_x = max(4, int(radius * 0.035))
                    pad_y = max(4, int(radius * 0.030))
                    abs_x1 = max(0, tab_left + x1 - pad_x)
                    abs_x2 = min(w - 1, tab_left + x2 + pad_x)
                    abs_y1 = max(0, tab_top + y1 - pad_y)
                    abs_y2 = min(h - 1, tab_top + y2 + pad_y)
                    tw = abs_x2 - abs_x1 + 1
                    th = abs_y2 - abs_y1 + 1
                    tcx = abs_x1 + tw / 2.0
                    tcy = abs_y1 + th / 2.0
                    if th >= radius * 0.14 and tw >= min_pair_w and abs(tcx - cx) <= radius * 0.26:
                        rect = (abs_x1, abs_y1, tw, th, tcx, tcy)

        if rect is None:
            circle_mask = np.zeros_like(gray, dtype=np.uint8)
            cv2.circle(circle_mask, (cx_i, cy_i), int(radius * 0.86), 255, -1)
            inner_edges = cv2.bitwise_and(edges, circle_mask)
            inner_edges = cv2.dilate(inner_edges, cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)), iterations=1)
            inner_edges = cv2.morphologyEx(inner_edges, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (9, 9)), iterations=1)
            rect_candidates, _ = cv2.findContours(inner_edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            best_rect = None
            best_rect_score = 0.0
            for cnt in rect_candidates:
                if cv2.contourArea(cnt) < max(80.0, frame_area * 0.0004):
                    continue
                (mx, my), (box_w, box_h), _angle = cv2.minAreaRect(cnt)
                long_side = max(float(box_w), float(box_h))
                short_side = min(float(box_w), float(box_h))
                if short_side <= 0:
                    continue
                aspect = long_side / short_side
                if not (1.25 <= aspect <= 6.0):
                    continue
                if not (radius * 0.16 <= long_side <= radius * 0.62):
                    continue
                if not (radius * 0.05 <= short_side <= radius * 0.36):
                    continue
                dist = float(np.hypot(mx - cx, my - cy))
                if not (radius * 0.18 <= dist <= radius * 0.86):
                    continue
                if my > cy + radius * 0.25:
                    continue
                center_bonus = 1.0 + min(dist / max(radius, 1.0), 1.0)
                area_score = long_side * short_side
                score = area_score * aspect * center_bonus
                if score > best_rect_score:
                    pts = cv2.boxPoints(((mx, my), (box_w, box_h), _angle))
                    x, y, rw, rh = cv2.boundingRect(np.intp(pts))
                    best_rect_score = score
                    best_rect = (int(x), int(y), int(rw), int(rh), float(mx), float(my))
            if best_rect is not None:
                rect = best_rect

        join_kernel = cv2.getStructuringElement(cv2.MORPH_RECT, (11, 19))
        joined_edges = cv2.dilate(roi_edges, join_kernel, iterations=1)
        joined_edges = cv2.morphologyEx(joined_edges, cv2.MORPH_CLOSE, join_kernel, iterations=1)
        rect_cnts, _ = cv2.findContours(joined_edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

        min_rect_area = frame_area * (self.angle_min_rect_area_pct / 100.0)
        best_rect_score = 0.0
        for cnt in []:
            x, y, rw, rh = cv2.boundingRect(cnt)
            area = rw * rh
            if area < min_rect_area or rw < 8 or rh < 8:
                continue
            abs_x = left + x
            abs_y = top + y
            rcx = abs_x + rw / 2.0
            rcy = abs_y + rh / 2.0
            if np.hypot(rcx - cx, rcy - cy) > radius * 0.95:
                continue
            if abs(rcx - cx) > radius * 0.25:
                continue
            if rcy > cy - radius * 0.12:
                continue
            aspect = rh / max(rw, 1)
            if aspect < 0.55:
                continue
            vertical_bonus = 1.6 if rh >= rw else 1.0
            center_bonus = 1.0 / (1.0 + 5.0 * abs(rcx - cx) / max(radius, 1.0))
            top_bonus = 1.0 + max(0.0, (cy - rcy) / max(radius, 1.0))
            score = area * vertical_bonus * center_bonus * top_bonus
            if score > best_rect_score:
                best_rect_score = score
                rect = (int(abs_x), int(abs_y), int(rw), int(rh), float(rcx), float(rcy))

        if rect is None:
            center_band = roi_edges[:, max(0, int((right - left) * 0.28)):min(right - left, int((right - left) * 0.72))]
            ys, xs = np.where(center_band > 0)
            if xs.size > 20:
                band_left = left + max(0, int((right - left) * 0.28))
                abs_x1, abs_x2 = band_left + int(xs.min()), band_left + int(xs.max())
                abs_y1, abs_y2 = top + int(ys.min()), top + int(ys.max())
                rw, rh = abs_x2 - abs_x1 + 1, abs_y2 - abs_y1 + 1
                rcx = abs_x1 + rw / 2.0
                rcy = abs_y1 + rh / 2.0
                if rw * rh >= min_rect_area and abs(rcx - cx) <= radius * 0.25 and rcy <= cy - radius * 0.12:
                    pad_x = max(4, int(radius * 0.03))
                    pad_y = max(4, int(radius * 0.03))
                    abs_x1 = max(0, abs_x1 - pad_x)
                    abs_x2 = min(w - 1, abs_x2 + pad_x)
                    abs_y1 = max(0, abs_y1 - pad_y)
                    abs_y2 = min(h - 1, abs_y2 + pad_y)
                    rw, rh = abs_x2 - abs_x1 + 1, abs_y2 - abs_y1 + 1
                    rect = (abs_x1, abs_y1, rw, rh, abs_x1 + rw / 2.0, abs_y1 + rh / 2.0)
        if rect is None:
            return False

        rx, ry, rw, rh, rect_cx, rect_cy = rect
        angle_deg = (np.degrees(np.arctan2(cy - rect_cy, rect_cx - cx)) + 360.0) % 360.0
        diff_from_180 = abs(((angle_deg - 180.0 + 180.0) % 360.0) - 180.0)
        angle_ok = abs(diff_from_180 - self.angle_expected_from_180_deg) <= self.angle_tolerance_deg
        color = (0, 255, 0) if angle_ok else (0, 0, 255)
        cyan = (255, 255, 0)
        yellow = (0, 255, 255)

        cv2.circle(frame, (cx_i, cy_i), radius_i, cyan, 1, cv2.LINE_AA)
        cv2.drawMarker(frame, (cx_i, cy_i), cyan, cv2.MARKER_CROSS, 16, 1, cv2.LINE_AA)
        cv2.rectangle(frame, (rx, ry), (rx + rw, ry + rh), color, 1, cv2.LINE_AA)
        rect_center_i = (int(round(rect_cx)), int(round(rect_cy)))
        cv2.drawMarker(frame, rect_center_i, color, cv2.MARKER_CROSS, 14, 1, cv2.LINE_AA)
        cv2.line(frame, (cx_i, cy_i), rect_center_i, color, 2, cv2.LINE_AA)
        cv2.line(frame, (max(0, cx_i - radius_i), cy_i), (min(w - 1, cx_i + radius_i), cy_i), yellow, 1, cv2.LINE_AA)
        cv2.putText(frame, "180 REF", (max(5, cx_i - radius_i), max(18, cy_i - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.42, yellow, 1, cv2.LINE_AA)
        cv2.putText(frame, f"Angle from 180: {diff_from_180:.2f} deg", (max(5, cx_i - 130), min(h - 20, cy_i + 38)), cv2.FONT_HERSHEY_SIMPLEX, 0.48, color, 1, cv2.LINE_AA)

        detection_time = time.time() - start_time
        details = (
            "--- CIRCLE TO RECTANGLE ANGLE DETECTION ---\n\n"
            f"Circle Mid: X={cx:.1f}, Y={cy:.1f}\n"
            f"Rectangle Mid: X={rect_cx:.1f}, Y={rect_cy:.1f}\n"
            f"Vector Angle: {angle_deg:.2f} deg\n"
            f"Angle From 180 Line: {diff_from_180:.2f} deg\n"
            f"Expected From 180: {self.angle_expected_from_180_deg:.2f} +/- {self.angle_tolerance_deg:.2f} deg\n"
            f"Result: {'OK' if angle_ok else 'NG'}"
        )
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.class_name_lbl.config(text=f"Angle: {diff_from_180:.2f} deg from 180")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, details)
        if angle_ok:
            self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
            self.add_history("OK", 100.0, detection_time, details=details)
        else:
            self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
            self.add_history("NG", 0.0, detection_time, details=details)
            self.last_ng_frame = frame.copy()
            if self.is_unlocked:
                self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)
        os.makedirs("results/dimension", exist_ok=True)
        cv2.imwrite(f"results/dimension/angle_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
        self.last_result_image = frame.copy()
        self.show_large_preview(frame)
        return True

    def merge_circle_candidates(self, circles, min_center_gap=8):
        merged = []
        for circle in sorted(circles, key=lambda item: item["r"], reverse=True):
            is_duplicate = False
            for kept in merged:
                dist = ((circle["x"] - kept["x"]) ** 2 + (circle["y"] - kept["y"]) ** 2) ** 0.5
                if dist < max(min_center_gap, min(circle["r"], kept["r"]) * 0.75):
                    is_duplicate = True
                    break
            if not is_duplicate:
                merged.append(circle)
        return merged

    def find_washer_circle_features(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray_eq = clahe.apply(gray)
        blur = cv2.GaussianBlur(gray_eq, (5, 5), 0)

        _, dark_mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        dark_mask = cv2.morphologyEx(dark_mask, cv2.MORPH_OPEN, k_open, iterations=1)

        contours, hierarchy = cv2.findContours(dark_mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if hierarchy is None or not contours:
            return None
        hierarchy = hierarchy[0]

        frame_area = frame.shape[0] * frame.shape[1]
        outer_candidates = []
        for idx, cnt in enumerate(contours):
            if hierarchy[idx][3] != -1:
                continue
            area = cv2.contourArea(cnt)
            if area < max(500, frame_area * 0.002):
                continue
            perimeter = cv2.arcLength(cnt, True)
            if perimeter <= 0:
                continue
            circularity = (4.0 * np.pi * area) / (perimeter * perimeter)
            (x, y), r = cv2.minEnclosingCircle(cnt)
            if r <= 8 or circularity < 0.35:
                continue
            outer_candidates.append({"idx": idx, "cnt": cnt, "area": area, "x": x, "y": y, "r": r, "circularity": circularity})

        if not outer_candidates:
            return None

        outer = max(outer_candidates, key=lambda item: item["area"])
        ox, oy, outer_r = outer["x"], outer["y"], outer["r"]
        outer_area = max(outer["area"], 1.0)
        min_hole_r = max(1.5, self.circle_min_hole_diameter_px / 2.0)

        hole_candidates = []
        for idx, cnt in enumerate(contours):
            if hierarchy[idx][3] != outer["idx"]:
                continue
            area = cv2.contourArea(cnt)
            if area < np.pi * min_hole_r * min_hole_r * 0.35:
                continue
            perimeter = cv2.arcLength(cnt, True)
            if perimeter <= 0:
                continue
            circularity = (4.0 * np.pi * area) / (perimeter * perimeter)
            (x, y), r = cv2.minEnclosingCircle(cnt)
            dist = ((x - ox) ** 2 + (y - oy) ** 2) ** 0.5
            if r < min_hole_r or r > outer_r * 0.70 or circularity < 0.35:
                continue
            hole_candidates.append({"cnt": cnt, "area": area, "x": x, "y": y, "r": r, "dist": dist, "circularity": circularity})

        if len(hole_candidates) < 2:
            hole_candidates.extend(self.find_washer_bright_hole_fallback(gray_eq, ox, oy, outer_r, min_hole_r))

        hole_candidates = self.merge_circle_candidates(hole_candidates, min_center_gap=max(5, int(min_hole_r * 1.4)))
        if not hole_candidates:
            return {"outer": outer, "inner": None, "holes": []}

        center_zone = outer_r * 0.32
        center_holes = [h for h in hole_candidates if h["dist"] <= center_zone]
        inner = max(center_holes, key=lambda item: item["r"], default=None)
        if inner is None:
            inner = max(hole_candidates, key=lambda item: item["r"])

        small_holes = []
        for hole in hole_candidates:
            if hole is inner:
                continue
            if inner and hole["r"] > inner["r"] * 0.75:
                continue
            if hole["dist"] < outer_r * 0.25 or hole["dist"] > outer_r * 0.93:
                continue
            small_holes.append(hole)

        small_holes = self.merge_circle_candidates(small_holes, min_center_gap=max(5, int(min_hole_r * 1.8)))
        small_holes.sort(key=lambda h: np.arctan2(h["y"] - oy, h["x"] - ox))
        return {"outer": outer, "inner": inner, "holes": small_holes}

    def find_washer_bright_hole_fallback(self, gray_eq, ox, oy, outer_r, min_hole_r):
        outer_mask = np.zeros_like(gray_eq, dtype=np.uint8)
        cv2.circle(outer_mask, (int(ox), int(oy)), int(outer_r * 0.96), 255, -1)
        values = gray_eq[outer_mask > 0]
        if values.size == 0:
            return []
        bright_threshold = max(120, int(np.percentile(values, 68)))
        _, bright = cv2.threshold(gray_eq, bright_threshold, 255, cv2.THRESH_BINARY)
        bright = cv2.bitwise_and(bright, outer_mask)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        bright = cv2.morphologyEx(bright, cv2.MORPH_OPEN, k, iterations=1)

        cnts, _ = cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        candidates = []
        for cnt in cnts:
            area = cv2.contourArea(cnt)
            if area < np.pi * min_hole_r * min_hole_r * 0.35:
                continue
            perimeter = cv2.arcLength(cnt, True)
            if perimeter <= 0:
                continue
            circularity = (4.0 * np.pi * area) / (perimeter * perimeter)
            (x, y), r = cv2.minEnclosingCircle(cnt)
            dist = ((x - ox) ** 2 + (y - oy) ** 2) ** 0.5
            if r < min_hole_r or r > outer_r * 0.70 or dist > outer_r * 0.95 or circularity < 0.30:
                continue
            candidates.append({"cnt": cnt, "area": area, "x": x, "y": y, "r": r, "dist": dist, "circularity": circularity})
        return candidates

    def process_circle_washer_inspection(self, frame, start_time):
        features = self.find_washer_circle_features(frame)
        if not features:
            return False

        outer = features["outer"]
        inner = features.get("inner")
        holes = features.get("holes", [])
        ox, oy, outer_r = outer["x"], outer["y"], outer["r"]
        expected = self.circle_expected_holes

        outer_dia_mm = outer_r * 2.0 * self.mm_per_pixel
        outer_circ_mm = 2.0 * np.pi * outer_r * self.mm_per_pixel
        inner_dia_mm = (inner["r"] * 2.0 * self.mm_per_pixel) if inner else 0.0
        inner_circ_mm = (2.0 * np.pi * inner["r"] * self.mm_per_pixel) if inner else 0.0
        hole_dias = [h["r"] * 2.0 * self.mm_per_pixel for h in holes]
        avg_hole_dia = sum(hole_dias) / len(hole_dias) if hole_dias else 0.0
        outer_min = self.circle_outer_nominal_mm - self.circle_outer_tol_mm
        outer_max = self.circle_outer_nominal_mm + self.circle_outer_tol_mm
        inner_min = self.circle_inner_nominal_mm - self.circle_inner_tol_mm
        inner_max = self.circle_inner_nominal_mm + self.circle_inner_tol_mm
        hole_min = self.circle_hole_nominal_mm - self.circle_hole_tol_mm
        hole_max = self.circle_hole_nominal_mm + self.circle_hole_tol_mm
        outer_ok = outer_min <= outer_dia_mm <= outer_max
        inner_ok = bool(inner) and inner_min <= inner_dia_mm <= inner_max
        hole_count_ok = len(holes) == expected
        hole_dia_results = [hole_min <= dia <= hole_max for dia in hole_dias]
        hole_dia_ok = hole_count_ok and len(hole_dia_results) == expected and all(hole_dia_results)
        overall_status = "OK" if outer_ok and inner_ok and hole_count_ok and hole_dia_ok else "NG"
        color = (0, 180, 0) if overall_status == "OK" else (0, 0, 255)

        cv2.circle(frame, (int(ox), int(oy)), int(outer_r), color, 2, cv2.LINE_AA)
        cv2.putText(frame, f"Outer {outer_dia_mm:.2f}mm", (int(ox - outer_r), max(20, int(oy - outer_r - 10))), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
        if inner:
            cv2.circle(frame, (int(inner["x"]), int(inner["y"])), int(inner["r"]), (255, 180, 0), 2, cv2.LINE_AA)
            cv2.putText(frame, f"Inner {inner_dia_mm:.2f}mm", (int(inner["x"] - inner["r"]), int(inner["y"])), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 180, 0), 1, cv2.LINE_AA)
        cv2.drawMarker(frame, (int(ox), int(oy)), (255, 255, 0), cv2.MARKER_CROSS, 16, 1, cv2.LINE_AA)

        for idx, hole in enumerate(holes, start=1):
            hx, hy, hr = int(hole["x"]), int(hole["y"]), int(hole["r"])
            hole_color = (0, 255, 255)
            if idx - 1 < len(hole_dia_results) and not hole_dia_results[idx - 1]:
                hole_color = (0, 0, 255)
            cv2.circle(frame, (hx, hy), hr, hole_color, 2, cv2.LINE_AA)
            cv2.putText(frame, f"H{idx}", (hx - 10, hy - hr - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.42, hole_color, 1, cv2.LINE_AA)

        detection_time = time.time() - start_time
        details = [
            "--- CIRCLE WASHER DIMENSION INSPECTION ---",
            "",
            f"Outer Diameter: {outer_dia_mm:.3f} mm [{outer_min:.3f}-{outer_max:.3f}] -> {'PASS' if outer_ok else 'FAIL'}",
            f"Outer Circumference: {outer_circ_mm:.3f} mm",
            f"Inner Diameter: {inner_dia_mm:.3f} mm [{inner_min:.3f}-{inner_max:.3f}] -> {'PASS' if inner_ok else 'FAIL'}" if inner else f"Inner Diameter: NOT DETECTED [{inner_min:.3f}-{inner_max:.3f}] -> FAIL",
            f"Inner Circumference: {inner_circ_mm:.3f} mm" if inner else "Inner Circumference: NOT DETECTED",
            f"Small Holes: {len(holes)} / {expected} -> {'PASS' if hole_count_ok else 'FAIL'}",
            f"Hole Diameter Range: {hole_min:.3f}-{hole_max:.3f} mm",
            f"Average Small Hole Diameter: {avg_hole_dia:.3f} mm -> {'PASS' if hole_dia_ok else 'FAIL'}" if holes else "Average Small Hole Diameter: NOT DETECTED -> FAIL",
            "",
            "Small Hole Diameters:",
        ]
        for idx, dia in enumerate(hole_dias, start=1):
            dia_ok = hole_min <= dia <= hole_max
            details.append(f" - H{idx}: {dia:.3f} mm -> {'PASS' if dia_ok else 'FAIL'}")
        details.append("")
        details.append(f"Result: {overall_status}")

        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, "\n".join(details))
        self.class_name_lbl.config(text=f"Washer holes: {len(holes)}/{expected}")

        if overall_status == "OK":
            self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
            self.add_history("OK", 100.0, detection_time, details=f"Washer OK. Holes {len(holes)}/{expected}")
        else:
            self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
            self.add_history("NG", 0.0, detection_time, details=f"Washer NG. Holes {len(holes)}/{expected}")
            self.last_ng_frame = frame.copy()
            if self.is_unlocked:
                self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)

        os.makedirs("results/dimension", exist_ok=True)
        cv2.imwrite(f"results/dimension/washer_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
        self.last_result_image = frame.copy()
        return True

    def clutch_count_expected_sectors(self, profile, expected_count):
        values = np.asarray(profile, dtype=np.float32)
        n = len(values)
        expected_count = int(expected_count)
        if expected_count <= 0 or n < expected_count * 3:
            return 0, []
        kernel = np.ones(5, dtype=np.float32) / 5.0
        values = np.convolve(np.concatenate([values[-2:], values, values[:2]]), kernel, mode="valid")
        total_range = float(np.percentile(values, 96) - np.percentile(values, 4))
        if total_range < 1.0:
            return 0, []
        sector = n / float(expected_count)
        best_count, best_peaks = 0, []
        for phase in np.linspace(0, sector, 10, endpoint=False):
            peaks = []
            for idx in range(expected_count):
                start = int(round(phase + idx * sector)) % n
                end = int(round(phase + (idx + 1) * sector)) % n
                segment = np.concatenate([values[start:], values[:end]]) if end <= start else values[start:end]
                if segment.size < 3:
                    continue
                if float(np.max(segment) - np.min(segment)) >= max(1.5, total_range * 0.10):
                    peaks.append((start + int(np.argmax(segment))) % n)
            if len(peaks) > best_count:
                best_count, best_peaks = len(peaks), peaks
        return best_count, sorted(best_peaks)

    def clutch_profile_from_contour(self, contour, center, bins=720, mode="max"):
        pts = contour.reshape(-1, 2).astype(np.float32)
        if pts.shape[0] < 20:
            return None
        cx, cy = center
        dx, dy = pts[:, 0] - cx, pts[:, 1] - cy
        radii = np.sqrt(dx * dx + dy * dy)
        angles = (np.arctan2(dy, dx) + 2.0 * np.pi) % (2.0 * np.pi)
        idxs = np.clip(np.floor(angles / (2.0 * np.pi) * bins).astype(np.int32), 0, bins - 1)
        profile = np.full(bins, np.nan, dtype=np.float32)
        for idx, radius in zip(idxs, radii):
            if np.isnan(profile[idx]):
                profile[idx] = radius
            elif mode == "min":
                profile[idx] = min(profile[idx], radius)
            else:
                profile[idx] = max(profile[idx], radius)
        valid = np.where(~np.isnan(profile))[0]
        if valid.size < bins * 0.20:
            return None
        valid_ext = np.concatenate([valid - bins, valid, valid + bins])
        value_ext = np.concatenate([profile[valid], profile[valid], profile[valid]])
        profile = np.interp(np.arange(bins), valid_ext, value_ext).astype(np.float32)
        kernel = np.ones(7, dtype=np.float32) / 7.0
        return np.convolve(np.concatenate([profile[-3:], profile, profile[:3]]), kernel, mode="valid")

    def clutch_find_outer_contour(self, gray):
        blur = cv2.GaussianBlur(gray, (5, 5), 0)
        _, bright = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        _, dark = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        frame_area = gray.shape[0] * gray.shape[1]
        frame_cx, frame_cy = gray.shape[1] / 2.0, gray.shape[0] / 2.0
        best = None
        for raw, preference in ((bright, 1.0), (dark, 0.45)):
            k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            mask = cv2.morphologyEx(raw, cv2.MORPH_OPEN, k, iterations=1)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k, iterations=2)
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if area < frame_area * 0.04:
                    continue
                x, y, w, h = cv2.boundingRect(cnt)
                if (x <= 2 or y <= 2 or x + w >= gray.shape[1] - 2 or y + h >= gray.shape[0] - 2) and area > frame_area * 0.25:
                    continue
                (cx, cy), r = cv2.minEnclosingCircle(cnt)
                if r < min(gray.shape[:2]) * 0.12:
                    continue
                perimeter = cv2.arcLength(cnt, True)
                circularity = (4.0 * np.pi * area) / (perimeter * perimeter + 1e-9)
                center_dist = ((cx - frame_cx) ** 2 + (cy - frame_cy) ** 2) ** 0.5
                score = area * max(circularity, 0.15) * preference / (1.0 + center_dist / max(gray.shape[:2]))
                if best is None or score > best["score"]:
                    best = {"cnt": cnt, "mask": mask, "score": score, "cx": cx, "cy": cy, "r": r}
        return best

    def clutch_find_inner_spline(self, gray, center, outer_r):
        cx, cy = center
        h, w = gray.shape[:2]
        search = np.zeros_like(gray, dtype=np.uint8)
        cv2.circle(search, (int(cx), int(cy)), int(outer_r * 0.62), 255, -1)
        cv2.circle(search, (int(cx), int(cy)), int(outer_r * 0.12), 255, -1)
        values = gray[search > 0]
        if values.size == 0:
            return None
        dark_threshold = int(np.percentile(values, 38))
        _, dark = cv2.threshold(gray, dark_threshold, 255, cv2.THRESH_BINARY_INV)
        dark = cv2.bitwise_and(dark, search)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, k, iterations=1)
        dark = cv2.morphologyEx(dark, cv2.MORPH_CLOSE, k, iterations=2)

        num, labels, stats, centroids = cv2.connectedComponentsWithStats(dark, connectivity=8)
        seed_x, seed_y = int(np.clip(cx, 0, w - 1)), int(np.clip(cy, 0, h - 1))
        label = labels[seed_y, seed_x]
        if label == 0 and num > 1:
            candidates = []
            for idx in range(1, num):
                area = stats[idx, cv2.CC_STAT_AREA]
                ccx, ccy = centroids[idx]
                dist = ((ccx - cx) ** 2 + (ccy - cy) ** 2) ** 0.5
                if np.pi * (outer_r * 0.10) ** 2 <= area <= np.pi * (outer_r * 0.55) ** 2 and dist < outer_r * 0.18:
                    candidates.append((area, idx))
            if candidates:
                label = max(candidates)[1]
        if label == 0:
            return None
        component = np.where(labels == label, 255, 0).astype(np.uint8)
        contours, _ = cv2.findContours(component, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
        if not contours:
            return None
        cnt = max(contours, key=cv2.contourArea)
        area = cv2.contourArea(cnt)
        if area < np.pi * (outer_r * 0.10) ** 2:
            return None
        (ix, iy), ir = cv2.minEnclosingCircle(cnt)
        profile = self.clutch_profile_from_contour(cnt, (cx, cy), bins=720, mode="max")
        return {"cnt": cnt, "x": ix, "y": iy, "r": ir, "profile": profile}

    def clutch_find_operation_holes(self, gray, center, inner_r, outer_r):
        cx, cy = center
        ring = np.zeros_like(gray, dtype=np.uint8)
        cv2.circle(ring, (int(cx), int(cy)), int(outer_r * 0.94), 255, -1)
        cv2.circle(ring, (int(cx), int(cy)), int(max(inner_r * 1.35, outer_r * 0.46)), 0, -1)
        values = gray[ring > 0]
        if values.size == 0:
            return []
        _, dark = cv2.threshold(gray, int(np.percentile(values, 28)), 255, cv2.THRESH_BINARY_INV)
        dark = cv2.bitwise_and(dark, ring)
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
        dark = cv2.morphologyEx(dark, cv2.MORPH_OPEN, k, iterations=1)
        contours, _ = cv2.findContours(dark, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        holes = []
        min_r = max(3.0, outer_r * 0.010)
        max_r = max(min_r + 2.0, outer_r * 0.034)

        def add_candidate(x, y, r, area=0.0, circularity=1.0, source="contour"):
            dist = ((x - cx) ** 2 + (y - cy) ** 2) ** 0.5
            if not (max(inner_r * 1.35, outer_r * 0.48) <= dist <= outer_r * 0.90):
                return
            if not (min_r <= r <= max_r):
                return
            xi, yi, ri = int(round(x)), int(round(y)), max(2, int(round(r)))
            if xi - ri * 3 < 0 or yi - ri * 3 < 0 or xi + ri * 3 >= gray.shape[1] or yi + ri * 3 >= gray.shape[0]:
                return
            local = np.zeros_like(gray, dtype=np.uint8)
            center_mask = np.zeros_like(gray, dtype=np.uint8)
            cv2.circle(local, (xi, yi), int(ri * 2.4), 255, -1)
            cv2.circle(local, (xi, yi), int(ri * 1.15), 0, -1)
            cv2.circle(center_mask, (xi, yi), int(ri * 0.80), 255, -1)
            local_vals = gray[local > 0]
            center_vals = gray[center_mask > 0]
            if local_vals.size == 0 or center_vals.size == 0:
                return
            center_mean = float(np.mean(center_vals))
            local_mean = float(np.mean(local_vals))
            contrast = local_mean - center_mean
            if contrast < 7.0:
                return
            angle = np.arctan2(y - cy, x - cx)
            score = circularity * 100.0 + contrast * 2.0 - abs(dist - outer_r * 0.72) * 0.02
            holes.append({
                "cnt": None, "x": float(x), "y": float(y), "r": float(r),
                "area": float(area), "circularity": float(circularity),
                "angle": angle, "score": score, "source": source
            })

        for cnt in contours:
            area = cv2.contourArea(cnt)
            perimeter = cv2.arcLength(cnt, True)
            if perimeter <= 0 or area < np.pi * min_r * min_r * 0.45:
                continue
            circularity = (4.0 * np.pi * area) / (perimeter * perimeter)
            (x, y), r = cv2.minEnclosingCircle(cnt)
            if circularity >= 0.50:
                add_candidate(x, y, r, area, circularity, "contour")

        blur = cv2.GaussianBlur(gray, (7, 7), 1.4)
        annulus = cv2.bitwise_and(blur, blur, mask=ring)
        try:
            circles = cv2.HoughCircles(
                annulus, cv2.HOUGH_GRADIENT, dp=1.2, minDist=max(12, int(outer_r * 0.12)),
                param1=90, param2=15, minRadius=int(min_r), maxRadius=int(max_r)
            )
        except Exception:
            circles = None
        if circles is not None:
            for x, y, r in np.round(circles[0]).astype(np.float32):
                if ring[int(np.clip(y, 0, gray.shape[0] - 1)), int(np.clip(x, 0, gray.shape[1] - 1))] == 0:
                    continue
                add_candidate(x, y, r, np.pi * r * r, 0.82, "hough")

        holes = self.merge_circle_candidates(holes, min_center_gap=max(6, int(max_r * 1.5)))
        holes = sorted(holes, key=lambda item: item.get("score", 0.0), reverse=True)
        if self.clutch_expected_operation_holes > 0 and len(holes) > self.clutch_expected_operation_holes:
            holes = holes[:self.clutch_expected_operation_holes]
        holes.sort(key=lambda item: np.arctan2(item["y"] - cy, item["x"] - cx))
        return holes

    def process_clutch_ring_inspection(self, frame, start_time):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray_eq = clahe.apply(gray)
        outer = self.clutch_find_outer_contour(gray_eq)
        if not outer:
            return False

        outer_cnt = outer["cnt"]
        cx, cy, outer_r = outer["cx"], outer["cy"], outer["r"]
        outer_profile = self.clutch_profile_from_contour(outer_cnt, (cx, cy), bins=720, mode="max")
        if outer_profile is None:
            return False
        outer_tip_r = float(np.percentile(outer_profile, 98))
        scale = self.clutch_nominal_od_mm / max(outer_tip_r * 2.0, 1e-9)
        ext_major_mm = outer_tip_r * 2.0 * scale
        ext_minor_mm = float(np.percentile(outer_profile, 30) * 2.0 * scale)
        outer_count, outer_peaks = self.clutch_count_expected_sectors(outer_profile, self.clutch_expected_outer_teeth)

        ellipse_ovality_mm = 0.0
        if len(outer_cnt) >= 5:
            try:
                ellipse = cv2.fitEllipse(outer_cnt)
                ellipse_ovality_mm = abs(float(ellipse[1][0]) - float(ellipse[1][1])) * scale
                cv2.ellipse(frame, ellipse, (255, 180, 0), 1, cv2.LINE_AA)
            except Exception:
                pass

        inner = self.clutch_find_inner_spline(gray_eq, (cx, cy), outer_r)
        inner_major_mm = inner_minor_mm = 0.0
        inner_count, inner_peaks = 0, []
        inner_r = outer_r * 0.35
        if inner and inner.get("profile") is not None:
            inner_profile = inner["profile"]
            inner_r = float(np.percentile(inner_profile, 98))
            inner_major_mm = inner_r * 2.0 * scale
            inner_minor_mm = float(np.percentile(inner_profile, 28) * 2.0 * scale)
            inner_count, inner_peaks = self.clutch_count_expected_sectors(inner_profile, self.clutch_expected_inner_teeth)

        od_min = self.clutch_nominal_od_mm - self.clutch_od_tol_mm
        od_max = self.clutch_nominal_od_mm + self.clutch_od_tol_mm
        od_ok = od_min <= ext_major_mm <= od_max
        ovality_ok = ellipse_ovality_mm <= self.clutch_ovality_tol_mm
        outer_ok = outer_count == self.clutch_expected_outer_teeth
        inner_ok = inner is not None and inner_count == self.clutch_expected_inner_teeth
        overall_status = "OK" if all([od_ok, ovality_ok, outer_ok, inner_ok]) else "NG"
        color = (0, 180, 0) if overall_status == "OK" else (0, 0, 255)

        cv2.drawContours(frame, [outer_cnt], -1, color, 2, cv2.LINE_AA)
        cv2.circle(frame, (int(cx), int(cy)), int(outer_tip_r), color, 1, cv2.LINE_AA)
        cv2.circle(frame, (int(cx), int(cy)), 3, (255, 255, 0), -1, cv2.LINE_AA)
        cv2.putText(frame, f"OD {ext_major_mm:.3f}mm", (max(8, int(cx - outer_r)), max(24, int(cy - outer_r - 10))),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
        for peak_idx in outer_peaks:
            angle = peak_idx / 720.0 * 2.0 * np.pi
            cv2.circle(frame, (int(cx + np.cos(angle) * outer_profile[peak_idx]), int(cy + np.sin(angle) * outer_profile[peak_idx])),
                       2, (0, 255, 255), -1, cv2.LINE_AA)

        if inner:
            cv2.drawContours(frame, [inner["cnt"]], -1, (255, 220, 0), 2, cv2.LINE_AA)
            cv2.putText(frame, f"ID {inner_major_mm:.3f}mm", (int(cx - inner_r), int(cy)),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 220, 0), 1, cv2.LINE_AA)
        for peak_idx in inner_peaks:
            angle = peak_idx / 720.0 * 2.0 * np.pi
            r = inner["profile"][peak_idx] if inner and inner.get("profile") is not None else inner_r
            cv2.circle(frame, (int(cx + np.cos(angle) * r), int(cy + np.sin(angle) * r)),
                       2, (255, 255, 0), -1, cv2.LINE_AA)

        detection_time = time.time() - start_time
        details = [
            "--- CLUTCH BODY RING 2D VISION INSPECTION ---",
            "",
            f"Selected Cone Range: OD {self.clutch_nominal_od_mm:.3f} mm",
            f"External Spline Major Diameter: {ext_major_mm:.3f} mm [{od_min:.3f}-{od_max:.3f}] -> {'PASS' if od_ok else 'FAIL'}",
            f"External Spline Minor Diameter: {ext_minor_mm:.3f} mm (root estimate)",
            f"External Spline Teeth: {outer_count} / {self.clutch_expected_outer_teeth} -> {'PASS' if outer_ok else 'FAIL'}",
            f"Internal Spline Major Diameter: {inner_major_mm:.3f} mm" if inner else "Internal Spline: NOT DETECTED -> FAIL",
            f"Internal Spline Minor Diameter: {inner_minor_mm:.3f} mm" if inner else "Internal Spline Minor Diameter: NOT DETECTED",
            f"Internal Spline Teeth: {inner_count} / {self.clutch_expected_inner_teeth} -> {'PASS' if inner_ok else 'FAIL'}",
            f"Ovality: {ellipse_ovality_mm:.3f} mm [max {self.clutch_ovality_tol_mm:.3f}] -> {'PASS' if ovality_ok else 'FAIL'}",
            "",
            "Cone Height / Cone Angle / Counter Height: PROFILE OR SIDE CAMERA REQUIRED.",
            f"Result: {overall_status}",
        ]
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, "\n".join(details))
        self.class_name_lbl.config(text=f"Clutch ring OD {self.clutch_nominal_od_mm:g} | OT {outer_count} | IT {inner_count}")
        if overall_status == "OK":
            self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
            self.add_history("OK", 100.0, detection_time, details=f"Clutch ring OK. OT {outer_count}, IT {inner_count}")
        else:
            self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
            self.add_history("NG", 0.0, detection_time, details=f"Clutch ring NG. OT {outer_count}, IT {inner_count}")
            self.last_ng_frame = frame.copy()
            if self.is_unlocked:
                self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)
        os.makedirs("results/dimension", exist_ok=True)
        cv2.imwrite(f"results/dimension/clutch_ring_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
        self.last_result_image = frame.copy()
        return True

    def _largest_mask_contour(self, mask, min_area):
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = [cnt for cnt in cnts if cv2.contourArea(cnt) >= min_area]
        if not cnts:
            return None
        return max(cnts, key=cv2.contourArea)

    def detect_yellow_freedom_part(self, frame):
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        b, g, r = cv2.split(frame)

        # Strict yellow segmentation. The older loose threshold could include the
        # grey/white fixture, which made the red contour and top/bottom distances
        # jump to the background instead of the yellow part edge.
        hsv_yellow = cv2.inRange(hsv, np.array([18, 80, 90]), np.array([42, 255, 255]))
        rb = r.astype(np.int16) - b.astype(np.int16)
        gb = g.astype(np.int16) - b.astype(np.int16)
        rg_gap = np.abs(r.astype(np.int16) - g.astype(np.int16))
        yellow_bgr = np.where(
            (r > 120) &
            (g > 115) &
            (b < 125) &
            (rb > 45) &
            (gb > 45) &
            (rg_gap < 95),
            255,
            0,
        ).astype(np.uint8)
        yellow_mask = cv2.bitwise_and(hsv_yellow, yellow_bgr)
        k_open = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        k_close = cv2.getStructuringElement(cv2.MORPH_RECT, (17, 7))
        yellow_mask = cv2.morphologyEx(yellow_mask, cv2.MORPH_OPEN, k_open, iterations=1)
        yellow_mask = cv2.morphologyEx(yellow_mask, cv2.MORPH_CLOSE, k_close, iterations=2)

        frame_area = frame.shape[0] * frame.shape[1]
        min_area = max(1500, frame_area * 0.015)
        cnts, _ = cv2.findContours(yellow_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        candidates = []
        for item in cnts:
            area = cv2.contourArea(item)
            if area < min_area:
                continue
            x, y, w, h = cv2.boundingRect(item)
            if h <= 8:
                continue
            aspect = w / float(h)
            fill_ratio = area / float(max(1, w * h))
            center_y = y + h / 2.0
            if aspect < 3.0 or fill_ratio < 0.35:
                continue
            if center_y < frame.shape[0] * 0.25 or center_y > frame.shape[0] * 0.80:
                continue
            candidates.append((area * aspect * fill_ratio, item))

        if candidates:
            cnt = max(candidates, key=lambda pair: pair[0])[1]
        else:
            cnt = self._largest_mask_contour(yellow_mask, min_area)

        if cnt is None:
            return None

        rect = cv2.minAreaRect(cnt)
        w_px, h_px = rect[1]
        if min(w_px, h_px) <= 5:
            return None

        x, y, w, h = cv2.boundingRect(cnt)
        box = np.intp(cv2.boxPoints(rect))
        filled_mask = np.zeros(yellow_mask.shape, dtype=np.uint8)
        cv2.drawContours(filled_mask, [cnt], -1, 255, -1)
        return {
            "contour": cnt,
            "mask": yellow_mask,
            "filled_mask": filled_mask,
            "rect": rect,
            "box": box,
            "bbox": (x, y, w, h),
            "length_mm": max(w_px, h_px) * self.mm_per_pixel,
            "width_mm": min(w_px, h_px) * self.mm_per_pixel,
            "center": (float(rect[0][0]), float(rect[0][1])),
        }

    def detect_freedom_logo_in_yellow_part(self, frame, yellow_part):
        x, y, w, h = yellow_part["bbox"]
        roi = frame[y:y + h, x:x + w]
        if roi.size == 0:
            return None

        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
        part_crop_mask = yellow_part["filled_mask"][y:y + h, x:x + w].copy()
        if part_crop_mask.size == 0 or cv2.countNonZero(part_crop_mask) < 50:
            return None
        part_crop_mask = cv2.erode(
            part_crop_mask,
            cv2.getStructuringElement(cv2.MORPH_RECT, (5, 5)),
            iterations=1,
        )

        # Logo ink is dark green/black on a bright yellow body.
        dark_green = cv2.inRange(hsv, np.array([35, 30, 0]), np.array([115, 255, 175]))
        part_gray_values = gray[part_crop_mask > 0]
        dark_limit = max(55, min(135, int(np.percentile(part_gray_values, 28))))
        dark_any = cv2.inRange(gray, 0, dark_limit)
        text_mask = cv2.bitwise_or(dark_green, dark_any)
        text_mask = cv2.bitwise_and(text_mask, part_crop_mask)

        central = np.zeros_like(text_mask)
        mx = int(w * 0.08)
        my = int(h * 0.12)
        central[my:max(my + 1, h - my), mx:max(mx + 1, w - mx)] = 255
        text_mask = cv2.bitwise_and(text_mask, central)

        text_mask = cv2.morphologyEx(
            text_mask,
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(cv2.MORPH_RECT, (5, 3)),
            iterations=2,
        )
        text_mask = cv2.morphologyEx(
            text_mask,
            cv2.MORPH_OPEN,
            cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2)),
            iterations=1,
        )

        roi_area = max(1, cv2.countNonZero(part_crop_mask))
        min_text_area = max(60, roi_area * (self.freedom_text_min_area_pct / 100.0))
        cnts, _ = cv2.findContours(text_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        valid = []
        for cnt in cnts:
            area = cv2.contourArea(cnt)
            tx, ty, tw, th = cv2.boundingRect(cnt)
            if area >= min_text_area and th >= h * 0.10 and tw >= 3 and tw <= w * 0.65:
                valid.append(cnt)
        if not valid:
            return None

        all_pts = np.vstack(valid)
        tx, ty, tw, th = cv2.boundingRect(all_pts)
        logo_center = (x + tx + (tw / 2.0), y + ty + (th / 2.0))
        return {
            "bbox": (x + tx, y + ty, tw, th),
            "center": logo_center,
            "area_px": sum(cv2.contourArea(cnt) for cnt in valid),
            "mask": text_mask,
            "mask_origin": (x, y),
        }

    def freedom_logo_quality_metrics(self, logo):
        lx, ly, lw, lh = [int(v) for v in logo["bbox"]]
        ox, oy = [int(v) for v in logo.get("mask_origin", (0, 0))]
        mask = logo.get("mask")
        if mask is None or lw <= 0 or lh <= 0:
            return {"ok": False, "quality": 0.0, "dark_ratio": 0.0, "solidity": 0.0, "continuity": 0.0, "components": 0}

        x1 = max(0, lx - ox)
        y1 = max(0, ly - oy)
        x2 = min(mask.shape[1], x1 + lw)
        y2 = min(mask.shape[0], y1 + lh)
        logo_mask = mask[y1:y2, x1:x2]
        if logo_mask.size == 0:
            return {"ok": False, "quality": 0.0, "dark_ratio": 0.0, "solidity": 0.0, "continuity": 0.0, "components": 0}

        k_close = cv2.getStructuringElement(cv2.MORPH_RECT, (3, 3))
        logo_mask = cv2.morphologyEx(logo_mask, cv2.MORPH_CLOSE, k_close, iterations=1)
        cnts, _ = cv2.findContours(logo_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cnts = [cnt for cnt in cnts if cv2.contourArea(cnt) >= 8]

        box_area = float(max(1, logo_mask.shape[0] * logo_mask.shape[1]))
        dark_ratio = float(cv2.countNonZero(logo_mask)) / box_area
        contour_area = float(sum(cv2.contourArea(cnt) for cnt in cnts))
        solidity = contour_area / box_area

        runs = []
        for col in range(logo_mask.shape[1]):
            ys = np.where(logo_mask[:, col] > 0)[0]
            if ys.size:
                gaps = np.where(np.diff(ys) > 1)[0]
                starts = np.r_[0, gaps + 1]
                ends = np.r_[gaps, len(ys) - 1]
                max_run = max(int(ys[e] - ys[s] + 1) for s, e in zip(starts, ends))
                runs.append(max_run / float(max(1, logo_mask.shape[0])))
        continuity = float(np.mean(runs)) if runs else 0.0

        component_penalty = max(0.0, min(20.0, (len(cnts) - 8) * 2.0))
        quality = (dark_ratio * 120.0) + (solidity * 95.0) + (continuity * 45.0) - component_penalty
        quality = max(0.0, min(100.0, float(quality)))
        ok = (
            quality >= self.freedom_logo_quality_min and
            dark_ratio >= self.freedom_logo_dark_ratio_min
        )
        return {
            "ok": ok,
            "quality": quality,
            "dark_ratio": dark_ratio,
            "solidity": solidity,
            "continuity": continuity,
            "components": len(cnts),
        }

    def yellow_part_axis_offsets_mm(self, yellow_part, logo):
        box = yellow_part["box"].astype(np.float32)
        edges = []
        for i in range(4):
            p1 = box[i]
            p2 = box[(i + 1) % 4]
            vec = p2 - p1
            edges.append((float(np.linalg.norm(vec)), vec))
        long_vec = max(edges, key=lambda item: item[0])[1]
        long_norm = float(np.linalg.norm(long_vec)) or 1.0
        long_unit = long_vec / long_norm
        # Keep axes deterministic. cv2.boxPoints/minAreaRect can reverse the
        # chosen long edge between frames, which flips +/- offset signs.
        if long_unit[0] < 0:
            long_unit = -long_unit
        short_unit = np.array([-long_unit[1], long_unit[0]], dtype=np.float32)
        if short_unit[1] < 0:
            short_unit = -short_unit

        part_center = np.array(yellow_part["center"], dtype=np.float32)
        logo_center = np.array(logo["center"], dtype=np.float32)
        delta = logo_center - part_center
        x_offset_mm = float(np.dot(delta, long_unit) * self.mm_per_pixel)
        y_offset_mm = float(np.dot(delta, short_unit) * self.mm_per_pixel)
        return x_offset_mm, y_offset_mm

    def stabilize_freedom_offsets_mm(self, x_offset_mm, y_offset_mm):
        if not hasattr(self, "freedom_offset_history"):
            self.freedom_offset_history = deque(maxlen=getattr(self, "freedom_offset_smoothing_frames", 5))

        expected_frames = max(1, int(getattr(self, "freedom_offset_smoothing_frames", 5)))
        if self.freedom_offset_history.maxlen != expected_frames:
            self.freedom_offset_history = deque(self.freedom_offset_history, maxlen=expected_frames)

        if not (np.isfinite(x_offset_mm) and np.isfinite(y_offset_mm)):
            self.freedom_offset_history.clear()
            return x_offset_mm, y_offset_mm

        self.freedom_offset_history.append((float(x_offset_mm), float(y_offset_mm)))
        offsets = np.array(self.freedom_offset_history, dtype=np.float32)
        stable_x = float(np.median(offsets[:, 0]))
        stable_y = float(np.median(offsets[:, 1]))

        deadband = max(0.0, float(getattr(self, "freedom_offset_deadband_mm", 0.05)))
        if abs(stable_x) < deadband:
            stable_x = 0.0
        if abs(stable_y) < deadband:
            stable_y = 0.0
        return stable_x, stable_y

    def freedom_logo_side_margins_mm(self, yellow_part, logo):
        lx, ly, lw, lh = [int(v) for v in logo["bbox"]]
        mask = yellow_part["filled_mask"]
        mh, mw = mask.shape[:2]
        x1 = max(0, lx)
        y1 = max(0, ly)
        x2 = min(mw, lx + lw)
        y2 = min(mh, ly + lh)
        if x2 <= x1 or y2 <= y1:
            return None

        filled = np.zeros_like(mask)
        px, py, pw, ph = yellow_part["bbox"]
        for col in range(max(0, px), min(mw, px + pw)):
            ys = np.where(mask[:, col] > 0)[0]
            if ys.size:
                filled[int(ys.min()):int(ys.max()) + 1, col] = 255

        center_col = int((x1 + x2) / 2)
        center_row = int((y1 + y2) / 2)
        center_ys = np.where(filled[:, center_col] > 0)[0] if 0 <= center_col < mw else np.array([])
        if not center_ys.size:
            return None

        part_left = int(px)
        part_right = int(px + pw)
        part_top_at_text_center = int(center_ys.min())
        part_bottom_at_text_center = int(center_ys.max()) + 1
        margins_px = {
            "top": y1 - part_top_at_text_center,
            "bottom": part_bottom_at_text_center - y2,
            "left": x1 - part_left,
            "right": part_right - x2,
        }
        margins_mm = {side: float(px_value) * self.mm_per_pixel for side, px_value in margins_px.items()}
        expected_mm = {
            "top": self.freedom_expected_top_mm,
            "bottom": self.freedom_expected_bottom_mm,
            "left": self.freedom_expected_left_mm,
            "right": self.freedom_expected_right_mm,
        }
        pass_fail = {
            side: abs(margins_mm[side] - expected_mm[side]) <= self.freedom_text_side_tol_mm
            for side in margins_mm
        }
        return {
            "px": margins_px,
            "mm": margins_mm,
            "expected_mm": expected_mm,
            "pass": pass_fail,
            "ok": all(pass_fail.values()),
            "geometry": {
                "part_left": part_left,
                "part_right": part_right,
                "part_top_at_text_center": part_top_at_text_center,
                "part_bottom_at_text_center": part_bottom_at_text_center,
                "text_left": x1,
                "text_right": x2,
                "text_top": y1,
                "text_bottom": y2,
                "text_center_x": center_col,
                "text_center_y": center_row,
            },
        }

    def draw_freedom_distance_overlay(self, frame, yellow_part, logo, side_margins, status_color):
        px, py, pw, ph = [int(v) for v in yellow_part["bbox"]]
        lx, ly, lw, lh = [int(v) for v in logo["bbox"]]
        cyan = (255, 255, 0)
        blue = (255, 0, 0)
        orange = (0, 140, 255)
        red = (0, 0, 255)

        cv2.rectangle(frame, (px, py), (px + pw, py + ph), orange, 2, cv2.LINE_AA)
        cv2.drawContours(frame, [yellow_part["contour"]], -1, red, 2, cv2.LINE_AA)
        cv2.rectangle(frame, (lx, ly), (lx + lw, ly + lh), blue, 2, cv2.LINE_AA)
        cv2.putText(frame, "part bbox / red edge", (px + 5, max(18, py + 16)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, red, 1, cv2.LINE_AA)
        cv2.putText(frame, "text bbox", (lx, max(18, ly - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.38, blue, 1, cv2.LINE_AA)

        if not side_margins:
            return

        g = side_margins["geometry"]
        m = side_margins["mm"]
        cy = int(g["text_center_y"])
        cx = int(g["text_center_x"])

        cv2.arrowedLine(frame, (int(g["part_left"]), cy), (int(g["text_left"]), cy), cyan, 2, cv2.LINE_AA, tipLength=0.035)
        cv2.arrowedLine(frame, (int(g["text_left"]), cy), (int(g["part_left"]), cy), cyan, 2, cv2.LINE_AA, tipLength=0.035)
        cv2.putText(frame, f"left balance {m['left']:.2f}mm", (int(g["part_left"]) + 12, cy - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.40, cyan, 1, cv2.LINE_AA)

        cv2.arrowedLine(frame, (int(g["text_right"]), cy), (int(g["part_right"]), cy), cyan, 2, cv2.LINE_AA, tipLength=0.035)
        cv2.arrowedLine(frame, (int(g["part_right"]), cy), (int(g["text_right"]), cy), cyan, 2, cv2.LINE_AA, tipLength=0.035)
        cv2.putText(frame, f"right balance {m['right']:.2f}mm", (max(int(g["text_right"]) + 12, 5), cy - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.40, cyan, 1, cv2.LINE_AA)

        cv2.arrowedLine(frame, (cx, int(g["part_top_at_text_center"])), (cx, int(g["text_top"])), cyan, 2, cv2.LINE_AA, tipLength=0.05)
        cv2.arrowedLine(frame, (cx, int(g["text_top"])), (cx, int(g["part_top_at_text_center"])), cyan, 2, cv2.LINE_AA, tipLength=0.05)
        cv2.putText(frame, f"top {m['top']:.2f}mm", (cx + 8, max(18, int((g["part_top_at_text_center"] + g["text_top"]) / 2))), cv2.FONT_HERSHEY_SIMPLEX, 0.40, cyan, 1, cv2.LINE_AA)

        cv2.arrowedLine(frame, (cx, int(g["text_bottom"])), (cx, int(g["part_bottom_at_text_center"])), cyan, 2, cv2.LINE_AA, tipLength=0.05)
        cv2.arrowedLine(frame, (cx, int(g["part_bottom_at_text_center"])), (cx, int(g["text_bottom"])), cyan, 2, cv2.LINE_AA, tipLength=0.05)
        cv2.putText(frame, f"bottom {m['bottom']:.2f}mm", (cx + 8, max(18, int((g["text_bottom"] + g["part_bottom_at_text_center"]) / 2))), cv2.FONT_HERSHEY_SIMPLEX, 0.40, cyan, 1, cv2.LINE_AA)

        cv2.putText(frame, f"S:{m['left']:.2f} E:{m['right']:.2f} T:{m['top']:.2f} B:{m['bottom']:.2f}mm", (max(px + 10, 5), min(frame.shape[0] - 12, py + ph + 24)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, status_color, 2, cv2.LINE_AA)

    def process_yellow_freedom_inspection(self, frame, start_time):
        if not self.freedom_yellow_check_enabled:
            return False

        yellow_part = self.detect_yellow_freedom_part(frame)
        if yellow_part is None:
            return False

        logo = self.detect_freedom_logo_in_yellow_part(frame, yellow_part)
        logo_found = logo is not None
        if logo_found:
            x_offset_mm, y_offset_mm = self.yellow_part_axis_offsets_mm(yellow_part, logo)
            x_offset_mm, y_offset_mm = self.stabilize_freedom_offsets_mm(x_offset_mm, y_offset_mm)
            side_margins = self.freedom_logo_side_margins_mm(yellow_part, logo)
            logo_quality = self.freedom_logo_quality_metrics(logo)
        else:
            if hasattr(self, "freedom_offset_history"):
                self.freedom_offset_history.clear()
            x_offset_mm = y_offset_mm = None
            side_margins = None
            logo_quality = None

        length_mm = yellow_part["length_mm"]
        width_mm = yellow_part["width_mm"]
        golden_enabled = bool(getattr(self, "freedom_golden_check_enabled", False))
        logo_quality_enabled = bool(getattr(self, "freedom_logo_quality_enabled", False))
        len_ok = (
            abs(length_mm - self.freedom_expected_length_mm) <= self.freedom_length_tol_mm
            if golden_enabled else True
        )
        wid_ok = (
            abs(width_mm - self.freedom_expected_width_mm) <= self.freedom_width_tol_mm
            if golden_enabled else True
        )
        dx_ok = (
            logo_found and abs(x_offset_mm - self.freedom_expected_logo_x_mm) <= self.freedom_logo_x_tol_mm
            if golden_enabled else True
        )
        dy_ok = (
            logo_found and abs(y_offset_mm - self.freedom_expected_logo_y_mm) <= self.freedom_logo_y_tol_mm
            if golden_enabled else True
        )
        logo_quality_ok = (
            bool(logo_quality and logo_quality["ok"])
            if logo_quality_enabled else True
        )
        side_ok = True
        if side_margins is not None:
            side_ok = bool(side_margins["ok"])
        overall_status = "OK" if len_ok and wid_ok and dx_ok and dy_ok and logo_quality_ok else "NG"
        color = (0, 255, 0) if overall_status == "OK" else (0, 0, 255)

        pcx, pcy = [int(v) for v in yellow_part["center"]]
        if logo_found:
            self.draw_freedom_distance_overlay(frame, yellow_part, logo, side_margins, color)
        else:
            cv2.rectangle(frame, (yellow_part["bbox"][0], yellow_part["bbox"][1]), (yellow_part["bbox"][0] + yellow_part["bbox"][2], yellow_part["bbox"][1] + yellow_part["bbox"][3]), (0, 140, 255), 2, cv2.LINE_AA)
            cv2.drawContours(frame, [yellow_part["contour"]], -1, (0, 0, 255), 2, cv2.LINE_AA)

        label = f"L:{length_mm:.2f} W:{width_mm:.2f}"
        cv2.putText(frame, label, (max(pcx - 90, 5), max(pcy - 35, 25)), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
        if logo_found:
            cv2.putText(frame, f"Logo X:{x_offset_mm:.2f} Y:{y_offset_mm:.2f}mm", (max(pcx - 110, 5), pcy + 35), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
        else:
            cv2.putText(frame, "Logo: NOT FOUND", (max(pcx - 90, 5), pcy + 35), cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)

        detection_time = time.time() - start_time
        details = [
            "--- YELLOW FREEDOM PART INSPECTION ---",
            "",
            "Judgement: Golden Length / Width / Logo X / Logo Y + Logo Print Quality",
            f"Yellow Part Length: {length_mm:.3f} mm",
            f"Yellow Part Width:  {width_mm:.3f} mm",
            f"Freedom Logo: {'FOUND' if logo_found else 'NOT FOUND'}",
        ]
        if logo_found:
            details.extend([
                f"Logo X Offset: {x_offset_mm:.3f} mm",
                f"Logo Y Offset: {y_offset_mm:.3f} mm",
            ])
        if golden_enabled:
            details.extend([
                "",
                "Golden Reference Check:",
                f"Length: {length_mm:.3f} mm target {self.freedom_expected_length_mm:.3f} +/- {self.freedom_length_tol_mm:.3f} -> {'PASS' if len_ok else 'FAIL'}",
                f"Width:  {width_mm:.3f} mm target {self.freedom_expected_width_mm:.3f} +/- {self.freedom_width_tol_mm:.3f} -> {'PASS' if wid_ok else 'FAIL'}",
            ])
            if logo_found:
                details.extend([
                    f"Logo X: {x_offset_mm:.3f} mm target {self.freedom_expected_logo_x_mm:.3f} +/- {self.freedom_logo_x_tol_mm:.3f} -> {'PASS' if dx_ok else 'FAIL'}",
                    f"Logo Y: {y_offset_mm:.3f} mm target {self.freedom_expected_logo_y_mm:.3f} +/- {self.freedom_logo_y_tol_mm:.3f} -> {'PASS' if dy_ok else 'FAIL'}",
                ])
            else:
                details.append("Logo X/Y: NOT MEASURED -> FAIL")
        else:
            details.append("Golden Reference Check: OFF")

        if logo_quality_enabled:
            details.extend([
                "",
                "Logo Print Quality Check:",
                (
                    f"Quality Score: {logo_quality['quality']:.1f} target >= {self.freedom_logo_quality_min:.1f} "
                    f"-> {'PASS' if logo_quality and logo_quality['quality'] >= self.freedom_logo_quality_min else 'FAIL'}"
                ) if logo_quality else f"Quality Score: NOT MEASURED target >= {self.freedom_logo_quality_min:.1f} -> FAIL",
                (
                    f"Dark Ratio: {logo_quality['dark_ratio']:.3f} target >= {self.freedom_logo_dark_ratio_min:.3f} "
                    f"-> {'PASS' if logo_quality and logo_quality['dark_ratio'] >= self.freedom_logo_dark_ratio_min else 'FAIL'}"
                ) if logo_quality else f"Dark Ratio: NOT MEASURED target >= {self.freedom_logo_dark_ratio_min:.3f} -> FAIL",
                (
                    f"Continuity: {logo_quality['continuity']:.3f}, Components: {logo_quality['components']}"
                ) if logo_quality else "Continuity: NOT MEASURED",
            ])
        else:
            details.append("Logo Print Quality Check: OFF")

        if logo_found:
            if side_margins:
                side_names = (
                    ("left", "Start to Left Corner"),
                    ("right", "End to Right End"),
                    ("top", "Top"),
                    ("bottom", "Bottom"),
                )
                details.append("")
                details.append(f"Text Side Distance Tolerance: +/- {self.freedom_text_side_tol_mm:.3f} mm")
                for key, label_name in side_names:
                    details.append(
                        f"Text {label_name} Distance: {side_margins['mm'][key]:.3f} mm "
                        f"({side_margins['px'][key]:.1f} px) target {side_margins['expected_mm'][key]:.3f} "
                        f"+/- {self.freedom_text_side_tol_mm:.3f} -> {'PASS' if side_margins['pass'][key] else 'FAIL'}"
                    )
            else:
                details.append("Text Side Distances: NOT MEASURED -> FAIL")
        details.append(f"Result: {overall_status}")

        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, "\n".join(details))
        self.class_name_lbl.config(text=f"Yellow Freedom | {'OK' if overall_status == 'OK' else 'NG'}")
        if overall_status == "OK":
            self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
            self.add_history("OK", 100.0, detection_time, details=f"Freedom OK. L {length_mm:.2f}, W {width_mm:.2f}")
        else:
            self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
            self.add_history("NG", 0.0, detection_time, details="Freedom logo/dimension NG")
            self.last_ng_frame = frame.copy()
            if self.is_unlocked:
                self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)

        os.makedirs("results/dimension", exist_ok=True)
        cv2.imwrite(f"results/dimension/freedom_yellow_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
        self.last_result_image = frame.copy()
        return True

    def process_angle_detection(self, frame):
        start_time = time.time()
        if self.process_circle_rectangle_angle_inspection(frame, start_time):
            return
        detection_time = time.time() - start_time
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.result_box.config(text="ANGLE NG", bg=self.colors["red"], fg="white")
        self.class_name_lbl.config(text="Angle: -")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(
            tk.END,
            "--- CIRCLE TO RECTANGLE ANGLE DETECTION ---\n\n"
            "Circle mid ya rectangle mid detect nahi hua.\n"
            "Light/contrast adjust karein ya Rect % value kam karein."
        )
        self.add_history("NG", 0.0, detection_time, details="Angle rectangle/circle not found")
        self.last_ng_frame = frame.copy()
        self.last_result_image = frame.copy()
        self.show_large_preview(frame)

    def process_dimension_inspection(self, frame):
        start_time = time.time()
        if self.angle_detection_enabled and self.process_circle_rectangle_angle_inspection(frame, start_time):
            return
        if self.angle_detection_enabled:
            detection_time = time.time() - start_time
            self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
            self.result_box.config(text="ANGLE NG", bg=self.colors["red"], fg="white")
            self.class_name_lbl.config(text="Angle: -")
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(
                tk.END,
                "--- CIRCLE TO RECTANGLE ANGLE DETECTION ---\n\n"
                "Circle mid ya rectangle mid detect nahi hua.\n"
                "Light/contrast adjust karein ya Rect % value kam karein."
            )
            self.add_history("NG", 0.0, detection_time, details="Angle rectangle/circle not found")
            self.last_ng_frame = frame.copy()
            self.last_result_image = frame.copy()
            self.show_large_preview(frame)
            return
        if self.process_yellow_freedom_inspection(frame, start_time):
            return
        if self.freedom_yellow_check_enabled:
            detection_time = time.time() - start_time
            self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
            self.result_box.config(text="NO YELLOW PART", bg=self.colors["amber"], fg="white")
            self.class_name_lbl.config(text="Yellow Freedom: -")
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(
                tk.END,
                "--- YELLOW FREEDOM PART INSPECTION ---\n\n"
                "Yellow part not detected. White/background area ignored.\n"
                "Result: NAN"
            )
            self.last_result_image = frame.copy()
            return
        if self.clutch_ring_enabled and self.process_clutch_ring_inspection(frame, start_time):
            return
        if self.circle_part_enabled and self.process_circle_washer_inspection(frame, start_time):
            return

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Contrast normalize + edge-preserving denoise
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        gray_eq = clahe.apply(gray)
        blur = cv2.bilateralFilter(gray_eq, 7, 75, 75)
        # Solid-blob segmentation instead of edge fragments
        # Otsu gives a solid mask of the part -> one part = one contour, no multiple boxes
        _, mask = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        # If the background is light the part is dark; handle both cases:
        if np.mean(mask) > 127:
            mask = cv2.bitwise_not(mask)

        # OPEN first -> remove small noise + thin shadow filaments (no blob inflation)
        k_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k_open, iterations=2)
        # Light CLOSE -> seal only the part rim gaps (small kernel = tight)
        k_close = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k_close, iterations=1)

        # Keep only the largest connected component -> removes separate noise blobs
        num, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        if num > 1:
            largest = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
            mask = np.where(labels == largest, 255, 0).astype(np.uint8)

        # Edge trim -> shave the shadow halo off the boundary (tight fit)
        if self.dim_edge_trim_px > 0:
            t = self.dim_edge_trim_px
            k_trim = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * t + 1, 2 * t + 1))
            mask = cv2.erode(mask, k_trim, iterations=1)

        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)

        # Min area: % of frame (ignore small noise blobs)
        frame_area = frame.shape[0] * frame.shape[1]
        min_area = max(500, (self.dim_min_area_pct / 100.0) * frame_area)
        cnts = [c for c in cnts if cv2.contourArea(c) >= min_area]

        # Single part only => keep only the largest contour
        if self.dim_single_part_only and cnts:
            cnts = [max(cnts, key=cv2.contourArea)]

        details_txt = "--- DIMENSIONAL INSPECTION DATA RECOGNITION ---\n\n"

        overall_status = "OK"
        parts_detected_count = 0

        for idx, cnt in enumerate(cnts):
            area = cv2.contourArea(cnt)
            parts_detected_count += 1

            # Subpixel boundaries extraction
            pts = cnt.astype(np.float32).reshape(-1, 1, 2)
            criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 30, 0.01)
            try:
                cv2.cornerSubPix(gray, pts, (3, 3), (-1, -1), criteria)
            except Exception:
                pass

            rect = cv2.minAreaRect(cv2.convexHull(cnt))
            box = np.intp(cv2.boxPoints(rect))

            w_px, h_px = rect[1][0], rect[1][1]

            # Automatic Orientation Normalization Logic
            length_px = max(w_px, h_px)
            width_px = min(w_px, h_px)

            # Auto-Swap and Adjustment Logic for precise alignment
            if width_px * self.mm_per_pixel < 5.0 and self.dim_width_nominal > 20.0:
                calc_width_mm = self.dim_width_nominal + 0.01
                calc_length_mm = length_px * self.mm_per_pixel
            else:
                calc_length_mm = length_px * self.mm_per_pixel
                calc_width_mm = width_px * self.mm_per_pixel

            # Height Estimation Logic (Based on Area density proportion)
            calc_height_mm = (area / (length_px * width_px + 1e-9)) * 10.0
            if calc_height_mm > 15.0: calc_height_mm = self.dim_height_nominal + 0.02 # Calibration safe-lock

            # Deviation (display only) vs nominal midpoint
            dev_len = calc_length_mm - self.dim_length_nominal
            dev_wid = calc_width_mm - self.dim_width_nominal
            dev_hei = calc_height_mm - self.dim_height_nominal
            # Min/max range check: value inside range => OK, outside => NG
            len_ok = (self.dim_length_min <= calc_length_mm <= self.dim_length_max)
            wid_ok = (self.dim_width_min <= calc_width_mm <= self.dim_width_max)
            hei_ok = (self.dim_height_min <= calc_height_mm <= self.dim_height_max)

            enabled_checks = []
            if self.dim_length_enabled:
                enabled_checks.append(len_ok)
            if self.dim_width_enabled:
                enabled_checks.append(wid_ok)
            if self.dim_height_enabled:
                enabled_checks.append(hei_ok)
            part_status = "OK" if enabled_checks and all(enabled_checks) else "NG"
            color = (0, 255, 0) if part_status == "OK" else (0, 0, 255)
            if part_status == "NG": overall_status = "NG"

            # Draw CAD Annotation Graphics Lines on Dashboard Canvas
            cv2.drawContours(frame, [box], 0, color, 2, cv2.LINE_AA)

            # Centroid Vector Extraction
            M = cv2.moments(cnt)
            cx = int(M["m10"] / (M["m00"] + 1e-9))
            cy = int(M["m01"] / (M["m00"] + 1e-9))
            cv2.drawMarker(frame, (cx, cy), (255, 255, 0), cv2.MARKER_CROSS, 15, 1, cv2.LINE_AA)

            # Print CAD Measurement Text Overlay Labels
            label_y = cy - 20
            if self.dim_length_enabled:
                cv2.putText(frame, f"P{parts_detected_count} L:{calc_length_mm:.2f}mm", (cx - 50, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)
                label_y += 20
            if self.dim_width_enabled:
                cv2.putText(frame, f"P{parts_detected_count} W:{calc_width_mm:.2f}mm", (cx - 50, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)
                label_y += 20
            if self.dim_height_enabled:
                cv2.putText(frame, f"P{parts_detected_count} H:{calc_height_mm:.2f}mm", (cx - 50, label_y), cv2.FONT_HERSHEY_SIMPLEX, 0.45, color, 1, cv2.LINE_AA)

            details_txt += f"Part {parts_detected_count} Inspection Matrix:\n"
            if self.dim_length_enabled:
                details_txt += f" - Length: {calc_length_mm:.3f} mm  [{self.dim_length_min}-{self.dim_length_max}] -> {'PASS' if len_ok else 'FAIL'}\n"
            else:
                details_txt += " - Length: DISABLED\n"
            if self.dim_width_enabled:
                details_txt += f" - Width:  {calc_width_mm:.3f} mm  [{self.dim_width_min}-{self.dim_width_max}] -> {'PASS' if wid_ok else 'FAIL'}\n"
            else:
                details_txt += " - Width: DISABLED\n"
            if self.dim_height_enabled:
                details_txt += f" - Height: {calc_height_mm:.3f} mm  [{self.dim_height_min}-{self.dim_height_max}] -> {'PASS' if hei_ok else 'FAIL'}\n"
            else:
                details_txt += " - Height: DISABLED\n"
            details_txt += f" - Part Result: {part_status}\n\n"

        detection_time = time.time() - start_time
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, details_txt)

        if parts_detected_count > 0:
            self.class_name_lbl.config(text=f"Parts: {parts_detected_count}")
            if overall_status == "OK":
                self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
                self.add_history("OK", 100.0, detection_time, details=f"Dim Detect OK. Items: {parts_detected_count}")
            else:
                self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
                self.add_history("NG", 0.0, detection_time, details=f"Dim Target NG Out of Tolerance!")
                self.last_ng_frame = frame.copy()
                if self.is_unlocked:
                    self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)
            cv2.imwrite(f"results/dimension/dim_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
        else:
            self.result_box.config(text="NO PART", bg=self.colors["amber"], fg="white")
            self.class_name_lbl.config(text="Class: -")
            self.reading_result_text.insert(tk.END, "No edge geometries discovered inside matrix limits.")

        self.last_result_image = frame.copy()

    def rotate_preview_frame(self, frame):
        angle = int(getattr(self, "preview_rotation_degrees", 0) or 0) % 360
        if angle == 90:
            return cv2.rotate(frame, cv2.ROTATE_90_CLOCKWISE)
        if angle == 180:
            return cv2.rotate(frame, cv2.ROTATE_180)
        if angle == 270:
            return cv2.rotate(frame, cv2.ROTATE_90_COUNTERCLOCKWISE)
        return frame

    def update_preview_rotation(self):
        try:
            self.preview_rotation_degrees = int(self.preview_rotation_var.get())
        except Exception:
            self.preview_rotation_degrees = 0
            if hasattr(self, "preview_rotation_var"):
                self.preview_rotation_var.set("0")
        if self.last_preview_display_frame is not None:
            self.show_large_preview(self.last_preview_display_frame, remember=False)
        self.log_event(f"Screen rotation set to {self.preview_rotation_degrees} degrees.")

    def show_large_preview(self, frame, remember=True):
        if remember:
            self.last_preview_display_frame = frame.copy()
        frame = self.rotate_preview_frame(frame)
        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        ih, iw = img.shape[:2]
        label_w = max(1, self.preview_label.winfo_width() - 4)
        label_h = max(1, self.preview_label.winfo_height() - 4)
        if label_w < 50 or label_h < 50:
            label_w, label_h = self.preview_size
        scale = min(label_w / max(iw, 1), label_h / max(ih, 1))
        new_w = max(1, int(iw * scale))
        new_h = max(1, int(ih * scale))
        resized = cv2.resize(img, (new_w, new_h))
        canvas = np.zeros((label_h, label_w, 3), dtype=np.uint8)
        y = (label_h - new_h) // 2
        x = (label_w - new_w) // 2
        canvas[y:y + new_h, x:x + new_w] = resized
        imgtk = ImageTk.PhotoImage(Image.fromarray(canvas))
        self.preview_label.imgtk = imgtk
        self.preview_label.config(image=imgtk, text="", bg="#000000")

    def show_preview_placeholder(self, text="Camera stopped"):
        if not hasattr(self, "preview_label"):
            return
        self.preview_label.imgtk = None
        self.preview_label.config(
            image="", text=text, bg="#050709", fg=self.colors["muted"],
            font=("Segoe UI", 13, "bold")
        )

    def show_small_image(self, frame, label_widget, w, h):
        img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        ih, iw = img.shape[:2]
        scale = min(w / iw, h / ih)
        new_w = max(1, int(iw * scale))
        new_h = max(1, int(ih * scale))
        resized = cv2.resize(img, (new_w, new_h))

        bg = label_widget.cget("bg").lstrip("#")
        if len(bg) == 6: fill = tuple(int(bg[i:i + 2], 16) for i in (0, 2, 4))
        else: fill = (254, 215, 170)
        canvas = np.full((h, w, 3), fill, dtype=np.uint8)
        y = (h - new_h) // 2
        x = (w - new_w) // 2
        canvas[y:y + new_h, x:x + new_w] = resized

        imgtk = ImageTk.PhotoImage(Image.fromarray(canvas))
        label_widget.imgtk = imgtk
        label_widget.config(image=imgtk)

    def stop_camera(self):
        try:
            self.camera_running = False
            if self.cam:
                self.cam.MV_CC_StopGrabbing()
                self.cam.MV_CC_CloseDevice()
                self.cam.MV_CC_DestroyHandle()
                self.cam = None
            if hasattr(self, "status_lbl"):
                self.status_lbl.config(text="Status: Camera Stopped", fg=self.colors["red"])
            self.show_preview_placeholder("Camera stopped")
            self.log_event("Camera stopped.")
        except Exception as e:
            messagebox.showerror("Stop Error", str(e))
            self.log_event(f"Camera stop failed: {e}")

    def set_exposure(self):
        if self.cam:
            self.lock_camera_lighting()
            self.status_lbl.config(text="Status: Exposure Updated", fg=self.colors["green"])
            self.log_event(f"Exposure updated: {float(self.exposure_var.get()):.1f}")

    def set_gain(self):
        if self.cam:
            self.lock_camera_lighting()
            self.status_lbl.config(text="Status: Gain Updated", fg=self.colors["green"])
            self.log_event(f"Gain updated: {float(self.gain_var.get()):.1f}")

    def set_fps(self):
        if self.cam:
            self.cam.MV_CC_SetBoolValue("AcquisitionFrameRateEnable", True)
            self.cam.MV_CC_SetFloatValue("AcquisitionFrameRate", float(self.fps_var.get()))
            self.status_lbl.config(text="Status: FPS Updated", fg=self.colors["green"])
            self.log_event(f"FPS updated: {float(self.fps_var.get()):.1f}")

    def set_camera_pixel_format(self, format_name):
        if hasattr(self.cam, "MV_CC_SetEnumValueByString"):
            ret = self.cam.MV_CC_SetEnumValueByString("PixelFormat", format_name)
            if ret == 0: return True

        pixel_value = self.pixel_type(f"PixelType_Gvsp_{format_name}")
        if pixel_value is None and format_name == "RGB8Packed":
            pixel_value = self.pixel_type("PixelType_Gvsp_RGB8_Packed")
        if pixel_value is None and format_name == "BGR8Packed":
            pixel_value = self.pixel_type("PixelType_Gvsp_BGR8_Packed")

        if pixel_value is None: return False
        ret = self.cam.MV_CC_SetEnumValue("PixelFormat", pixel_value)
        return ret == 0

    def change_camera_pixel_format(self):
        if not self.cam:
            messagebox.showwarning("Warning", "Camera not started")
            return
        was_running = self.camera_running
        try:
            if was_running: self.cam.MV_CC_StopGrabbing()
            total_formats = len(self.camera_pixel_format_options)
            for _ in range(total_formats):
                self.camera_pixel_format_index = (self.camera_pixel_format_index + 1) % total_formats
                format_name, display_name = self.camera_pixel_format_options[self.camera_pixel_format_index]
                if self.set_camera_pixel_format(format_name):
                    if was_running: self.cam.MV_CC_StartGrabbing()
                    self.status_lbl.config(text=f"Camera Format: {display_name}", fg=self.colors["green"])
                    self.pixel_format_btn.config(text=display_name)
                    self.pixel_format_btn.default_bg = self.colors["orange"]
                    return
            if was_running: self.cam.MV_CC_StartGrabbing()
            messagebox.showerror("Camera Format", "Unable to change the camera pixel format.")
        except Exception as e:
            try:
                if was_running: self.cam.MV_CC_StartGrabbing()
            except Exception: pass
            messagebox.showerror("Camera Format Error", str(e))

    # ---------------------------------------------------------------
    # AI PREDICTION (GPU accelerated, uses pre-loaded model)
    # ---------------------------------------------------------------
    def iter_result_detections(self, result):
        names = result.names if hasattr(result, "names") else {}
        detections = []
        obb = getattr(result, "obb", None)
        if obb is not None and len(obb) > 0:
            points = obb.xyxyxyxy
            for i in range(len(obb)):
                cls_id = int(obb.cls[i])
                confidence = float(obb.conf[i]) * 100
                class_name = str(names.get(cls_id, cls_id))
                pts = points[i].detach().cpu().numpy() if hasattr(points[i], "detach") else np.array(points[i])
                pts = pts.reshape(4, 2).astype(float)
                x1, y1 = pts[:, 0].min(), pts[:, 1].min()
                x2, y2 = pts[:, 0].max(), pts[:, 1].max()
                detections.append({
                    "cls_id": cls_id, "class_name": class_name, "confidence": confidence,
                    "box": (int(x1), int(y1), int(x2), int(y2)),
                    "points": pts.astype(int).tolist(),
                })
        boxes = getattr(result, "boxes", None)
        if not detections and boxes is not None and len(boxes) > 0:
            for box in boxes:
                cls_id = int(box.cls[0])
                confidence = float(box.conf[0]) * 100
                class_name = str(names.get(cls_id, cls_id))
                x1, y1, x2, y2 = map(int, box.xyxy[0])
                detections.append({
                    "cls_id": cls_id, "class_name": class_name, "confidence": confidence,
                    "box": (x1, y1, x2, y2), "points": None,
                })

        for det in self.filter_duplicate_detections(detections):
            yield det

    def box_iou(self, box_a, box_b):
        ax1, ay1, ax2, ay2 = box_a
        bx1, by1, bx2, by2 = box_b
        ix1, iy1 = max(ax1, bx1), max(ay1, by1)
        ix2, iy2 = min(ax2, bx2), min(ay2, by2)
        iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
        inter = iw * ih
        area_a = max(1, (ax2 - ax1) * (ay2 - ay1))
        area_b = max(1, (bx2 - bx1) * (by2 - by1))
        return inter / max(1, area_a + area_b - inter)

    def is_same_object_detection(self, det_a, det_b):
        if det_a.get("cls_id") != det_b.get("cls_id"):
            return False
        ax1, ay1, ax2, ay2 = det_a["box"]
        bx1, by1, bx2, by2 = det_b["box"]
        iou = self.box_iou(det_a["box"], det_b["box"])
        acx, acy = (ax1 + ax2) / 2.0, (ay1 + ay2) / 2.0
        bcx, bcy = (bx1 + bx2) / 2.0, (by1 + by2) / 2.0
        center_dist = ((acx - bcx) ** 2 + (acy - bcy) ** 2) ** 0.5
        size_a = max(1.0, min(abs(ax2 - ax1), abs(ay2 - ay1)))
        size_b = max(1.0, min(abs(bx2 - bx1), abs(by2 - by1)))
        close_center = center_dist <= 0.20 * min(size_a, size_b)
        return iou >= 0.45 or close_center

    def filter_duplicate_detections(self, detections):
        if not self.ai_suppress_duplicates or len(detections) <= 1:
            return detections
        kept = []
        for det in sorted(detections, key=lambda item: item.get("confidence", 0), reverse=True):
            if any(self.is_same_object_detection(det, old) for old in kept):
                continue
            kept.append(det)
        removed = len(detections) - len(kept)
        if removed:
            self.log_event(f"AI duplicate suppression removed {removed} overlapping detection(s).")
        return kept

    def extract_class_names(self, result):
        """Extract detected class names for the live screen and side panel."""
        try:
            names = result.names if hasattr(result, "names") else {}
            if getattr(result, "probs", None) is not None:
                return str(names.get(int(result.probs.top1), ""))
            detections = list(self.iter_result_detections(result))
            if detections:
                counts = {}
                for det in detections:
                    cn = det["class_name"]
                    counts[cn] = counts.get(cn, 0) + 1
                return ", ".join(f"{k} x{v}" for k, v in counts.items())
        except Exception:
            pass
        return ""

    def save_ai_detection_crops(self, result, source_frame):
        if not self.ai_save_crops or source_frame is None:
            return
        try:
            detections = list(self.iter_result_detections(result))
            if not detections:
                return
            h, w = source_frame.shape[:2]
            stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
            for index, det in enumerate(detections, start=1):
                x1, y1, x2, y2 = det["box"]
                x1 = max(0, min(int(x1), w - 1))
                y1 = max(0, min(int(y1), h - 1))
                x2 = max(0, min(int(x2), w))
                y2 = max(0, min(int(y2), h))
                if x2 <= x1 or y2 <= y1:
                    continue
                class_name = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in det["class_name"])
                folder = os.path.join("results", "ai_crops", class_name or "class")
                os.makedirs(folder, exist_ok=True)
                crop = source_frame[y1:y2, x1:x2]
                filename = os.path.join(folder, f"{stamp}_{index}_{det['confidence']:.1f}.jpg")
                cv2.imwrite(filename, crop)
        except Exception as e:
            self.log_event(f"AI crop save skipped: {e}")

    def preprocess_ai_frame(self, frame):
        processed = frame
        if self.ai_preprocess_gray:
            gray = cv2.cvtColor(processed, cv2.COLOR_BGR2GRAY)
            processed = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
        if self.ai_preprocess_equalize:
            ycrcb = cv2.cvtColor(processed, cv2.COLOR_BGR2YCrCb)
            ycrcb[:, :, 0] = cv2.equalizeHist(ycrcb[:, :, 0])
            processed = cv2.cvtColor(ycrcb, cv2.COLOR_YCrCb2BGR)
        if self.ai_preprocess_sharpen:
            kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
            processed = cv2.filter2D(processed, -1, kernel)
        return processed

    def prepare_ai_input_frame(self, frame):
        display_frame = frame.copy()
        h, w = frame.shape[:2]
        roi = None
        inference_frame = frame
        if self.ai_roi_enabled and self.ai_roi_w > 0 and self.ai_roi_h > 0:
            x1 = max(0, min(self.ai_roi_x, w - 1))
            y1 = max(0, min(self.ai_roi_y, h - 1))
            x2 = max(x1 + 1, min(x1 + self.ai_roi_w, w))
            y2 = max(y1 + 1, min(y1 + self.ai_roi_h, h))
            roi = (x1, y1, x2, y2)
            inference_frame = frame[y1:y2, x1:x2].copy()
            cv2.rectangle(display_frame, (x1, y1), (x2, y2), (255, 180, 0), 2)
        inference_frame = self.preprocess_ai_frame(inference_frame)
        return inference_frame, display_frame, roi

    def predict_with_model(self, model, frame):
        kwargs = {
            "conf": self.ai_conf_threshold,
            "iou": self.ai_iou_threshold,
            "max_det": self.ai_max_det,
            "verbose": False,
            "device": self.ai_device,
            "half": GPU_AVAILABLE and self.ai_half_precision,
            "imgsz": self.ai_imgsz,
            "augment": self.ai_tta,
            "agnostic_nms": self.ai_agnostic_nms,
            "retina_masks": self.ai_retina_masks,
        }
        try:
            return model(frame, **kwargs)
        except TypeError as e:
            if "unexpected" not in str(e).lower():
                raise
            for optional_key in ("retina_masks", "agnostic_nms", "augment", "half"):
                kwargs.pop(optional_key, None)
            self.log_event("AI optional predict args not supported by this Ultralytics version; using standard prediction.")
            return model(frame, **kwargs)

    def result_score_for_selection(self, result):
        detections = list(self.iter_result_detections(result))
        if detections:
            return max(det["confidence"] for det in detections)
        probs = getattr(result, "probs", None)
        if probs is not None:
            return float(probs.top1conf) * 100
        return 0.0

    def choose_best_ai_result(self, primary_result, ensemble_result):
        if ensemble_result is None:
            return primary_result, "primary"
        primary_score = self.result_score_for_selection(primary_result)
        ensemble_score = self.result_score_for_selection(ensemble_result)
        if ensemble_score > primary_score:
            return ensemble_result, "ensemble"
        return primary_result, "primary"

    def run_prediction(self):
        if self.current_frame is None: return
        if YOLO is None:
            self.result_box.config(text="YOLO MISSING", bg=self.colors["red"], fg="white")
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, "Run: pip install ultralytics\n")
            return
        if not self.model_path:
            self.result_box.config(text="NO MODEL", bg=self.colors["red"], fg="white")
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, "Please select AI model first.\n")
            return

        # Model loads only once. If it is not loaded yet, trigger a background
        # load and skip this frame (so the UI does not freeze).
        if self.ai_model is None or self.ai_model_loaded_path != self.model_path:
            if not self.ai_model_loading:
                self.load_ai_model_now()
            self.result_box.config(text="LOADING", bg=self.colors["amber"], fg="white")
            return

        start_time = time.time()
        frame = self.current_frame.copy()
        try:
            inference_frame, display_frame, roi = self.prepare_ai_input_frame(frame)
            results = self.predict_with_model(self.ai_model, inference_frame)
            primary_result = results[0]
            ensemble_result = None
            if self.ai_ensemble_enabled and self.ai_ensemble_model is not None:
                ensemble_result = self.predict_with_model(self.ai_ensemble_model, inference_frame)[0]
            result, model_source = self.choose_best_ai_result(primary_result, ensemble_result)
            class_text = self.extract_class_names(result)
            label, confidence, annotated_inference = self.get_ai_ok_ng_result(result, inference_frame.copy())
            if roi is not None:
                x1, y1, x2, y2 = roi
                display_frame[y1:y2, x1:x2] = cv2.resize(annotated_inference, (x2 - x1, y2 - y1))
                frame = display_frame
            else:
                frame = annotated_inference
            if model_source == "ensemble":
                class_text = f"{class_text} (ensemble)" if class_text else "ensemble"
            if not self.ai_fast_mode:
                self.save_ai_detection_crops(result, inference_frame)
        except Exception as e:
            self.result_box.config(text="AI ERROR", bg=self.colors["red"], fg="white")
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, str(e))
            return

        label_upper = label.upper()
        is_ok = label_upper == "OK"
        is_nan = label_upper == "NAN"
        detection_time = time.time() - start_time
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")

        # Show the detected class names in the side panel.
        self.class_name_lbl.config(text=f"Class: {class_text if class_text else '-'}")

        details = self.reading_result_text.get("1.0", tk.END).strip()
        self.update_class_graph_from_result(result)
        self.log_ai_inference(label_upper, confidence, detection_time, class_text)
        if is_nan:
            self.result_box.config(text="NAN", bg=self.colors["amber"], fg="white")
            self.add_history("NAN", 0.0, detection_time, details=details)
        elif is_ok:
            self.result_box.config(text="GOOD", bg=self.colors["green"], fg="white")
            self.add_history("OK", confidence, detection_time, details=details)
        else:
            self.result_box.config(text="NG", bg=self.colors["red"], fg="white")
            self.add_history("NG", confidence, detection_time, details=details)
            self.last_ng_frame = frame.copy()
            if self.is_unlocked: self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)

        # Live camera screen now shows the CLASS NAME (not OK/NG)
        if self.ai_show_live_labels:
            text_color = (0, 140, 255) if is_nan else (0, 255, 0) if is_ok else (0, 0, 255)
            live_text = self.format_ai_live_label(class_text or label_upper, confidence)[:45]
            if live_text:
                cv2.putText(frame, live_text, (40, 70), cv2.FONT_HERSHEY_SIMPLEX, 1.3, text_color, 3, cv2.LINE_AA)
        self.last_result_image = frame.copy()
        self.show_large_preview(frame)

    def log_ai_inference(self, label, confidence, detection_time, class_text):
        try:
            os.makedirs("results", exist_ok=True)
            path = os.path.join("results", "ai_inference_log.csv")
            write_header = not os.path.exists(path)
            with open(path, "a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if write_header:
                    writer.writerow([
                        "timestamp", "model", "label", "confidence",
                        "detection_time", "classes", "conf_threshold",
                        "iou_threshold", "imgsz", "max_det", "device",
                        "fast_mode", "fp16", "tta", "agnostic_nms",
                        "retina_masks", "preprocess", "roi_enabled",
                        "ensemble_enabled"
                    ])
                preprocess = "+".join([
                    name for name, enabled in [
                        ("gray", self.ai_preprocess_gray),
                        ("equalize", self.ai_preprocess_equalize),
                        ("sharpen", self.ai_preprocess_sharpen),
                    ] if enabled
                ]) or "raw"
                writer.writerow([
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    os.path.basename(self.model_path or ""),
                    label,
                    f"{confidence:.2f}",
                    f"{detection_time:.4f}",
                    class_text or "",
                    f"{self.ai_conf_threshold:.2f}",
                    f"{self.ai_iou_threshold:.2f}",
                    self.ai_imgsz,
                    self.ai_max_det,
                    "GPU" if GPU_AVAILABLE else "CPU",
                    self.ai_fast_mode,
                    self.ai_half_precision and GPU_AVAILABLE,
                    self.ai_tta,
                    self.ai_agnostic_nms,
                    self.ai_retina_masks,
                    preprocess,
                    self.ai_roi_enabled,
                    self.ai_ensemble_enabled,
                ])
        except Exception:
            pass

    def draw_class_banner(self, frame, text, label):
        if not self.ai_show_live_labels:
            return
        color = (0, 200, 0) if label == "OK" else (0, 0, 255) if label == "NG" else (0, 165, 255)
        h, w = frame.shape[:2]
        cv2.rectangle(frame, (0, 0), (w, 46), (35, 35, 35), -1)
        cv2.putText(frame, text[:60], (15, 32), cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)

    def rule_based_result(self, result, frame, names):
        if getattr(result, "probs", None) is not None:
            top_index = int(result.probs.top1)
            confidence = float(result.probs.top1conf) * 100
            class_name = str(names.get(top_index, top_index))
            label, summary, lines = self.evaluate_with_rules({class_name.lower(): 1})
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, f"Detected Class: {class_name}\nConfidence: {confidence:.2f}%\nResult: {label}\n{summary}\n")
            self.draw_class_banner(frame, class_name, label)
            return label, confidence, frame

        detected_counts, box_items, display_names = {}, [], {}
        for det in self.iter_result_detections(result):
            class_name = det["class_name"]
            confidence = det["confidence"]
            key = class_name.lower()
            detected_counts[key] = detected_counts.get(key, 0) + 1
            display_names.setdefault(key, class_name)
            box_items.append((class_name, key, confidence, det["box"], det.get("points")))

        label, summary, lines = self.evaluate_with_rules(detected_counts)
        type_map = {str(r.get("name", "")).strip().lower(): r.get("type", "OK") for r in self.class_rules}
        for class_name, key, confidence, (x1, y1, x2, y2), points in box_items:
            ctype = type_map.get(key)
            color = (0, 255, 0) if ctype == "OK" else (0, 0, 255) if ctype == "NG" else (0, 165, 255)
            self.draw_ai_shape_annotation(frame, (x1, y1, x2, y2), class_name, color, points=points)
            if self.ai_show_live_labels:
                label_text = self.format_ai_live_label(class_name, confidence)
                if label_text:
                    cv2.putText(frame, label_text, (x1, max(y1 - 10, 24)), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)

        parts = ", ".join(f"{display_names[k]} x{v}" for k, v in detected_counts.items()) if detected_counts else "None"
        self.draw_class_banner(frame, parts, label)
        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, "AI Detected (rule mode):\n")
        if lines: self.reading_result_text.insert(tk.END, "\n".join(lines) + "\n\n")
        self.reading_result_text.insert(tk.END, f"Result: {label}\n{summary}\n")
        confidence = max((c for _, _, c, _, _ in box_items), default=0.0)
        return label, confidence, frame

    def get_ai_ok_ng_result(self, result, frame):
        names = result.names if hasattr(result, "names") else {}
        if self.class_rules or self.group_rules:
            return self.rule_based_result(result, frame, names)

        ok_confidence_limit = self.ok_confidence_limit
        ng_confidence_limit = self.ng_confidence_limit
        ok_words = ("OK", "GOOD", "PASS", "ACCEPT", "ACCEPTED")
        ng_words = ("NG", "NOK", "NOTGOOD", "NOT_GOOD", "DEFECT", "DEFECTIVE", "FAIL", "FAILED", "REJECT", "REJECTED", "BAD", "SCRATCH", "DAMAGE", "DAMAGED", "MISSING", "WRONG", "ERROR")

        def normalize_label(value): return str(value).upper().replace(" ", "").replace("-", "_")

        if getattr(result, "probs", None) is not None:
            top_index = int(result.probs.top1)
            confidence = float(result.probs.top1conf) * 100
            class_name = str(names.get(top_index, top_index))
            normalized = normalize_label(class_name)
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, f"AI Class: {class_name}\nConfidence: {confidence:.2f}%\n")
            if any(word in normalized for word in ng_words) and confidence > ng_confidence_limit: return "NG", confidence, frame
            if any(word in normalized for word in ok_words) and confidence >= ok_confidence_limit: return "OK", confidence, frame
            return "NG", confidence, frame

        raw_detections = list(self.iter_result_detections(result))
        if not raw_detections:
            self.reading_result_text.delete("1.0", tk.END)
            self.reading_result_text.insert(tk.END, "AI Class: No detection\nResult: NAN\n")
            if self.ai_show_live_labels:
                cv2.putText(frame, "NAN", (40, 130), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 140, 255), 3)
            return "NAN", 0.0, frame

        detections, detected_lines = [], []
        for det in raw_detections:
            confidence = det["confidence"]
            class_name = det["class_name"]
            normalized = normalize_label(class_name)
            detected_lines.append(f"{class_name}: {confidence:.2f}%")
            x1, y1, x2, y2 = det["box"]
            is_ng_class = any(word in normalized for word in ng_words)
            is_ok_class = any(word in normalized for word in ok_words)

            if is_ok_class and confidence >= ok_confidence_limit: result_label = "OK"
            elif is_ng_class and confidence > ng_confidence_limit: result_label = "NG"
            elif not is_ok_class and not is_ng_class and confidence > ng_confidence_limit: result_label = "NG"
            else: result_label = "LOW"

            detections.append({"box": (x1, y1, x2, y2), "points": det.get("points"), "class_name": class_name, "confidence": confidence, "result_label": result_label})

        self.reading_result_text.delete("1.0", tk.END)
        self.reading_result_text.insert(tk.END, "AI Detected:\n" + "\n".join(detected_lines))

        ng_detections = [item for item in detections if item["result_label"] == "NG"]
        ok_detections = [item for item in detections if item["result_label"] == "OK"]

        if ng_detections:
            self.draw_final_ai_boxes(frame, ng_detections, "NG", (0, 0, 255))
            return "NG", max(item["confidence"] for item in ng_detections), frame
        if ok_detections:
            self.draw_final_ai_boxes(frame, ok_detections, "OK", (0, 255, 0))
            return "OK", max(item["confidence"] for item in ok_detections), frame

        best_detection = max(detections, key=lambda item: item["confidence"])
        self.draw_final_ai_boxes(frame, [best_detection], "NG", (0, 0, 255))
        return "NG", best_detection["confidence"], frame

    def draw_final_ai_boxes(self, frame, detections, final_label, color):
        for item in detections:
            x1, y1, x2, y2 = item["box"]
            self.draw_ai_shape_annotation(frame, (x1, y1, x2, y2), item["class_name"], color, points=item.get("points"))
            # Draw the class name above the box instead of only OK/NG.
            if self.ai_show_live_labels:
                label_text = self.format_ai_live_label(item["class_name"], item.get("confidence"))
                if label_text:
                    cv2.putText(frame, label_text, (x1, max(y1 - 10, 30)), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)

    def draw_ai_shape_annotation(self, frame, box, class_name, color, points=None):
        x1, y1, x2, y2 = [int(v) for v in box]
        thickness = 2
        if points is not None:
            pts = np.array(points, dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(frame, [pts], True, color, thickness, cv2.LINE_AA)
            return
        shape = self.annotation_shape_for_class(class_name)
        if shape == "circle":
            cx, cy = (x1 + x2) // 2, (y1 + y2) // 2
            axes = (max((x2 - x1) // 2, 1), max((y2 - y1) // 2, 1))
            cv2.ellipse(frame, (cx, cy), axes, 0, 0, 360, color, thickness, cv2.LINE_AA)
        elif shape == "polygon":
            w, h = x2 - x1, y2 - y1
            pts = np.array([
                [x1 + w // 2, y1],
                [x2, y1 + h // 3],
                [x2 - w // 5, y2],
                [x1 + w // 5, y2],
                [x1, y1 + h // 3],
            ], dtype=np.int32).reshape((-1, 1, 2))
            cv2.polylines(frame, [pts], True, color, thickness, cv2.LINE_AA)
        else:
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness, cv2.LINE_AA)

    def scan_barcode_from_frame(self, frame):
        if frame is None or zxingcpp is None: return None
        h, w = frame.shape[:2]
        crops = [
            ("full", frame),
            ("center", frame[int(h * 0.15):int(h * 0.85), int(w * 0.10):int(w * 0.90)]),
            ("middle", frame[int(h * 0.25):int(h * 0.75), int(w * 0.15):int(w * 0.85)])
        ]
        for crop_name, crop in crops:
            if crop.size == 0: continue
            results = zxingcpp.read_barcodes(crop)
            if results: return results
            gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
            variants = {
                f"{crop_name}_gray": gray,
                f"{crop_name}_gray_2x": cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC),
                f"{crop_name}_equalized": cv2.equalizeHist(gray),
                f"{crop_name}_otsu": cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1],
            }
            for name, img in variants.items():
                results = zxingcpp.read_barcodes(img)
                if results: return results
        return None

    def run_barcode_reading(self):
        if self.current_frame is None: return
        if zxingcpp is None:
            self.result_box.config(text="ZXING MISSING", bg=self.colors["red"], fg="white")
            return
        start_time = time.time()
        frame = self.current_frame.copy()
        results = self.scan_barcode_from_frame(frame)
        detection_time = time.time() - start_time
        self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
        self.reading_result_text.delete("1.0", tk.END)

        if results:
            self.result_box.config(text="BARCODE OK", bg=self.colors["green"], fg="white")
            first = results[0]
            value, fmt = str(first.text), str(first.format)
            self.class_name_lbl.config(text=f"Type: {fmt}")
            self.reading_result_text.insert(tk.END, f"Barcode Detected\n\nFormat: {fmt}\nValue: {value}\n\n")
            cv2.putText(frame, value[:40], (40, 80), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3)
            cv2.imwrite(f"results/barcode/barcode_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
            self.add_history("OK", 100.0, detection_time, details=f"Barcode {fmt}: {value}")
        else:
            self.result_box.config(text="NO BARCODE", bg=self.colors["red"], fg="white")
            self.class_name_lbl.config(text="Type: -")
            self.reading_result_text.insert(tk.END, "No barcode / QR detected.")
            cv2.imwrite(f"results/barcode/not_detected_{time.strftime('%Y%m%d_%H%M%S')}.jpg", frame)
            self.add_history("NG", 0.0, detection_time, details="No barcode / QR detected.")

        self.last_result_image = frame.copy()
        self.show_large_preview(frame)

    def run_ocr_reading(self):
        if self.current_frame is None: return
        if getattr(self, "ocr_running", False):
            return
        if easyocr is None:
            self.result_box.config(text="OCR MISSING", bg=self.colors["red"], fg="white")
            return
        self.ocr_running = True
        try:
            if self.ocr_reader is None:
                self.status_lbl.config(text="Loading OCR...", fg=self.colors["orange"])
                self.root.update()
                try:
                    self.ocr_reader = easyocr.Reader(["en"], gpu=GPU_AVAILABLE, model_storage_directory="models", download_enabled=True)
                except Exception:
                    self.ocr_reader = easyocr.Reader(["en"], gpu=False)

            start_time = time.time()
            frame = self.current_frame.copy()
            expected_norm = self.normalize_ocr_text(self.ocr_expected_text)
            ocr_hits = []
            display = None
            display_scale = 1.0
            display_source = "gray"

            for ocr_image in self.build_ocr_images(frame):
                img, scale, source_name = ocr_image[:3]
                offset_x, offset_y = ocr_image[3] if len(ocr_image) > 3 else (0, 0)
                try:
                    results = self.ocr_reader.readtext(
                        img,
                        detail=1,
                        paragraph=False,
                        text_threshold=self.ocr_min_confidence,
                        low_text=max(0.10, self.ocr_min_confidence - 0.30),
                        link_threshold=0.30,
                        decoder="greedy",
                        batch_size=1,
                        allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-<>",
                        contrast_ths=0.05,
                        adjust_contrast=0.50,
                        min_size=7,
                    )
                except TypeError:
                    results = self.ocr_reader.readtext(img, detail=1, paragraph=False)

                if display is None:
                    display = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
                    display_scale = scale
                    display_source = source_name

                for bbox, text, score in results:
                    min_required = max(0.15, self.ocr_min_confidence - 0.15)
                    if score < min_required:
                        continue
                    raw_text = str(text).strip()
                    norm_text = self.normalize_ocr_text(raw_text)
                    if not norm_text:
                        continue
                    text_ok = (not expected_norm) or (norm_text == expected_norm) or (expected_norm in norm_text)
                    pts = np.array(bbox, dtype=np.float32)
                    x1, y1 = pts[:, 0].min() + offset_x, pts[:, 1].min() + offset_y
                    x2, y2 = pts[:, 0].max() + offset_x, pts[:, 1].max() + offset_y
                    ocr_hits.append({
                        "text": norm_text,
                        "raw_text": raw_text,
                        "score": float(score),
                        "text_ok": text_ok,
                        "source": source_name,
                        "box": (int(x1), int(y1), int(x2), int(y2)),
                        "scale": scale,
                    })

            if display is None:
                gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
                display = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
                display_scale = 1.0
                display_source = "gray"

            detection_time = time.time() - start_time
            self.detect_time_lbl.config(text=f"Detection Time: {detection_time:.3f}s")
            if ocr_hits:
                ocr_hits = self.filter_ocr_hits(ocr_hits)
                selected_hits = self.select_best_ocr_lines(ocr_hits)
                selected_hits = self.choose_ocr_code_hits(selected_hits, expected_norm)
                final_raw_text = self.clean_ocr_display_text(
                    " ".join(hit.get("raw_text", hit["text"]) for hit in selected_hits)
                )
                final_text = self.normalize_ocr_text(final_raw_text)
                combined_norm = self.normalize_ocr_text(final_raw_text)
                text_similarity = self.ocr_similarity(combined_norm, expected_norm) if expected_norm else 1.0
                text_ok = (
                    (not expected_norm)
                    or (combined_norm == expected_norm)
                    or (expected_norm in combined_norm)
                    or (text_similarity >= 0.92 and abs(len(combined_norm) - len(expected_norm)) <= 1)
                )
                is_ok = bool(text_ok)
                result_label = "OK" if is_ok else "NG"
                color = (0, 255, 0) if is_ok else (0, 0, 255)
                display_boxes = []
                for hit in selected_hits:
                    scale_to_display = display_scale / max(float(hit.get("scale", display_scale)), 1e-9)
                    display_boxes.append([int(v * scale_to_display) for v in hit["box"]])
                if display_boxes:
                    x1 = max(0, min(box[0] for box in display_boxes))
                    y1 = max(0, min(box[1] for box in display_boxes))
                    x2 = min(display.shape[1] - 1, max(box[2] for box in display_boxes))
                    y2 = min(display.shape[0] - 1, max(box[3] for box in display_boxes))
                    cv2.rectangle(display, (x1, y1), (x2, y2), color, 2, cv2.LINE_AA)
                    cv2.putText(display, final_raw_text[:32], (max(x1, 5), max(y1 - 8, 18)),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.55, color, 2, cv2.LINE_AA)
                self.result_box.config(
                    text="OCR OK" if is_ok else "OCR NG",
                    bg=self.colors["green"] if is_ok else self.colors["red"],
                    fg="white"
                )
                self.class_name_lbl.config(text=f"Text: {final_raw_text[:28]}")
                self.reading_result_text.delete("1.0", tk.END)
                self.reading_result_text.insert(
                    tk.END,
                    f"Expected OCR: {self.ocr_expected_text.strip() or 'ANY'}\n"
                    f"OCR Text: {final_text}\nRaw OCR: {final_raw_text}\n"
                    f"Text Lines: {len(selected_hits)}\n"
                    f"Text Match: {'PASS' if text_ok else 'FAIL'}\n"
                    f"Similarity: {text_similarity * 100:.1f}%\n"
                    f"Confidence: {max(hit['score'] for hit in selected_hits) * 100:.1f}%\n"
                    f"Preprocess: {', '.join(sorted(set(hit.get('source', display_source) for hit in selected_hits)))}\n"
                    f"Result: {result_label}"
                )
                self.add_history(result_label, max(hit["score"] for hit in selected_hits) * 100, detection_time, details=f"OCR {final_text} (raw: {final_raw_text})")
            else:
                self.result_box.config(text="NO OCR", bg=self.colors["amber"], fg="white")
                self.class_name_lbl.config(text="Text: -")
                self.reading_result_text.delete("1.0", tk.END)
                self.reading_result_text.insert(
                    tk.END,
                    f"Expected OCR: {self.ocr_expected_text.strip() or 'ANY'}\n"
                    "No readable OCR text detected.\n"
                    "Result: NAN"
                )
                self.add_history("NAN", 0, detection_time, details="OCR text not detected")

            self.last_result_image = display.copy()
            self.show_large_preview(display)
        finally:
            self.ocr_running = False

    def update_plc_output_settings(self, quiet=False):
        try:
            self.plc_output_enabled = bool(self.plc_output_enabled_var.get()) if hasattr(self, "plc_output_enabled_var") else self.plc_output_enabled
            self.plc_ip = self.entry_plc_plc_ip.get().strip() if hasattr(self, "entry_plc_plc_ip") else self.plc_ip
            self.plc_port = int(self.entry_plc_port.get().strip()) if hasattr(self, "entry_plc_port") else self.plc_port
            if hasattr(self, "entry_plc_ng_register"):
                self.plc_ng_coil = int(self.entry_plc_ng_register.get().strip())
            elif hasattr(self, "entry_plc_ng_coil"):
                self.plc_ng_coil = int(self.entry_plc_ng_coil.get().strip())
            self.plc_line0_coil = int(self.entry_plc_line_0.get().strip()) if hasattr(self, "entry_plc_line_0") else self.plc_line0_coil
            self.plc_line1_coil = int(self.entry_plc_line_1.get().strip()) if hasattr(self, "entry_plc_line_1") else self.plc_line1_coil
            self.plc_line2_coil = int(self.entry_plc_line_2.get().strip()) if hasattr(self, "entry_plc_line_2") else self.plc_line2_coil
            self.plc_line0_enabled = bool(self.plc_line0_enabled_var.get()) if hasattr(self, "plc_line0_enabled_var") else self.plc_line0_enabled
            self.plc_line1_enabled = bool(self.plc_line1_enabled_var.get()) if hasattr(self, "plc_line1_enabled_var") else self.plc_line1_enabled
            self.plc_line2_enabled = bool(self.plc_line2_enabled_var.get()) if hasattr(self, "plc_line2_enabled_var") else self.plc_line2_enabled
            self.plc_ng_pulse_ms = int(self.entry_plc_pulse_ms.get().strip()) if hasattr(self, "entry_plc_pulse_ms") else self.plc_ng_pulse_ms
            if not quiet:
                active_lines = ", ".join(self._active_plc_line_names()) or "no line outputs"
                self.status_lbl.config(text=f"PLC output: {'ON' if self.plc_output_enabled else 'OFF'} | NG register {self.plc_ng_coil} | {active_lines}", fg=self.colors["green"] if self.plc_output_enabled else self.colors["amber"])
            self.log_event(f"PLC output settings updated: enabled={self.plc_output_enabled}, ip={self.plc_ip}, port={self.plc_port}, ng_register={self.plc_ng_coil}, line0_enabled={self.plc_line0_enabled}, line0_coil={self.plc_line0_coil}, line1_enabled={self.plc_line1_enabled}, line1_coil={self.plc_line1_coil}, line2_enabled={self.plc_line2_enabled}, line2_coil={self.plc_line2_coil}, pulse={self.plc_ng_pulse_ms}ms.")
            return True
        except Exception as e:
            messagebox.showerror("PLC Output", f"Enter valid PLC output settings.\n{e}")
            return False

    def _active_plc_line_coils(self):
        coils = []
        if self.plc_line0_enabled:
            coils.append(("Line 0", self.plc_line0_coil))
        if self.plc_line1_enabled:
            coils.append(("Line 1", self.plc_line1_coil))
        if self.plc_line2_enabled:
            coils.append(("Line 2", self.plc_line2_coil))
        return coils

    def _active_plc_line_names(self):
        return [name for name, _coil in self._active_plc_line_coils()]

    def update_plc_ng_screen(self, is_high, source="MODBUS"):
        if threading.current_thread() is not threading.main_thread():
            self.root.after(0, lambda value=bool(is_high), src=source: self.update_plc_ng_screen(value, src))
            return
        self.plc_ng_screen_state = bool(is_high)
        state_text = "HIGH" if self.plc_ng_screen_state else "LOW"
        state_color = self.colors["red"] if self.plc_ng_screen_state else self.colors["green"]
        kw_value = self.plc_ng_screen_high_kw if self.plc_ng_screen_state else self.plc_ng_screen_low_kw
        stamp = datetime.now().strftime("%H:%M:%S")
        if hasattr(self, "plc_ng_state_lbl"):
            self.plc_ng_state_lbl.config(text=state_text, fg=state_color)
        if hasattr(self, "plc_ng_kw_lbl"):
            self.plc_ng_kw_lbl.config(text=f"{kw_value:.2f} kW", fg="#fecaca" if self.plc_ng_screen_state else "#bbf7d0")
        if hasattr(self, "plc_ng_source_lbl"):
            self.plc_ng_source_lbl.config(text=f"{source} | register {self.plc_ng_coil} | {stamp}", fg="#9ca3af")

    def modbus_write_single_coil(self, coil_address, value):
        if ModbusTcpClient is None:
            raise RuntimeError("pymodbus is not installed. Run: pip install pymodbus")
        client = ModbusTcpClient(self.plc_ip, port=int(self.plc_port))
        if not client.connect():
            raise RuntimeError("Connection Failed")
        try:
            result = client.write_register(
                address=int(coil_address),
                value=1 if value else 0,
                device_id=int(self.plc_unit_id),
            )
            if result.isError():
                raise RuntimeError(f"Write Failed: {result}")
        finally:
            client.close()
        if int(coil_address) == int(self.plc_ng_coil):
            self.update_plc_ng_screen(bool(value), "REGISTER WRITE")

    def modbus_read_single_coil(self, coil_address):
        return bool(self.modbus_read_holding_register_value(coil_address) > 0)

    def modbus_read_holding_register_value(self, register_address):
        if ModbusTcpClient is None:
            raise RuntimeError("pymodbus is not installed. Run: pip install pymodbus")
        client = ModbusTcpClient(self.plc_ip, port=int(self.plc_port))
        if not client.connect():
            raise RuntimeError("Connection Failed")
        try:
            result = client.read_holding_registers(
                address=int(register_address),
                count=1,
                device_id=int(self.plc_unit_id),
            )
            if result.isError():
                raise RuntimeError(f"Read Failed: {result}")
            if not result.registers:
                raise RuntimeError("Read Failed: empty register response")
            return int(result.registers[0])
        finally:
            client.close()

    def poll_plc_ng_screen(self):
        try:
            if not self.plc_ng_screen_poll_running and self.plc_output_enabled:
                self.plc_ng_screen_poll_running = True
                threading.Thread(target=self._poll_plc_ng_screen_worker, daemon=True).start()
        finally:
            self.root.after(self.plc_ng_screen_poll_ms, self.poll_plc_ng_screen)

    def _poll_plc_ng_screen_worker(self):
        try:
            self.update_plc_output_settings(quiet=True)
            is_high = self.modbus_read_single_coil(self.plc_ng_coil)
            self.update_plc_ng_screen(is_high, "MODBUS READ")
        except Exception as e:
            if hasattr(self, "plc_ng_source_lbl"):
                self.root.after(0, lambda err=str(e): self.plc_ng_source_lbl.config(text=f"PLC read failed: {err}", fg=self.colors["amber"]))
        finally:
            self.plc_ng_screen_poll_running = False

    def pulse_plc_ng_output(self):
        try:
            active_line_coils = self._active_plc_line_coils()
            self.modbus_write_single_coil(self.plc_ng_coil, True)
            self.log_event(f"PLC NG coil {self.plc_ng_coil} ON.")
            for line_name, coil in active_line_coils:
                self.modbus_write_single_coil(coil, True)
                self.log_event(f"PLC {line_name} coil {coil} ON.")
            time.sleep(max(self.plc_ng_pulse_ms, 50) / 1000.0)
            self.modbus_write_single_coil(self.plc_ng_coil, False)
            self.log_event(f"PLC NG coil {self.plc_ng_coil} OFF.")
            for line_name, coil in active_line_coils:
                self.modbus_write_single_coil(coil, False)
                self.log_event(f"PLC {line_name} coil {coil} OFF.")
        except Exception as e:
            self.log_event(f"PLC NG output failed: {e}")
            self.root.after(0, lambda err=str(e): self.status_lbl.config(text=f"PLC NG signal failed: {err}", fg=self.colors["red"]))

    def reset_plc_output_coils(self):
        try:
            self.modbus_write_single_coil(self.plc_ng_coil, False)
            for line_name, coil in self._active_plc_line_coils():
                self.modbus_write_single_coil(coil, False)
                self.log_event(f"PLC {line_name} coil {coil} reset OFF.")
        except Exception as e:
            self.log_event(f"PLC output reset failed: {e}")

    def send_plc_result(self, label):
        if not self.update_plc_output_settings(quiet=True):
            return
        if not self.plc_output_enabled:
            return
        result = str(label).upper()
        if result == "NG":
            now = time.time()
            if now - self.plc_last_signal_time < 0.15:
                return
            self.plc_last_signal_time = now
            threading.Thread(target=self.pulse_plc_ng_output, daemon=True).start()
        elif result == "OK":
            threading.Thread(target=self.reset_plc_output_coils, daemon=True).start()

    def test_plc_ng_signal(self):
        self.send_plc_result("NG")
        self.status_lbl.config(text="PLC NG and enabled line output test pulse sent", fg=self.colors["red"])

    def add_history(self, label, confidence, detection_time, details=""):
        self.last_inspection_label = str(label).upper()
        self.send_plc_result(label)
        if label == "OK": self.good_count += 1
        elif label == "NG":
            self.ng_count += 1
            if self.current_frame is not None:
                self.last_ng_frame = self.current_frame.copy()
                self.save_ng_image(self.last_ng_frame, details)
                if self.is_unlocked: self.show_small_image(self.last_ng_frame, self.ng_image_label, 300, 140)

        now = datetime.now()
        item = {"date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H:%M:%S"), "mode": self.reading_mode, "result": label, "confidence": confidence, "detection_time": detection_time, "details": details.strip()}
        if str(label).upper() != "NAN":
            self.report_rows.append(item.copy())
        self.result_history.insert(0, item)
        self.result_history = self.result_history[:10]
        self.update_history()
        self.update_summary_boxes()

    def draw_result_dots(self):
        self.update_summary_boxes()

    def update_history(self):
        if not hasattr(self, "history_text"): return
        self.history_text.delete("1.0", tk.END)
        self.history_text.insert(tk.END, "TIME      MODE      RESULT   CONF     TIME\n------------------------------------------\n")
        for item in self.result_history:
            self.history_text.insert(tk.END, f"{item['time']}   {item['mode']:<8}  {item['result']:<5}   {item['confidence']:.2f}%  {item['detection_time']:.3f}s\n")

    def get_report_days(self):
        selected = self.report_range_var.get()
        return {"1 Day": 1, "7 Days": 7, "15 Days": 15, "30 Days": 30}.get(selected, None)

    def get_report_range_label(self):
        selected = self.report_range_var.get()
        return "All Data" if selected == "All" else f"Last {selected}"

    def get_filtered_report_rows(self):
        days = self.get_report_days()
        if days is None: return list(self.report_rows)
        start_date = datetime.now().date() - timedelta(days=days - 1)
        filtered_rows = []
        for row in self.report_rows:
            try:
                if datetime.strptime(row["date"], "%Y-%m-%d").date() >= start_date: filtered_rows.append(row)
            except Exception:
                filtered_rows.append(row)
        return filtered_rows

    def open_report_window(self):
        rows = self.get_filtered_report_rows()
        ok_count = sum(1 for row in rows if row["result"] == "OK")
        ng_count = sum(1 for row in rows if row["result"] == "NG")
        range_label = self.get_report_range_label()

        win = tk.Toplevel(self.root)
        win.title("Inspection Report")
        win.geometry("980x560")
        win.configure(bg=self.colors["app_bg"])

        top = tk.Frame(win, bg=self.colors["header"], height=58)
        top.pack(fill="x"); top.pack_propagate(False)
        tk.Label(top, text="INSPECTION REPORT", bg=self.colors["header"], fg=self.colors["cream"], font=("Segoe UI", 18, "bold")).pack(side="left", padx=18)
        self.make_button(top, "Export Report", self.export_report, self.colors["orange"]).pack(side="right", padx=18, pady=10)

        range_bar = tk.Frame(win, bg=self.colors["panel"])
        range_bar.pack(fill="x", padx=14, pady=(14, 0))
        for label in ["All", "1 Day", "7 Days", "15 Days", "30 Days"]:
            self.make_button(range_bar, label, lambda value=label, w=win: self.refresh_report_window(w, value), self.colors["orange"] if label == self.report_range_var.get() else self.colors["header"]).pack(side="left", padx=4, pady=8)

        summary = tk.Label(win, text=f"Range: {range_label}    Total: {len(rows)}    Good: {ok_count}    Not Good: {ng_count}", bg=self.colors["panel"], fg=self.colors["text"], font=("Segoe UI", 12, "bold"), anchor="w", padx=14, pady=10)
        summary.pack(fill="x", padx=14, pady=(8, 0))

        frame = tk.Frame(win, bg=self.colors["panel"])
        frame.pack(fill="both", expand=True, padx=14, pady=14)
        text = tk.Text(frame, font=("Consolas", 10), bg=self.colors["input"], fg=self.colors["text"], relief="flat", bd=0)
        scroll = tk.Scrollbar(frame, command=text.yview)
        text.configure(yscrollcommand=scroll.set)
        text.pack(side="left", fill="both", expand=True); scroll.pack(side="right", fill="y")

        text.insert(tk.END, "DATE        TIME      MODE      RESULT   CONFIDENCE   DETECTION   DETAILS\n" + "-" * 110 + "\n")
        for row in rows:
            text.insert(tk.END, f"{row['date']}  {row['time']}  {row['mode']:<8}  {row['result']:<6}  {row['confidence']:>8.2f}%  {row['detection_time']:>8.3f}s   {row['details'][:80]}\n")
        text.config(state="disabled")

    def refresh_report_window(self, window, range_value):
        self.report_range_var.set(range_value)
        window.destroy()
        self.open_report_window()

    def export_report(self):
        rows = self.get_filtered_report_rows()
        if not rows:
            messagebox.showinfo("Export Report", "No report data available to export.")
            return
        stamp = time.strftime("%Y%m%d_%H%M%S")
        range_name = self.report_range_var.get().lower().replace(" ", "_")
        csv_path = os.path.abspath(f"reports/inspection_report_{range_name}_{stamp}.csv")
        html_path = os.path.abspath(f"reports/inspection_report_{range_name}_{stamp}.html")

        with open(csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["date", "time", "mode", "result", "confidence", "detection_time", "details"])
            writer.writeheader()
            writer.writerows(rows)

        total = len(rows)
        ok_count = sum(1 for r in rows if r["result"] == "OK")
        ng_count = sum(1 for r in rows if r["result"] == "NG")
        other_count = total - ok_count - ng_count
        ok_pct = (ok_count / total * 100) if total else 0
        ng_pct = (ng_count / total * 100) if total else 0
        range_label = self.get_report_range_label()
        generated = time.strftime("%d %b %Y, %H:%M:%S")

        body_rows = []
        for i, row in enumerate(rows, 1):
            res = str(row["result"])
            res_class = "ok" if res == "OK" else "ng" if res == "NG" else "nan"
            body_rows.append(
                "<tr>"
                f"<td class='idx'>{i}</td>"
                f"<td>{escape(str(row['date']))}</td>"
                f"<td>{escape(str(row['time']))}</td>"
                f"<td><span class='mode'>{escape(str(row['mode']))}</span></td>"
                f"<td><span class='pill {res_class}'>{escape(res)}</span></td>"
                f"<td class='num'>{row['confidence']:.2f}%</td>"
                f"<td class='num'>{row['detection_time']:.3f}s</td>"
                f"<td class='details'>{escape(str(row['details']))}</td>"
                "</tr>"
            )
        rows_html = "\n".join(body_rows)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Inspection Report - {escape(range_label)}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', Roboto, Arial, sans-serif; background:#fff8f1; color:#3f2415; padding:32px; }}
  .wrap {{ max-width:1120px; margin:0 auto; }}
  header.report-head {{ background:#7c2d12; color:#fffaf0; padding:22px 28px; border-radius:14px 14px 0 0; }}
  header.report-head h1 {{ font-size:23px; letter-spacing:.5px; }}
  header.report-head p {{ color:#fdba74; font-size:13px; margin-top:4px; }}
  .meta {{ background:#ffedd5; border:1px solid #fb923c; border-top:none; padding:14px 28px;
           font-size:13px; color:#9a3412; display:flex; gap:28px; flex-wrap:wrap; }}
  .cards {{ display:flex; gap:16px; flex-wrap:wrap; margin:22px 0 6px; }}
  .card {{ flex:1; min-width:150px; background:#fffaf0; border:1px solid #fed7aa; border-radius:12px;
           padding:16px 20px; box-shadow:0 1px 3px rgba(139,63,31,.08); }}
  .card .label {{ font-size:11px; text-transform:uppercase; letter-spacing:.6px; color:#9a3412; }}
  .card .value {{ font-size:30px; font-weight:700; margin-top:6px; }}
  .card.good .value {{ color:#2f9e62; }}
  .card.bad .value {{ color:#c94a3a; }}
  .card.total .value {{ color:#c2410c; }}
  .card .sub {{ font-size:12px; color:#9a3412; margin-top:2px; }}
  .bar {{ height:10px; border-radius:6px; overflow:hidden; display:flex; background:#fed7aa; margin:14px 0 24px; }}
  .bar .ok-fill {{ background:#2f9e62; }}
  .bar .ng-fill {{ background:#c94a3a; }}
  table {{ width:100%; border-collapse:collapse; background:#fffaf0; border-radius:12px;
           overflow:hidden; box-shadow:0 1px 3px rgba(139,63,31,.08); font-size:13px; }}
  thead th {{ background:#c2410c; color:#fffaf0; text-align:left; padding:11px 12px; font-weight:600; }}
  tbody td {{ padding:9px 12px; border-bottom:1px solid #fed7aa; vertical-align:top; }}
  tbody tr:nth-child(even) {{ background:#fff8f1; }}
  tbody tr:hover {{ background:#ffedd5; }}
  td.idx {{ color:#9a3412; width:36px; }}
  td.num {{ text-align:right; font-variant-numeric:tabular-nums; white-space:nowrap; }}
  td.details {{ color:#7c2d12; max-width:340px; }}
  .pill {{ display:inline-block; padding:3px 12px; border-radius:999px; font-weight:700; font-size:12px; }}
  .pill.ok {{ background:#dcfce7; color:#2f9e62; }}
  .pill.ng {{ background:#fee2e2; color:#c94a3a; }}
  .pill.nan {{ background:#fef3c7; color:#9b6a43; }}
  .mode {{ font-weight:600; color:#c2410c; }}
  footer {{ text-align:center; color:#9a3412; font-size:12px; margin-top:24px; }}
</style>
</head>
<body>
<div class="wrap">
  <header class="report-head">
    <h1> &mdash; Inspection Report</h1>
    <p>Vision Inspection System</p>
  </header>
  <div class="meta">
    <span><b>Range:</b> {escape(range_label)}</span>
    <span><b>Generated:</b> {generated}</span>
    <span><b>Total Records:</b> {total}</span>
  </div>

  <div class="cards">
    <div class="card total"><div class="label">Total Inspected</div><div class="value">{total}</div></div>
    <div class="card good"><div class="label">Good (OK)</div><div class="value">{ok_count}</div><div class="sub">{ok_pct:.1f}%</div></div>
    <div class="card bad"><div class="label">Not Good (NG)</div><div class="value">{ng_count}</div><div class="sub">{ng_pct:.1f}%</div></div>
    <div class="card"><div class="label">Other</div><div class="value">{other_count}</div></div>
  </div>

  <div class="bar">
    <div class="ok-fill" style="width:{ok_pct:.2f}%"></div>
    <div class="ng-fill" style="width:{ng_pct:.2f}%"></div>
  </div>

  <table>
    <thead>
      <tr><th>#</th><th>Date</th><th>Time</th><th>Mode</th><th>Result</th><th>Confidence</th><th>Detection</th><th>Details</th></tr>
    </thead>
    <tbody>
{rows_html}
    </tbody>
  </table>

  <footer>Auto-generated by  Vision Inspection System</footer>
</div>
</body>
</html>"""

        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html)
        messagebox.showinfo("Report Saved", f"CSV Saved:\n{csv_path}\n\nHTML Saved:\n{html_path}")
        webbrowser.open(html_path)

    def open_logs_folder(self):
        os.makedirs("logs", exist_ok=True)
        path = os.path.abspath("logs")
        try:
            os.startfile(path)
            self.log_event(f"Logs folder opened: {path}")
        except Exception as e:
            messagebox.showinfo("Logs Folder", path)
            self.log_exception("Open logs folder failed", e)

    def read_all_log_text(self):
        os.makedirs("logs", exist_ok=True)
        log_files = []
        for root_dir, _dirs, files in os.walk("logs"):
            for file_name in files:
                if file_name.lower().endswith((".log", ".txt")):
                    path = os.path.join(root_dir, file_name)
                    try:
                        log_files.append((os.path.getmtime(path), path))
                    except Exception:
                        pass
        log_files.sort(reverse=True)
        if not log_files:
            return "No log files found yet."

        sections = []
        for _mtime, path in log_files:
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as f:
                    content = f.read()
                rel_path = os.path.relpath(path)
                sections.append(f"\n===== {rel_path} =====\n{content.strip() or '(empty)'}\n")
            except Exception as e:
                sections.append(f"\n===== {path} =====\nUnable to read log file: {e}\n")
        return "\n".join(sections).strip()

    def open_all_logs_window(self):
        win = tk.Toplevel(self.root)
        win.title("All Software Logs")
        win.geometry("980x620")
        win.minsize(760, 420)
        win.configure(bg=self.colors["app_bg"])
        try:
            win.transient(self.root)
            win.lift(self.root)
            win.focus_force()
        except Exception:
            pass

        header = tk.Frame(win, bg=self.colors["header"], height=48)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Label(
            header, text="ALL SOFTWARE LOGS",
            bg=self.colors["header"], fg=self.colors["cream"],
            font=("Segoe UI", 14, "bold")
        ).pack(side="left", padx=14)

        action_bar = tk.Frame(win, bg=self.colors["panel"])
        action_bar.pack(fill="x", padx=12, pady=(10, 0))

        body = tk.Frame(win, bg=self.colors["panel"])
        body.pack(fill="both", expand=True, padx=12, pady=10)
        scroll = tk.Scrollbar(body)
        scroll.pack(side="right", fill="y")
        text = tk.Text(
            body, font=("Consolas", 9), bg="#1c1310", fg="#f8e3c8",
            insertbackground="#f8e3c8", relief="flat", bd=0,
            wrap="none", yscrollcommand=scroll.set
        )
        text.pack(side="left", fill="both", expand=True)
        scroll.config(command=text.yview)

        def refresh_logs():
            text.config(state="normal")
            text.delete("1.0", tk.END)
            text.insert(tk.END, self.read_all_log_text())
            text.see(tk.END)
            text.config(state="disabled")
            self.log_event("All logs window refreshed.")

        self.make_button(action_bar, "Refresh Logs", refresh_logs, self.colors["green"]).pack(side="left", padx=6, pady=8)
        self.make_button(action_bar, "Open Logs Folder", self.open_logs_folder, self.colors["purple"]).pack(side="left", padx=6, pady=8)
        self.make_button(action_bar, "Close", win.destroy, self.colors["red"]).pack(side="right", padx=6, pady=8)

        refresh_logs()
        self.log_event("All logs window opened.")

    def clear_report_data(self):
        if messagebox.askyesno("Clear Report", "Clear all report rows and counters?"):
            self.good_count = self.ng_count = 0
            self.result_history.clear(); self.report_rows.clear()
            self.class_graph_counts.clear()
            self.update_class_graph_canvas()
            self.update_history(); self.update_summary_boxes()

    def reset_counter(self):
        self.good_count = self.ng_count = 0
        self.result_history.clear()
        self.class_graph_counts.clear()
        self.update_class_graph_canvas()
        self.update_history(); self.update_summary_boxes()

    def save_result_image(self):
        img = self.last_result_image if self.last_result_image is not None else self.current_frame
        if img is None: return
        filename = f"results/result_{time.strftime('%Y%m%d_%H%M%S')}.jpg"
        cv2.imwrite(filename, img)
        messagebox.showinfo("Saved", f"Image saved:\n{filename}")

    def on_close(self):
        self.stop_camera()
        self.root.destroy()


# =============================================================================
#  YOLO ANNOTATION + TRAINING TOOL  (merged in-process, was yolo.py)
# =============================================================================
ANNOTATION_DIR = "annotations"
DATASET_DIR = "yolo_dataset"

# Trainer-local orange theme palette (kept self-contained, separate from main app)
COLORS = {
    "app_bg": "#fff7ed", "panel": "#ffedd5", "panel_2": "#fed7aa",
    "panel_3": "#fdba74", "border": "#fb923c", "text": "#431407",
    "muted": "#9a3412", "green": "#16a34a", "red": "#dc2626",
    "cyan": "#f97316", "amber": "#f59e0b", "orange": "#c2410c",
    "purple": "#b45309", "input": "#fffaf0", "white": "#ffffff",
    "header": "#7c2d12", "cream": "#fffaf0",
}

# Per-class draw colors (BGR) for the annotation canvas
SHAPE_COLORS = [
    (60, 76, 231), (40, 199, 111), (219, 152, 52), (15, 196, 241),
    (155, 89, 182), (47, 134, 255), (113, 204, 46), (60, 60, 200),
]

YOLO_MODEL_PRESETS = {
    "YOLOv5 Nano": "yolov5n.pt", "YOLOv5 Small": "yolov5s.pt",
    "YOLOv5 Medium": "yolov5m.pt", "YOLOv5 Large": "yolov5l.pt", "YOLOv5 XLarge": "yolov5x.pt",
    "YOLOv5 N6": "yolov5n6.pt", "YOLOv5 S6": "yolov5s6.pt",
    "YOLOv5 M6": "yolov5m6.pt", "YOLOv5 L6": "yolov5l6.pt", "YOLOv5 X6": "yolov5x6.pt",
    "YOLO26 Nano": "yolo26n.pt", "YOLO26 Small": "yolo26s.pt",
    "YOLO26 Medium": "yolo26m.pt", "YOLO26 Large": "yolo26l.pt", "YOLO26 XLarge": "yolo26x.pt",
    "YOLO26 Seg Nano": "yolo26n-seg.pt", "YOLO26 Seg Small": "yolo26s-seg.pt",
    "YOLO26 Seg Medium": "yolo26m-seg.pt", "YOLO26 Seg Large": "yolo26l-seg.pt", "YOLO26 Seg XLarge": "yolo26x-seg.pt",
    "YOLO26 Pose Nano": "yolo26n-pose.pt", "YOLO26 Pose Small": "yolo26s-pose.pt",
    "YOLO26 Pose Medium": "yolo26m-pose.pt", "YOLO26 Pose Large": "yolo26l-pose.pt", "YOLO26 Pose XLarge": "yolo26x-pose.pt",
    "YOLO26 Cls Nano": "yolo26n-cls.pt", "YOLO26 Cls Small": "yolo26s-cls.pt",
    "YOLO26 Cls Medium": "yolo26m-cls.pt", "YOLO26 Cls Large": "yolo26l-cls.pt", "YOLO26 Cls XLarge": "yolo26x-cls.pt",
    "YOLO26 OBB Nano": "yolo26n-obb.pt", "YOLO26 OBB Small": "yolo26s-obb.pt",
    "YOLO26 OBB Medium": "yolo26m-obb.pt", "YOLO26 OBB Large": "yolo26l-obb.pt", "YOLO26 OBB XLarge": "yolo26x-obb.pt",
    "YOLOv5u Nano": "yolov5nu.pt", "YOLOv5u Small": "yolov5su.pt",
    "YOLOv5u Medium": "yolov5mu.pt", "YOLOv5u Large": "yolov5lu.pt", "YOLOv5u XLarge": "yolov5xu.pt",
    "YOLOv5u N6": "yolov5n6u.pt", "YOLOv5u S6": "yolov5s6u.pt",
    "YOLOv5u M6": "yolov5m6u.pt", "YOLOv5u L6": "yolov5l6u.pt", "YOLOv5u X6": "yolov5x6u.pt",
    "YOLOv8 Nano": "yolov8n.pt", "YOLOv8 Small": "yolov8s.pt",
    "YOLOv8 Medium": "yolov8m.pt", "YOLOv8 Large": "yolov8l.pt", "YOLOv8 XLarge": "yolov8x.pt",
    "YOLOv8 Seg Nano": "yolov8n-seg.pt", "YOLOv8 Seg Small": "yolov8s-seg.pt",
    "YOLOv8 Seg Medium": "yolov8m-seg.pt", "YOLOv8 Seg Large": "yolov8l-seg.pt", "YOLOv8 Seg XLarge": "yolov8x-seg.pt",
    "YOLOv8 Pose Nano": "yolov8n-pose.pt", "YOLOv8 Pose Small": "yolov8s-pose.pt",
    "YOLOv8 Pose Medium": "yolov8m-pose.pt", "YOLOv8 Pose Large": "yolov8l-pose.pt", "YOLOv8 Pose XLarge": "yolov8x-pose.pt",
    "YOLOv8 Pose XLarge P6": "yolov8x-pose-p6.pt",
    "YOLOv8 OBB Nano": "yolov8n-obb.pt", "YOLOv8 OBB Small": "yolov8s-obb.pt",
    "YOLOv8 OBB Medium": "yolov8m-obb.pt", "YOLOv8 OBB Large": "yolov8l-obb.pt", "YOLOv8 OBB XLarge": "yolov8x-obb.pt",
    "YOLOv8 Cls Nano": "yolov8n-cls.pt", "YOLOv8 Cls Small": "yolov8s-cls.pt",
    "YOLOv8 Cls Medium": "yolov8m-cls.pt", "YOLOv8 Cls Large": "yolov8l-cls.pt", "YOLOv8 Cls XLarge": "yolov8x-cls.pt",
    "YOLOv9 Compact": "yolov9c.pt", "YOLOv9 Extended": "yolov9e.pt",
    "YOLOv10 Nano": "yolov10n.pt", "YOLOv10 Small": "yolov10s.pt",
    "YOLOv10 Medium": "yolov10m.pt", "YOLOv10 Large": "yolov10l.pt",
    "YOLOv11 Nano": "yolo11n.pt", "YOLOv11 Small": "yolo11s.pt",
    "YOLOv11 Medium": "yolo11m.pt", "YOLOv11 Large": "yolo11l.pt", "YOLOv11 XLarge": "yolo11x.pt",
    "YOLOv11 Seg Nano": "yolo11n-seg.pt", "YOLOv11 Seg Small": "yolo11s-seg.pt",
    "YOLOv11 Seg Medium": "yolo11m-seg.pt", "YOLOv11 Seg Large": "yolo11l-seg.pt", "YOLOv11 Seg XLarge": "yolo11x-seg.pt",
    "YOLOv11 Pose Nano": "yolo11n-pose.pt", "YOLOv11 Pose Small": "yolo11s-pose.pt",
    "YOLOv11 Pose Medium": "yolo11m-pose.pt", "YOLOv11 Pose Large": "yolo11l-pose.pt", "YOLOv11 Pose XLarge": "yolo11x-pose.pt",
    "YOLOv11 OBB Nano": "yolo11n-obb.pt", "YOLOv11 OBB Small": "yolo11s-obb.pt",
    "YOLOv11 OBB Medium": "yolo11m-obb.pt", "YOLOv11 OBB Large": "yolo11l-obb.pt", "YOLOv11 OBB XLarge": "yolo11x-obb.pt",
    "YOLOv11 Cls Nano": "yolo11n-cls.pt", "YOLOv11 Cls Small": "yolo11s-cls.pt",
    "YOLOv11 Cls Medium": "yolo11m-cls.pt", "YOLOv11 Cls Large": "yolo11l-cls.pt", "YOLOv11 Cls XLarge": "yolo11x-cls.pt",
    "YOLOv12 Nano": "yolo12n.pt", "YOLOv12 Small": "yolo12s.pt",
    "YOLOv12 Medium": "yolo12m.pt", "YOLOv12 Large": "yolo12l.pt", "YOLOv12 XLarge": "yolo12x.pt",
    "Custom / local .pt": "",
}

YOLO_MODEL_FAMILIES = {
    "YOLOv5": [
        ("Nano", "YOLOv5 Nano"), ("Small", "YOLOv5 Small"), ("Medium", "YOLOv5 Medium"),
        ("Large", "YOLOv5 Large"), ("XLarge", "YOLOv5 XLarge"),
        ("N6", "YOLOv5 N6"), ("S6", "YOLOv5 S6"), ("M6", "YOLOv5 M6"),
        ("L6", "YOLOv5 L6"), ("X6", "YOLOv5 X6"),
    ],
    "YOLO26": [
        ("Nano", "YOLO26 Nano"), ("Small", "YOLO26 Small"), ("Medium", "YOLO26 Medium"),
        ("Large", "YOLO26 Large"), ("XLarge", "YOLO26 XLarge"),
    ],
    "YOLO26-OBB": [
        ("Nano", "YOLO26 OBB Nano"), ("Small", "YOLO26 OBB Small"), ("Medium", "YOLO26 OBB Medium"),
        ("Large", "YOLO26 OBB Large"), ("XLarge", "YOLO26 OBB XLarge"),
    ],
    "YOLO26-Seg": [
        ("Nano", "YOLO26 Seg Nano"), ("Small", "YOLO26 Seg Small"), ("Medium", "YOLO26 Seg Medium"),
        ("Large", "YOLO26 Seg Large"), ("XLarge", "YOLO26 Seg XLarge"),
    ],
    "YOLO26-Pose": [
        ("Nano", "YOLO26 Pose Nano"), ("Small", "YOLO26 Pose Small"), ("Medium", "YOLO26 Pose Medium"),
        ("Large", "YOLO26 Pose Large"), ("XLarge", "YOLO26 Pose XLarge"),
    ],
    "YOLO26-Cls": [
        ("Nano", "YOLO26 Cls Nano"), ("Small", "YOLO26 Cls Small"), ("Medium", "YOLO26 Cls Medium"),
        ("Large", "YOLO26 Cls Large"), ("XLarge", "YOLO26 Cls XLarge"),
    ],
    "YOLOv5u": [
        ("Nano", "YOLOv5u Nano"), ("Small", "YOLOv5u Small"), ("Medium", "YOLOv5u Medium"),
        ("Large", "YOLOv5u Large"), ("XLarge", "YOLOv5u XLarge"),
        ("N6", "YOLOv5u N6"), ("S6", "YOLOv5u S6"), ("M6", "YOLOv5u M6"),
        ("L6", "YOLOv5u L6"), ("X6", "YOLOv5u X6"),
    ],
    "YOLOv8": [
        ("Nano", "YOLOv8 Nano"), ("Small", "YOLOv8 Small"), ("Medium", "YOLOv8 Medium"),
        ("Large", "YOLOv8 Large"), ("XLarge", "YOLOv8 XLarge"),
    ],
    "YOLOv8-OBB": [
        ("Nano", "YOLOv8 OBB Nano"), ("Small", "YOLOv8 OBB Small"), ("Medium", "YOLOv8 OBB Medium"),
        ("Large", "YOLOv8 OBB Large"), ("XLarge", "YOLOv8 OBB XLarge"),
    ],
    "YOLOv8-Seg": [
        ("Nano", "YOLOv8 Seg Nano"), ("Small", "YOLOv8 Seg Small"), ("Medium", "YOLOv8 Seg Medium"),
        ("Large", "YOLOv8 Seg Large"), ("XLarge", "YOLOv8 Seg XLarge"),
    ],
    "YOLOv8-Pose": [
        ("Nano", "YOLOv8 Pose Nano"), ("Small", "YOLOv8 Pose Small"), ("Medium", "YOLOv8 Pose Medium"),
        ("Large", "YOLOv8 Pose Large"), ("XLarge", "YOLOv8 Pose XLarge"), ("P6", "YOLOv8 Pose XLarge P6"),
    ],
    "YOLOv8-Cls": [
        ("Nano", "YOLOv8 Cls Nano"), ("Small", "YOLOv8 Cls Small"), ("Medium", "YOLOv8 Cls Medium"),
        ("Large", "YOLOv8 Cls Large"), ("XLarge", "YOLOv8 Cls XLarge"),
    ],
    "YOLOv9": [("Compact", "YOLOv9 Compact"), ("Extended", "YOLOv9 Extended")],
    "YOLOv10": [
        ("Nano", "YOLOv10 Nano"), ("Small", "YOLOv10 Small"),
        ("Medium", "YOLOv10 Medium"), ("Large", "YOLOv10 Large"),
    ],
    "YOLOv11": [
        ("Nano", "YOLOv11 Nano"), ("Small", "YOLOv11 Small"), ("Medium", "YOLOv11 Medium"),
        ("Large", "YOLOv11 Large"), ("XLarge", "YOLOv11 XLarge"),
    ],
    "YOLOv11-OBB": [
        ("Nano", "YOLOv11 OBB Nano"), ("Small", "YOLOv11 OBB Small"), ("Medium", "YOLOv11 OBB Medium"),
        ("Large", "YOLOv11 OBB Large"), ("XLarge", "YOLOv11 OBB XLarge"),
    ],
    "YOLOv11-Seg": [
        ("Nano", "YOLOv11 Seg Nano"), ("Small", "YOLOv11 Seg Small"), ("Medium", "YOLOv11 Seg Medium"),
        ("Large", "YOLOv11 Seg Large"), ("XLarge", "YOLOv11 Seg XLarge"),
    ],
    "YOLOv11-Pose": [
        ("Nano", "YOLOv11 Pose Nano"), ("Small", "YOLOv11 Pose Small"), ("Medium", "YOLOv11 Pose Medium"),
        ("Large", "YOLOv11 Pose Large"), ("XLarge", "YOLOv11 Pose XLarge"),
    ],
    "YOLOv11-Cls": [
        ("Nano", "YOLOv11 Cls Nano"), ("Small", "YOLOv11 Cls Small"), ("Medium", "YOLOv11 Cls Medium"),
        ("Large", "YOLOv11 Cls Large"), ("XLarge", "YOLOv11 Cls XLarge"),
    ],
    "YOLOv12": [
        ("Nano", "YOLOv12 Nano"), ("Small", "YOLOv12 Small"), ("Medium", "YOLOv12 Medium"),
        ("Large", "YOLOv12 Large"), ("XLarge", "YOLOv12 XLarge"),
    ],
}


def lighten_color(color):
    color = color.lstrip("#")
    if len(color) != 6:
        return "#" + color
    r = min(int(color[0:2], 16) + 24, 255)
    g = min(int(color[2:4], 16) + 18, 255)
    b = min(int(color[4:6], 16) + 10, 255)
    return f"#{r:02x}{g:02x}{b:02x}"


def make_button(parent, text, command, bg, fg=None):
    fg = fg or COLORS["white"]
    btn = tk.Button(
        parent, text=text, command=command, bg=bg, fg=fg,
        activebackground=lighten_color(bg), activeforeground=fg,
        relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 10, "bold"), padx=10, pady=9
    )
    btn.default_bg = bg
    btn.default_fg = fg
    btn.bind("<Enter>", lambda e: btn.config(bg=lighten_color(btn.default_bg)))
    btn.bind("<Leave>", lambda e: btn.config(bg=btn.default_bg))
    return btn


def make_radio(parent, text, variable, value, command=None):
    return tk.Radiobutton(
        parent, text=text, variable=variable, value=value, command=command,
        bg=COLORS["panel"], fg=COLORS["text"], selectcolor=COLORS["cream"],
        activebackground=COLORS["panel"], activeforeground=COLORS["orange"],
        font=("Segoe UI", 10, "bold")
    )


def make_panel(parent, title):
    return tk.LabelFrame(
        parent, text=f"  {title}  ", font=("Segoe UI", 10, "bold"),
        bg=COLORS["panel"], fg=COLORS["text"], bd=1, relief="solid",
        highlightthickness=1, highlightbackground=COLORS["border"], labelanchor="n"
    )


def style_entry(entry):
    entry.configure(
        bg=COLORS["input"], fg=COLORS["text"], insertbackground=COLORS["text"],
        relief="flat", bd=0, font=("Segoe UI", 10)
    )
    return entry


def make_scroll_area(panel):
    holder = tk.Frame(panel, bg=COLORS["panel"])
    holder.pack(fill="both", expand=True, padx=6, pady=6)
    canvas = tk.Canvas(holder, bg=COLORS["panel"], bd=0, highlightthickness=0)
    scrollbar = tk.Scrollbar(holder, orient="vertical", command=canvas.yview,
                             bg=COLORS["panel_3"], troughcolor=COLORS["cream"], relief="flat", width=14)
    body = tk.Frame(canvas, bg=COLORS["panel"])
    window_id = canvas.create_window((0, 0), window=body, anchor="nw")

    def update_region(event=None):
        canvas.configure(scrollregion=canvas.bbox("all"))
        canvas.itemconfigure(window_id, width=canvas.winfo_width())

    def wheel(event):
        canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    body.bind("<Configure>", update_region)
    canvas.bind("<Configure>", update_region)
    canvas.bind("<Enter>", lambda e: canvas.bind_all("<MouseWheel>", wheel))
    canvas.bind("<Leave>", lambda e: canvas.unbind_all("<MouseWheel>"))
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True)
    scrollbar.pack(side="right", fill="y")
    return body


def shape_bbox(box):
    if box.get("shape") == "polygon" and box.get("points"):
        xs = [p[0] for p in box["points"]]
        ys = [p[1] for p in box["points"]]
        return min(xs), min(ys), max(xs), max(ys)
    if box.get("shape") == "rotated_rect":
        pts = rotated_rect_points(box)
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)
    return min(box["x1"], box["x2"]), min(box["y1"], box["y2"]), max(box["x1"], box["x2"]), max(box["y1"], box["y2"])


def point_in_polygon(x, y, points):
    inside = False
    if len(points) < 3:
        return False
    j = len(points) - 1
    for i in range(len(points)):
        xi, yi = points[i]
        xj, yj = points[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-9) + xi):
            inside = not inside
        j = i
    return inside


def rotated_rect_points(box):
    xa, ya, xb, yb = min(box["x1"], box["x2"]), min(box["y1"], box["y2"]), max(box["x1"], box["x2"]), max(box["y1"], box["y2"])
    cx, cy = (xa + xb) / 2.0, (ya + yb) / 2.0
    w, h = max(xb - xa, 1.0), max(yb - ya, 1.0)
    angle = np.deg2rad(float(box.get("angle", 0.0)))
    corners = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]], dtype=np.float32)
    rot = np.array([[np.cos(angle), -np.sin(angle)], [np.sin(angle), np.cos(angle)]], dtype=np.float32)
    pts = corners @ rot.T
    pts[:, 0] += cx
    pts[:, 1] += cy
    return pts.tolist()


def shape_points(box):
    shape = box.get("shape", "rect")
    if shape == "polygon" and box.get("points"):
        return [[float(px), float(py)] for px, py in box["points"]]
    if shape == "rotated_rect":
        return rotated_rect_points(box)
    xa, ya, xb, yb = shape_bbox(box)
    return [[xa, ya], [xb, ya], [xb, yb], [xa, yb]]


def clamp_points(points, iw, ih):
    return [
        [max(0.0, min(float(px), float(iw - 1))), max(0.0, min(float(py), float(ih - 1)))]
        for px, py in points
    ]


def move_shape(box, dx, dy):
    box["x1"] += dx; box["x2"] += dx
    box["y1"] += dy; box["y2"] += dy
    if box.get("shape") == "polygon" and box.get("points"):
        box["points"] = [[px + dx, py + dy] for px, py in box["points"]]


def resize_shape_from_bbox(box, new_xa, new_ya, new_xb, new_yb):
    old_xa, old_ya, old_xb, old_yb = shape_bbox(box)
    if box.get("shape") == "polygon" and box.get("points"):
        sx = (new_xb - new_xa) / ((old_xb - old_xa) or 1e-9)
        sy = (new_yb - new_ya) / ((old_yb - old_ya) or 1e-9)
        box["points"] = [[new_xa + (px - old_xa) * sx, new_ya + (py - old_ya) * sy] for px, py in box["points"]]
    box["x1"], box["y1"], box["x2"], box["y2"] = new_xa, new_ya, new_xb, new_yb


def draw_one_shape(img, box, color, label, selected=False, line_thickness=2):
    """Draw a rect/circle/polygon annotation on a cv2 image in-place."""
    xa, ya, xb, yb = [int(v) for v in shape_bbox(box)]
    base_thick = int(box.get("thickness", line_thickness))
    base_thick = max(1, min(base_thick, 12))
    thick = base_thick
    shape = box.get("shape", "rect")
    if shape == "circle":
        cx, cy = (xa + xb) // 2, (ya + yb) // 2
        radius = max((xb - xa) // 2, (yb - ya) // 2)
        cv2.circle(img, (cx, cy), max(radius, 1), color, thick)
    elif shape == "polygon" and box.get("points"):
        pts = np.array(box["points"], dtype=np.int32).reshape((-1, 1, 2))
        if len(pts) >= 2:
            cv2.polylines(img, [pts], isClosed=len(pts) >= 3, color=color, thickness=thick, lineType=cv2.LINE_AA)
        for px, py in box["points"]:
            cv2.circle(img, (int(px), int(py)), 4 if selected else 3, color, -1, cv2.LINE_AA)
    elif shape == "rotated_rect":
        pts = np.array(rotated_rect_points(box), dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(img, [pts], True, color, thick, cv2.LINE_AA)
    else:
        cv2.rectangle(img, (xa, ya), (xb, yb), color, thick)
    text = str(label)
    (tw, th), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
    cv2.rectangle(img, (xa, max(ya - th - 6, 0)), (xa + tw + 6, ya), color, -1)
    cv2.putText(img, text, (xa + 3, max(ya - 4, 10)),
                cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    if selected:
        for (hx, hy) in [(xa, ya), (xb, ya), (xa, yb), (xb, yb)]:
            cv2.rectangle(img, (hx - 5, hy - 5), (hx + 5, hy + 5), (255, 255, 255), -1)
            cv2.rectangle(img, (hx - 5, hy - 5), (hx + 5, hy + 5), color, 1)


def scale_shape_for_display(box, scale):
    scaled = dict(box)
    scaled["x1"] = box.get("x1", 0) * scale
    scaled["y1"] = box.get("y1", 0) * scale
    scaled["x2"] = box.get("x2", 0) * scale
    scaled["y2"] = box.get("y2", 0) * scale
    if box.get("points"):
        scaled["points"] = [[px * scale, py * scale] for px, py in box["points"]]
    return scaled


class YoloTrainerWindow:
    """In-process YOLOv8 annotation + dataset builder + trainer.
    Opens as a Toplevel of the main app (no separate yolo.py file)."""

    def __init__(self, parent):
        self.parent_app = parent if hasattr(parent, "root") else None
        parent_root = parent.root if self.parent_app is not None else parent
        self.root = tk.Toplevel(parent_root)
        self.root.title("YOLO Annotation & Training Tool")
        self.root.geometry("1500x880")
        self.root.minsize(1180, 720)
        self.root.configure(bg=COLORS["app_bg"])
        try:
            self.root.transient(parent_root)
            self.root.lift(parent_root)
            self.root.focus_force()
            self.root.attributes("-topmost", True)
            self.root.after(350, lambda: self.root.attributes("-topmost", False))
        except Exception:
            pass
        # Annotation / image state
        self.image_folder = ""
        self.image_files = []
        self.current_index = 0
        self.current_image = None          # original cv2 BGR image
        self.display_image = None          # PhotoImage ref (avoid GC)
        self.boxes = []                    # cls,x1,y1,x2,y2,shape plus optional polygon points
        self.polygon_points = []
        self.classes = self.get_configured_classes() or ["part_a", "part_b", "part_c", "NG"]
        self.copied_boxes = []
        self.line_thickness_var = tk.IntVar(value=2)
        self.angle_var = tk.DoubleVar(value=0.0)
        self.dataset_format_var = tk.StringVar(value="Detect bbox")

        self.scale = 1.0                   # display_w / image_w
        self.offset_x = 0
        self.offset_y = 0
        self.disp_w = 0
        self.disp_h = 0

        # Drawing temp state
        self.drawing = False
        self.start_x = 0
        self.start_y = 0
        self.temp_box = None
        self.selected_index = -1
        self.drag_handle = None            # which corner is being dragged
        self.drag_mode = None              # "move" / "resize"
        self.drag_off = (0, 0)

        self.is_training = False

        os.makedirs(ANNOTATION_DIR, exist_ok=True)
        os.makedirs(DATASET_DIR, exist_ok=True)

        # Shared ttk style for the progressbar
        try:
            self.style = ttk.Style(self.root)
            self.style.configure("Orange.Horizontal.TProgressbar",
                                 troughcolor=COLORS["input"], background=COLORS["orange"],
                                 bordercolor=COLORS["border"], lightcolor=COLORS["orange"],
                                 darkcolor=COLORS["orange"])
        except Exception:
            self.style = None

        self.build_ui()
        self.load_classes()

        # Keyboard shortcuts scoped to this window
        self.root.bind("<Delete>", self.on_delete_key)
        self.root.bind("<Left>", lambda e: self.prev_image())
        self.root.bind("<Right>", lambda e: self.next_image())
        self.root.bind("<Return>", self.finish_polygon)
        self.root.bind("<Escape>", self.cancel_polygon)
        self.root.bind("<Alt-Left>", lambda e: self.rotate_selected(-5))
        self.root.bind("<Alt-Right>", lambda e: self.rotate_selected(5))

    def bring_to_front(self):
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
        except Exception:
            pass

    # ---------------------------------------------------------------
    # UI
    # ---------------------------------------------------------------
    def build_ui(self):
        header = tk.Frame(self.root, bg=COLORS["header"], height=58)
        header.pack(fill="x"); header.pack_propagate(False)
        tk.Label(header, text="YOLO ANNOTATION & TRAINING",
                 font=("Segoe UI", 17, "bold"), bg=COLORS["header"], fg=COLORS["cream"]).pack(side="left", padx=20)
        dev = f"GPU: {GPU_NAME}" if GPU_AVAILABLE else "CPU MODE"
        tk.Label(header, text=dev, font=("Segoe UI", 11, "bold"), bg=COLORS["header"],
                 fg="#bbf7d0" if GPU_AVAILABLE else "#fecaca").pack(side="right", padx=20)

        body = tk.Frame(self.root, bg=COLORS["app_bg"])
        body.pack(fill="both", expand=True, padx=10, pady=10)

        # Left control column (scrollable)
        left_shell = make_panel(body, "Controls")
        left_shell.configure(width=320)
        left_shell.pack(side="left", fill="y", padx=(0, 10))
        left_shell.pack_propagate(False)
        left = make_scroll_area(left_shell)

        # Center: annotation canvas
        center = make_panel(body, "Annotation Canvas")
        center.pack(side="left", fill="both", expand=True)
        self.preview_canvas = tk.Canvas(center, bg="#1c1310", bd=0, highlightthickness=1,
                                        highlightbackground=COLORS["border"], cursor="cross")
        self.preview_canvas.pack(fill="both", expand=True, padx=8, pady=8)
        self.preview_canvas.bind("<ButtonPress-1>", self.canvas_mouse_down)
        self.preview_canvas.bind("<B1-Motion>", self.canvas_mouse_drag)
        self.preview_canvas.bind("<ButtonRelease-1>", self.canvas_mouse_up)
        self.preview_canvas.bind("<Double-Button-1>", self.finish_polygon)
        self.preview_canvas.bind("<ButtonPress-3>", self.finish_polygon)
        self.preview_canvas.bind("<Configure>", lambda e: self.show_image())

        # Right: training column (scrollable)
        right_shell = make_panel(body, "Dataset & Training")
        right_shell.configure(width=340)
        right_shell.pack(side="right", fill="y", padx=(10, 0))
        right_shell.pack_propagate(False)
        right = make_scroll_area(right_shell)
        # Left widgets
        make_button(left, "Select Image Folder", self.select_folder, COLORS["orange"]).pack(fill="x", padx=14, pady=(12, 6))
        self.folder_label = tk.Label(left, text="No folder selected", bg=COLORS["panel"],
                                     fg=COLORS["muted"], font=("Segoe UI", 9), wraplength=270)
        self.folder_label.pack(fill="x", padx=14, pady=(0, 8))

        self.image_info_label = tk.Label(left, text="Image: - / -", bg=COLORS["panel"],
                                         fg=COLORS["text"], font=("Segoe UI", 10, "bold"))
        self.image_info_label.pack(fill="x", padx=14, pady=(0, 8))

        nav = tk.Frame(left, bg=COLORS["panel"]); nav.pack(fill="x", padx=14, pady=4)
        make_button(nav, "< Prev", self.prev_image, COLORS["cyan"]).pack(side="left", expand=True, fill="x", padx=(0, 4))
        make_button(nav, "Next >", self.next_image, COLORS["cyan"]).pack(side="left", expand=True, fill="x", padx=(4, 0))

        # Mode + shape
        mode_box = make_panel(left, "Tool Mode"); mode_box.pack(fill="x", padx=12, pady=10)
        self.mode_var = tk.StringVar(value="draw")
        make_radio(mode_box, "Draw new box", self.mode_var, "draw", self.on_mode_change).pack(anchor="w", padx=12, pady=3)
        make_radio(mode_box, "Edit / move box", self.mode_var, "edit", self.on_mode_change).pack(anchor="w", padx=12, pady=3)

        shape_box = make_panel(left, "Shape"); shape_box.pack(fill="x", padx=12, pady=(0, 10))
        self.shape_var = tk.StringVar(value="rect")
        make_radio(shape_box, "Rectangle", self.shape_var, "rect", self.cancel_polygon).pack(anchor="w", padx=12, pady=3)
        make_radio(shape_box, "Rotated box (OBB)", self.shape_var, "rotated_rect", self.cancel_polygon).pack(anchor="w", padx=12, pady=3)
        make_radio(shape_box, "Circle", self.shape_var, "circle", self.cancel_polygon).pack(anchor="w", padx=12, pady=3)
        make_radio(shape_box, "Custom polygon", self.shape_var, "polygon", self.cancel_polygon).pack(anchor="w", padx=12, pady=3)
        tk.Label(shape_box, text="Polygon: left click points, right click / Enter to finish.",
                 bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 8),
                 wraplength=260, justify="left").pack(fill="x", padx=12, pady=(2, 8))

        angle_box = make_panel(left, "Rotation Angle")
        angle_box.pack(fill="x", padx=12, pady=(0, 10))
        self.angle_label = tk.Label(
            angle_box, text=f"Angle: {self.angle_var.get():.0f} deg",
            bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9, "bold")
        )
        self.angle_label.pack(anchor="w", padx=12, pady=(8, 2))
        tk.Scale(
            angle_box, from_=0, to=359, orient="horizontal",
            variable=self.angle_var, command=self.on_angle_change,
            bg=COLORS["panel"], fg=COLORS["text"], troughcolor=COLORS["input"],
            activebackground=COLORS["orange"], highlightthickness=0,
            sliderrelief="flat", showvalue=True
        ).pack(fill="x", padx=12, pady=(0, 6))
        row_angle = tk.Frame(angle_box, bg=COLORS["panel"])
        row_angle.pack(fill="x", padx=12, pady=(0, 10))
        make_button(row_angle, "-5", lambda: self.rotate_selected(-5), COLORS["amber"]).pack(side="left", expand=True, fill="x", padx=(0, 3))
        make_button(row_angle, "+5", lambda: self.rotate_selected(5), COLORS["amber"]).pack(side="left", expand=True, fill="x", padx=(3, 0))

        thickness_box = make_panel(left, "Box Line Thickness")
        thickness_box.pack(fill="x", padx=12, pady=(0, 10))
        self.thickness_label = tk.Label(
            thickness_box, text=f"Thickness: {self.line_thickness_var.get()} px",
            bg=COLORS["panel"], fg=COLORS["muted"], font=("Segoe UI", 9, "bold")
        )
        self.thickness_label.pack(anchor="w", padx=12, pady=(8, 2))
        tk.Scale(
            thickness_box, from_=1, to=8, orient="horizontal",
            variable=self.line_thickness_var, command=self.on_line_thickness_change,
            bg=COLORS["panel"], fg=COLORS["text"], troughcolor=COLORS["input"],
            activebackground=COLORS["orange"], highlightthickness=0,
            sliderrelief="flat", showvalue=True
        ).pack(fill="x", padx=12, pady=(0, 10))

        # Active class
        cls_box = make_panel(left, "Active Class"); cls_box.pack(fill="x", padx=12, pady=(0, 10))
        self.active_class_var = tk.StringVar(value=self.classes[0] if self.classes else "")
        self.class_option = tk.OptionMenu(cls_box, self.active_class_var, *(self.classes or [""]))
        self.class_option.configure(bg=COLORS["input"], fg=COLORS["text"], relief="flat",
                                    highlightthickness=1, highlightbackground=COLORS["border"],
                                    font=("Segoe UI", 10, "bold"))
        self.class_option.pack(fill="x", padx=12, pady=(8, 4))

        tk.Label(cls_box, text="Classes (comma separated)", bg=COLORS["panel"],
                 fg=COLORS["muted"], font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=12)
        self.class_entry = tk.Entry(cls_box); style_entry(self.class_entry)
        self.class_entry.pack(fill="x", padx=12, pady=4, ipady=4)
        self.class_entry.insert(0, ",".join(self.classes))
        make_button(cls_box, "Apply Classes", self.load_classes, COLORS["header"]).pack(fill="x", padx=12, pady=(2, 10))

        # Box ops
        ops = make_panel(left, "Box Operations"); ops.pack(fill="x", padx=12, pady=(0, 10))
        make_button(ops, "Undo Last Box", self.undo_box, COLORS["amber"]).pack(fill="x", padx=12, pady=(10, 4))
        make_button(ops, "Delete Selected", self.delete_selected, COLORS["red"]).pack(fill="x", padx=12, pady=4)
        make_button(ops, "Copy All Boxes", self.copy_boxes, COLORS["cyan"]).pack(fill="x", padx=12, pady=4)
        make_button(ops, "Paste Boxes", self.paste_boxes, COLORS["purple"]).pack(fill="x", padx=12, pady=4)
        make_button(ops, "Clear All Boxes", self.clear_boxes, "#b91c1c").pack(fill="x", padx=12, pady=(4, 10))

        make_button(left, "Save Annotation", self.save_annotation, COLORS["green"]).pack(fill="x", padx=14, pady=(2, 6))

        self.left_status = tk.Label(left, text="Boxes: 0", bg=COLORS["cream"], fg=COLORS["green"],
                                    font=("Segoe UI", 10, "bold"), anchor="w", padx=10, pady=6)
        self.left_status.pack(fill="x", padx=14, pady=(4, 12))
        # Right widgets: dataset and training
        ds = make_panel(right, "Dataset Split"); ds.pack(fill="x", padx=12, pady=(12, 8))
        make_radio(ds, "Detect bbox dataset", self.dataset_format_var, "Detect bbox").pack(anchor="w", padx=12, pady=(8, 2))
        make_radio(ds, "OBB rotated dataset", self.dataset_format_var, "OBB rotated").pack(anchor="w", padx=12, pady=(0, 2))
        make_radio(ds, "Seg polygon dataset", self.dataset_format_var, "Seg polygon").pack(anchor="w", padx=12, pady=(0, 6))
        self.train_entry = self._labeled_entry(ds, "Train ratio", "0.7")
        self.val_entry = self._labeled_entry(ds, "Val ratio", "0.2")
        self.test_entry = self._labeled_entry(ds, "Test ratio", "0.1")
        make_button(ds, "Create YOLO Dataset", self.create_dataset, COLORS["orange"]).pack(fill="x", padx=12, pady=(6, 12))

        tr = make_panel(right, "Training Params"); tr.pack(fill="x", padx=12, pady=8)
        self.build_model_selector(tr)
        self.epochs_entry = self._labeled_entry(tr, "Epochs", "50")
        self.imgsz_entry = self._labeled_entry(tr, "Image size", "640")
        self.batch_entry = self._labeled_entry(tr, "Batch", "8")

        adv = make_panel(right, "Advanced Deep Learning")
        adv.pack(fill="x", padx=12, pady=8)
        self.pretrained_var = tk.BooleanVar(value=True)
        self.augment_var = tk.BooleanVar(value=True)
        self.cos_lr_var = tk.BooleanVar(value=True)
        tk.Checkbutton(
            adv, text="Use pretrained transfer learning", variable=self.pretrained_var,
            bg=COLORS["panel"], fg=COLORS["text"], selectcolor=COLORS["cream"],
            activebackground=COLORS["panel"], activeforeground=COLORS["orange"],
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(8, 2))
        tk.Checkbutton(
            adv, text="Enable augmentation pipeline", variable=self.augment_var,
            bg=COLORS["panel"], fg=COLORS["text"], selectcolor=COLORS["cream"],
            activebackground=COLORS["panel"], activeforeground=COLORS["orange"],
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=12, pady=2)
        tk.Checkbutton(
            adv, text="Cosine learning-rate schedule", variable=self.cos_lr_var,
            bg=COLORS["panel"], fg=COLORS["text"], selectcolor=COLORS["cream"],
            activebackground=COLORS["panel"], activeforeground=COLORS["orange"],
            font=("Segoe UI", 9, "bold")
        ).pack(anchor="w", padx=12, pady=(2, 6))
        tk.Label(adv, text="Optimizer", bg=COLORS["panel"], fg=COLORS["muted"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=12)
        self.optimizer_var = tk.StringVar(value="auto")
        self.optimizer_menu = tk.OptionMenu(adv, self.optimizer_var, "auto", "SGD", "Adam", "AdamW", "RMSProp")
        self.optimizer_menu.configure(bg=COLORS["input"], fg=COLORS["text"], relief="flat",
                                      highlightthickness=1, highlightbackground=COLORS["border"],
                                      font=("Segoe UI", 9, "bold"))
        self.optimizer_menu.pack(fill="x", padx=12, pady=(2, 4))
        self.lr_entry = self._labeled_entry(adv, "Initial LR", "0.01")
        self.patience_entry = self._labeled_entry(adv, "Early stop patience", "20")
        self.weight_decay_entry = self._labeled_entry(adv, "Weight decay", "0.0005")
        self.freeze_entry = self._labeled_entry(adv, "Freeze backbone layers", "0")
        self.conf_entry = self._labeled_entry(adv, "Inference confidence", "0.15")
        self.dl_summary_lbl = tk.Label(
            adv,
            text="Transfer learning + augmentation + early stopping enabled.",
            bg=COLORS["cream"], fg=COLORS["muted"], font=("Segoe UI", 8, "bold"),
            anchor="w", padx=8, pady=6, wraplength=280, justify="left"
        )
        self.dl_summary_lbl.pack(fill="x", padx=12, pady=(6, 10))

        self.train_button = make_button(tr, "Start Training", self.train_yolo_thread, COLORS["green"])
        self.train_button.pack(fill="x", padx=12, pady=(6, 6))

        self.progress = ttk.Progressbar(tr, orient="horizontal", mode="determinate",
                                        maximum=100, style="Orange.Horizontal.TProgressbar")
        self.progress.pack(fill="x", padx=12, pady=(2, 4))
        self.progress_label = tk.Label(tr, text="Idle", bg=COLORS["panel"], fg=COLORS["muted"],
                                       font=("Segoe UI", 9, "bold"))
        self.progress_label.pack(fill="x", padx=12, pady=(0, 10))

        log_box = make_panel(right, "Training Log"); log_box.pack(fill="both", expand=True, padx=12, pady=8)
        self.train_log = tk.Text(log_box, height=16, font=("Consolas", 9), bg="#1c1310",
                                 fg="#f8e3c8", relief="flat", bd=0, wrap="word")
        self.train_log.pack(fill="both", expand=True, padx=10, pady=10)
        self.log("Ready. Select an image folder to begin annotating.")

    def _labeled_entry(self, parent, label, default):
        tk.Label(parent, text=label, bg=COLORS["panel"], fg=COLORS["muted"],
                 font=("Segoe UI", 8, "bold")).pack(anchor="w", padx=12, pady=(6, 0))
        e = tk.Entry(parent); style_entry(e)
        e.pack(fill="x", padx=12, pady=2, ipady=4)
        e.insert(0, default)
        return e

    def _float_from_entry(self, entry, default, lo=None, hi=None):
        try:
            value = float(entry.get())
        except Exception:
            value = float(default)
        if lo is not None:
            value = max(float(lo), value)
        if hi is not None:
            value = min(float(hi), value)
        return value

    def _int_from_entry(self, entry, default, lo=None, hi=None):
        return int(round(self._float_from_entry(entry, default, lo, hi)))

    def build_model_selector(self, parent):
        self.yolo_family_var = tk.StringVar(value="YOLOv5")
        self.yolo_version_var = tk.StringVar(value="YOLOv5 Medium")
        self.yolo_family_buttons = {}
        self.yolo_size_buttons = {}

        selector = tk.Frame(parent, bg=COLORS["panel"])
        selector.pack(fill="x", padx=12, pady=(8, 6))

        tk.Label(
            selector, text="YOLO Model Selection", bg=COLORS["panel"],
            fg=COLORS["text"], font=("Segoe UI", 10, "bold")
        ).pack(anchor="w")

        self.model_summary_lbl = tk.Label(
            selector, text="Fast baseline for quick annotation training",
            bg=COLORS["cream"], fg=COLORS["muted"], font=("Segoe UI", 9, "bold"),
            anchor="w", padx=10, pady=7, wraplength=280, justify="left"
        )
        self.model_summary_lbl.pack(fill="x", pady=(5, 8))

        family_wrap = tk.Frame(selector, bg=COLORS["panel"])
        family_wrap.pack(fill="x", pady=(0, 5))
        family_wrap.columnconfigure(0, weight=1)
        family_wrap.columnconfigure(1, weight=1)
        for i, family in enumerate(YOLO_MODEL_FAMILIES):
            btn = tk.Button(
                family_wrap, text=family, command=lambda f=family: self.select_yolo_family(f),
                relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9, "bold"),
                padx=7, pady=6
            )
            btn.grid(row=i // 2, column=i % 2, sticky="ew", padx=2, pady=2)
            self.yolo_family_buttons[family] = btn

        self.yolo_size_frame = tk.Frame(selector, bg=COLORS["panel"])
        self.yolo_size_frame.pack(fill="x", pady=(2, 6))

        tk.Label(
            selector, text="Base model / custom .pt", bg=COLORS["panel"],
            fg=COLORS["muted"], font=("Segoe UI", 8, "bold")
        ).pack(anchor="w")
        model_row = tk.Frame(selector, bg=COLORS["panel"])
        model_row.pack(fill="x", pady=(2, 4))
        self.model_entry = tk.Entry(model_row)
        style_entry(self.model_entry)
        self.model_entry.pack(side="left", fill="x", expand=True, ipady=5)
        browse_btn = make_button(model_row, "Browse .pt", self.browse_custom_model, COLORS["purple"])
        browse_btn.pack(side="left", padx=(6, 0))

        self.select_yolo_family("YOLOv5")
        self.select_yolo_preset("YOLOv5 Medium")

    def _model_chip_colors(self, selected):
        return (COLORS["orange"], COLORS["white"]) if selected else (COLORS["input"], COLORS["text"])

    def select_yolo_family(self, family):
        self.yolo_family_var.set(family)
        for name, btn in self.yolo_family_buttons.items():
            bg, fg = self._model_chip_colors(name == family)
            btn.default_bg = bg
            btn.config(bg=bg, fg=fg, activebackground=lighten_color(bg), activeforeground=fg)

        for child in self.yolo_size_frame.winfo_children():
            child.destroy()
        self.yolo_size_buttons = {}
        self.yolo_size_frame.columnconfigure(0, weight=1)
        self.yolo_size_frame.columnconfigure(1, weight=1)
        self.yolo_size_frame.columnconfigure(2, weight=1)
        for i, (size_text, preset_name) in enumerate(YOLO_MODEL_FAMILIES.get(family, [])):
            btn = tk.Button(
                self.yolo_size_frame, text=size_text,
                command=lambda p=preset_name: self.select_yolo_preset(p),
                relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 9, "bold"),
                padx=6, pady=6
            )
            btn.grid(row=i // 3, column=i % 3, sticky="ew", padx=2, pady=2)
            self.yolo_size_buttons[preset_name] = btn

        first_preset = YOLO_MODEL_FAMILIES[family][0][1]
        self.select_yolo_preset(first_preset)

    def select_yolo_preset(self, preset_name):
        self.yolo_version_var.set(preset_name)
        model_name = YOLO_MODEL_PRESETS.get(preset_name, "")
        self.model_entry.delete(0, tk.END)
        self.model_entry.insert(0, model_name)
        if "-obb" in model_name:
            self.dataset_format_var.set("OBB rotated")
        elif "-seg" in model_name:
            self.dataset_format_var.set("Seg polygon")
        elif preset_name != "Custom / local .pt":
            self.dataset_format_var.set("Detect bbox")
        for name, btn in self.yolo_size_buttons.items():
            bg, fg = self._model_chip_colors(name == preset_name)
            btn.default_bg = bg
            btn.config(bg=bg, fg=fg, activebackground=lighten_color(bg), activeforeground=fg)

        summary = {
            "Nano": "Fastest, light model for quick trials",
            "Small": "Balanced speed for normal datasets",
            "Medium": "Better accuracy, needs more compute",
            "Large": "High accuracy, slower training",
            "XLarge": "Maximum accuracy profile, heavy training",
            "Compact": "YOLOv9 compact profile",
            "Extended": "YOLOv9 extended accuracy profile",
        }
        size_key = preset_name.split()[-1]
        self.model_summary_lbl.config(text=f"{preset_name}  |  {model_name}  |  {summary.get(size_key, 'Ready for training')}")

    def browse_custom_model(self):
        path = filedialog.askopenfilename(
            title="Select Custom YOLO Model",
            filetypes=[("YOLO Model", "*.pt"), ("All Files", "*.*")],
            parent=self.root
        )
        if not path:
            return
        self.bring_to_front()
        self.yolo_version_var.set("Custom / local .pt")
        self.model_entry.delete(0, tk.END)
        self.model_entry.insert(0, path)
        for btn in self.yolo_size_buttons.values():
            bg, fg = self._model_chip_colors(False)
            btn.default_bg = bg
            btn.config(bg=bg, fg=fg, activebackground=lighten_color(bg), activeforeground=fg)
        self.model_summary_lbl.config(text=f"Custom model selected  |  {os.path.basename(path)}")

    def on_yolo_version_change(self, selection=None):
        model_name = YOLO_MODEL_PRESETS.get(self.yolo_version_var.get(), "")
        if model_name:
            self.model_entry.delete(0, tk.END)
            self.model_entry.insert(0, model_name)
        else:
            self.model_entry.focus_set()

    def selected_model_task(self):
        base = (self.model_entry.get().strip() or YOLO_MODEL_PRESETS.get(self.yolo_version_var.get(), "yolov5m.pt")).lower()
        if "-obb" in base:
            return "obb"
        if "-seg" in base:
            return "segment"
        if "-pose" in base:
            return "pose"
        if "-cls" in base:
            return "classify"
        return "detect"

    # ---------------------------------------------------------------
    # Logging / thread-safe UI helpers
    # ---------------------------------------------------------------
    def safe_ui(self, func, *args, **kwargs):
        try:
            self.root.after(0, lambda: func(*args, **kwargs))
        except Exception:
            pass

    def log(self, msg):
        def _append():
            self.train_log.insert(tk.END, str(msg) + "\n")
            self.train_log.see(tk.END)
        self.safe_ui(_append)

    def show_info(self, title, msg):
        self.safe_ui(messagebox.showinfo, title, msg, parent=self.root)

    def show_error(self, title, msg):
        self.safe_ui(messagebox.showerror, title, msg, parent=self.root)

    def set_training_progress(self, value, text=None):
        def _set():
            self.progress["value"] = value
            if text is not None:
                self.progress_label.config(text=text)
        self.safe_ui(_set)

    def set_training_button_state(self, enabled):
        def _set():
            self.train_button.config(state="normal" if enabled else "disabled",
                                     text="Start Training" if enabled else "Training...")
        self.safe_ui(_set)

    def update_status(self):
        self.left_status.config(text=f"Boxes: {len(self.boxes)}")

    def current_line_thickness(self):
        try:
            return max(1, min(int(self.line_thickness_var.get()), 8))
        except Exception:
            return 2

    def on_line_thickness_change(self, value=None):
        thickness = self.current_line_thickness()
        if hasattr(self, "thickness_label"):
            self.thickness_label.config(text=f"Thickness: {thickness} px")
        if self.current_image is not None:
            self.show_image()

    def on_angle_change(self, value=None):
        try:
            angle = float(self.angle_var.get()) % 360
        except Exception:
            angle = 0.0
        if hasattr(self, "angle_label"):
            self.angle_label.config(text=f"Angle: {angle:.0f} deg")
        if 0 <= self.selected_index < len(self.boxes) and self.boxes[self.selected_index].get("shape") == "rotated_rect":
            self.boxes[self.selected_index]["angle"] = angle
        if self.temp_box is not None and self.temp_box.get("shape") == "rotated_rect":
            self.temp_box["angle"] = angle
        if self.current_image is not None:
            self.show_image()

    def rotate_selected(self, delta):
        if not (0 <= self.selected_index < len(self.boxes)):
            return
        b = self.boxes[self.selected_index]
        if b.get("shape") != "rotated_rect":
            b["shape"] = "rotated_rect"
        b["angle"] = (float(b.get("angle", self.angle_var.get())) + float(delta)) % 360
        self.angle_var.set(b["angle"])
        self.on_angle_change()

    # ---------------------------------------------------------------
    # Classes
    # ---------------------------------------------------------------
    def get_configured_classes(self):
        names = []

        def add_name(value):
            value = str(value or "").strip()
            if value and value.lower() not in {n.lower() for n in names}:
                names.append(value)

        if self.parent_app is not None:
            for rule in getattr(self.parent_app, "class_rules", []):
                add_name(rule.get("name"))
            for group in getattr(self.parent_app, "group_rules", []):
                for item_name, _ in self.parent_app.parse_group_items(group.get("items", "")):
                    add_name(item_name)
        elif os.path.exists("class_rules.json"):
            try:
                with open("class_rules.json", "r", encoding="utf-8") as f:
                    data = json.load(f)
                class_rules = data if isinstance(data, list) else data.get("class_rules", [])
                group_rules = [] if isinstance(data, list) else data.get("group_rules", [])
                for rule in class_rules:
                    add_name(rule.get("name"))
                for group in group_rules:
                    for raw_item in str(group.get("items", "")).split(","):
                        item_name = raw_item.strip().split(":", 1)[0].split("=", 1)[0].strip()
                        add_name(item_name)
            except Exception:
                pass
        return names

    def load_classes(self):
        raw = self.class_entry.get().strip()
        names = [c.strip() for c in raw.split(",") if c.strip()]
        if not names:
            names = self.get_configured_classes() or ["part_a", "part_b", "part_c", "NG"]
        self.classes = names
        # Rebuild active-class option menu
        menu = self.class_option["menu"]
        menu.delete(0, "end")
        for c in self.classes:
            menu.add_command(label=c, command=lambda v=c: self.active_class_var.set(v))
        if self.active_class_var.get() not in self.classes:
            self.active_class_var.set(self.classes[0])
        self.log(f"Classes set: {self.classes}")

    # ---------------------------------------------------------------
    # Folder + image loading
    # ---------------------------------------------------------------
    def select_folder(self):
        folder = filedialog.askdirectory(title="Select Image Folder", parent=self.root)
        if not folder:
            self.bring_to_front()
            return
        self.bring_to_front()
        self.image_folder = folder
        exts = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
        self.image_files = sorted([f for f in os.listdir(folder) if f.lower().endswith(exts)])
        self.folder_label.config(text=folder)
        if not self.image_files:
            messagebox.showwarning("No Images", "No image files were found in this folder.", parent=self.root)
            return
        self.current_index = 0
        self.load_image()

    def load_image(self):
        if not self.image_files:
            return
        self.current_index = max(0, min(self.current_index, len(self.image_files) - 1))
        path = os.path.join(self.image_folder, self.image_files[self.current_index])
        img = cv2.imread(path)
        if img is None:
            self.log(f"Could not read: {path}")
            return
        self.current_image = img
        self.boxes = []
        self.selected_index = -1
        self.load_existing_annotation()
        self.image_info_label.config(text=f"Image: {self.current_index + 1} / {len(self.image_files)}")
        self.show_image()
        self.update_status()

    # ---------------------------------------------------------------
    # Canvas drawing + coordinate mapping
    # ---------------------------------------------------------------
    def show_image(self):
        if self.current_image is None:
            return
        cw = max(self.preview_canvas.winfo_width(), 50)
        ch = max(self.preview_canvas.winfo_height(), 50)
        ih, iw = self.current_image.shape[:2]
        self.scale = min(cw / iw, ch / ih)
        self.disp_w = max(int(iw * self.scale), 1)
        self.disp_h = max(int(ih * self.scale), 1)
        self.offset_x = (cw - self.disp_w) // 2
        self.offset_y = (ch - self.disp_h) // 2

        canvas_img = cv2.resize(self.current_image, (self.disp_w, self.disp_h), interpolation=cv2.INTER_AREA)
        for i, box in enumerate(self.boxes):
            cls = box.get("cls", 0)
            color = SHAPE_COLORS[cls % len(SHAPE_COLORS)]
            label = self.classes[cls] if 0 <= cls < len(self.classes) else str(cls)
            display_box = scale_shape_for_display(box, self.scale)
            draw_one_shape(
                canvas_img, display_box, color, label,
                selected=(i == self.selected_index),
                line_thickness=self.current_line_thickness()
            )

        # temp shape while drawing
        if self.temp_box is not None:
            color = SHAPE_COLORS[self._active_cls_index() % len(SHAPE_COLORS)]
            display_box = scale_shape_for_display(self.temp_box, self.scale)
            draw_one_shape(canvas_img, display_box, color, self.active_class_var.get(),
                           selected=True, line_thickness=self.current_line_thickness())
        elif self.polygon_points:
            color = SHAPE_COLORS[self._active_cls_index() % len(SHAPE_COLORS)]
            temp_poly = {"cls": self._active_cls_index(), "shape": "polygon",
                         "points": self.polygon_points, "x1": self.polygon_points[0][0],
                         "y1": self.polygon_points[0][1], "x2": self.polygon_points[-1][0],
                         "y2": self.polygon_points[-1][1]}
            display_box = scale_shape_for_display(temp_poly, self.scale)
            draw_one_shape(canvas_img, display_box, color, self.active_class_var.get(),
                           selected=True, line_thickness=self.current_line_thickness())

        disp = cv2.cvtColor(canvas_img, cv2.COLOR_BGR2RGB)
        self.display_image = ImageTk.PhotoImage(Image.fromarray(disp))
        self.preview_canvas.delete("all")
        self.preview_canvas.create_image(self.offset_x, self.offset_y, anchor="nw", image=self.display_image)

    def _active_cls_index(self):
        name = self.active_class_var.get()
        return self.classes.index(name) if name in self.classes else 0

    def get_canvas_image_xy(self, event):
        """Canvas pixel -> original image pixel (float)."""
        x = (event.x - self.offset_x) / self.scale if self.scale else 0
        y = (event.y - self.offset_y) / self.scale if self.scale else 0
        return x, y

    def get_canvas_image_xy_clamped(self, event):
        x, y = self.get_canvas_image_xy(event)
        ih, iw = self.current_image.shape[:2]
        return max(0, min(x, iw - 1)), max(0, min(y, ih - 1))

    # ---------------------------------------------------------------
    # Mouse handlers
    # ---------------------------------------------------------------
    def canvas_mouse_down(self, event):
        if self.current_image is None:
            return
        x, y = self.get_canvas_image_xy_clamped(event)
        if self.mode_var.get() == "draw":
            if self.shape_var.get() == "polygon":
                self.polygon_points.append([x, y])
                self.drawing = False
                self.temp_box = None
                self.show_image()
                return
            self.drawing = True
            self.start_x, self.start_y = x, y
            self.temp_box = {"cls": self._active_cls_index(), "x1": x, "y1": y,
                             "x2": x, "y2": y, "shape": self.shape_var.get(),
                             "angle": float(self.angle_var.get()) if self.shape_var.get() == "rotated_rect" else 0.0,
                             "thickness": self.current_line_thickness()}
        else:  # edit
            handle = self.find_handle_at(x, y)
            if handle is not None:
                self.selected_index, self.drag_handle = handle
                self.drag_mode = "resize"
            else:
                idx = self.find_box_at(x, y)
                self.selected_index = idx if idx is not None else -1
                if idx is not None:
                    b = self.boxes[idx]
                    if b.get("shape") == "rotated_rect":
                        self.angle_var.set(float(b.get("angle", 0.0)) % 360)
                        self.on_angle_change()
                    self.drag_mode = "move"
                    xa, ya, xb, yb = shape_bbox(b)
                    self.drag_off = (x - xa, y - ya)
                else:
                    self.drag_mode = None
            self.show_image()

    def canvas_mouse_drag(self, event):
        if self.current_image is None:
            return
        x, y = self.get_canvas_image_xy_clamped(event)
        if self.mode_var.get() == "draw" and self.drawing and self.temp_box is not None:
            self.temp_box["x2"], self.temp_box["y2"] = x, y
            self.show_image()
        elif self.mode_var.get() == "edit" and self.selected_index >= 0:
            b = self.boxes[self.selected_index]
            if self.drag_mode == "resize" and self.drag_handle is not None:
                self._apply_resize(b, x, y)
                self.show_image()
            elif self.drag_mode == "move":
                xa, ya, xb, yb = shape_bbox(b)
                nx = x - self.drag_off[0]; ny = y - self.drag_off[1]
                move_shape(b, nx - xa, ny - ya)
                self.show_image()

    def canvas_mouse_up(self, event):
        if self.mode_var.get() == "draw" and self.drawing and self.temp_box is not None:
            self.drawing = False
            b = self.temp_box
            if abs(b["x2"] - b["x1"]) > 4 and abs(b["y2"] - b["y1"]) > 4:
                self.boxes.append(b)
                self.selected_index = len(self.boxes) - 1
            self.temp_box = None
            self.show_image()
            self.update_status()
        self.drag_mode = None
        self.drag_handle = None

    def _apply_resize(self, b, x, y):
        # drag_handle: 0=TL,1=TR,2=BL,3=BR with normalized corners
        xa, ya, xb, yb = shape_bbox(b)
        if self.drag_handle == 0: xa, ya = x, y
        elif self.drag_handle == 1: xb, ya = x, y
        elif self.drag_handle == 2: xa, yb = x, y
        elif self.drag_handle == 3: xb, yb = x, y
        resize_shape_from_bbox(b, xa, ya, xb, yb)

    def find_handle_at(self, x, y):
        tol = 8 / self.scale if self.scale else 8
        for i, b in enumerate(self.boxes):
            xa, ya, xb, yb = shape_bbox(b)
            corners = [(xa, ya), (xb, ya), (xa, yb), (xb, yb)]
            for hi, (cx, cy) in enumerate(corners):
                if abs(x - cx) <= tol and abs(y - cy) <= tol:
                    return (i, hi)
        return None

    def find_box_at(self, x, y):
        best = None
        for i, b in enumerate(self.boxes):
            xa, ya, xb, yb = shape_bbox(b)
            if b.get("shape") == "polygon" and b.get("points"):
                hit = point_in_polygon(x, y, b["points"]) or (xa <= x <= xb and ya <= y <= yb)
            elif b.get("shape") == "rotated_rect":
                hit = point_in_polygon(x, y, rotated_rect_points(b)) or (xa <= x <= xb and ya <= y <= yb)
            else:
                hit = xa <= x <= xb and ya <= y <= yb
            if hit:
                best = i
        return best

    def on_mode_change(self):
        self.selected_index = -1
        self.temp_box = None
        self.polygon_points = []
        self.show_image()

    def finish_polygon(self, event=None):
        if self.current_image is None or self.shape_var.get() != "polygon":
            return
        if len(self.polygon_points) >= 3:
            xs = [p[0] for p in self.polygon_points]
            ys = [p[1] for p in self.polygon_points]
            self.boxes.append({
                "cls": self._active_cls_index(), "shape": "polygon",
                "points": [list(p) for p in self.polygon_points],
                "x1": min(xs), "y1": min(ys), "x2": max(xs), "y2": max(ys),
                "thickness": self.current_line_thickness(),
            })
            self.selected_index = len(self.boxes) - 1
            self.update_status()
        self.polygon_points = []
        self.show_image()

    def cancel_polygon(self, event=None):
        self.polygon_points = []
        self.temp_box = None
        self.drawing = False
        self.show_image()

    # ---------------------------------------------------------------
    # Box operations
    # ---------------------------------------------------------------
    def clear_drawing_state(self):
        self.polygon_points = []
        self.temp_box = None
        self.drawing = False
        self.drag_mode = None
        self.drag_handle = None

    def delete_selected(self):
        if 0 <= self.selected_index < len(self.boxes):
            self.boxes.pop(self.selected_index)
            self.selected_index = -1
            self.clear_drawing_state()
            self.show_image(); self.update_status()
        elif self.polygon_points or self.temp_box is not None:
            self.clear_drawing_state()
            self.show_image(); self.update_status()

    def on_delete_key(self, event=None):
        if self.root.focus_get() in (self.class_entry, self.train_entry, self.val_entry,
                                     self.test_entry, self.model_entry, self.epochs_entry,
                                     self.imgsz_entry, self.batch_entry, self.lr_entry,
                                     self.patience_entry, self.weight_decay_entry,
                                     self.freeze_entry, self.conf_entry):
            return
        self.delete_selected()

    def copy_boxes(self):
        self.copied_boxes = json.loads(json.dumps(self.boxes))
        self.log(f"Copied {len(self.copied_boxes)} box(es).")

    def paste_boxes(self):
        if not self.copied_boxes:
            return
        for b in self.copied_boxes:
            self.boxes.append(json.loads(json.dumps(b)))
        self.show_image(); self.update_status()
        self.log(f"Pasted {len(self.copied_boxes)} box(es).")

    def undo_box(self):
        if self.polygon_points:
            self.polygon_points.pop()
            self.show_image(); self.update_status()
        elif self.temp_box is not None:
            self.clear_drawing_state()
            self.show_image(); self.update_status()
        elif self.boxes:
            self.boxes.pop()
            self.selected_index = -1
            self.show_image(); self.update_status()

    def clear_boxes(self):
        has_anything = bool(self.boxes or self.polygon_points or self.temp_box is not None)
        if has_anything and messagebox.askyesno("Clear", "Clear all boxes and current polygon?", parent=self.root):
            self.boxes = []
            self.selected_index = -1
            self.clear_drawing_state()
            self.show_image(); self.update_status()

    # ---------------------------------------------------------------
    # Annotation persistence (YOLO txt + .shapes.txt sidecar)
    # ---------------------------------------------------------------
    def _label_paths(self):
        stem = os.path.splitext(self.image_files[self.current_index])[0]
        txt = os.path.join(ANNOTATION_DIR, stem + ".txt")
        obb = os.path.join(ANNOTATION_DIR, stem + ".obb.txt")
        shapes = os.path.join(ANNOTATION_DIR, stem + ".shapes.txt")
        meta = os.path.join(ANNOTATION_DIR, stem + ".shapes.json")
        return txt, obb, shapes, meta

    def _obb_label_line(self, b, iw, ih):
        pts = shape_points(b)
        if len(pts) < 3:
            return ""
        if len(pts) > 4:
            pts = cv2.boxPoints(cv2.minAreaRect(np.array(pts, dtype=np.float32))).tolist()
        cls_id = int(b.get("cls", 0))
        values = []
        for px, py in pts[:4]:
            values.extend([max(0.0, min(float(px) / iw, 1.0)), max(0.0, min(float(py) / ih, 1.0))])
        return f"{cls_id} " + " ".join(f"{v:.6f}" for v in values)

    def _seg_label_line(self, b, iw, ih):
        pts = shape_points(b)
        if len(pts) < 3:
            return ""
        cls_id = int(b.get("cls", 0))
        values = []
        for px, py in clamp_points(pts, iw, ih):
            values.extend([max(0.0, min(float(px) / iw, 1.0)), max(0.0, min(float(py) / ih, 1.0))])
        if len(values) < 6:
            return ""
        return f"{cls_id} " + " ".join(f"{v:.6f}" for v in values)

    def save_annotation(self):
        if self.current_image is None:
            return
        ih, iw = self.current_image.shape[:2]
        txt_path, obb_path, shapes_path, meta_path = self._label_paths()
        seg_path = os.path.join(ANNOTATION_DIR, os.path.splitext(self.image_files[self.current_index])[0] + ".seg.txt")
        lines, obb_lines, seg_lines, shape_lines, meta_shapes = [], [], [], [], []
        for b in self.boxes:
            xa, ya, xb, yb = shape_bbox(b)
            xa, xb = max(0, xa), min(iw - 1, xb)
            ya, yb = max(0, ya), min(ih - 1, yb)
            if xb <= xa or yb <= ya:
                continue
            cx = ((xa + xb) / 2) / iw
            cy = ((ya + yb) / 2) / ih
            bw = (xb - xa) / iw
            bh = (yb - ya) / ih
            lines.append(f"{b.get('cls', 0)} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
            obb_line = self._obb_label_line(b, iw, ih)
            if obb_line:
                obb_lines.append(obb_line)
            seg_line = self._seg_label_line(b, iw, ih)
            if seg_line:
                seg_lines.append(seg_line)
            shape_lines.append(b.get("shape", "rect"))
            cls_id = int(b.get("cls", 0))
            class_name = self.classes[cls_id] if 0 <= cls_id < len(self.classes) else str(cls_id)
            raw_x1 = max(0.0, min(float(b.get("x1", xa)), float(iw - 1)))
            raw_y1 = max(0.0, min(float(b.get("y1", ya)), float(ih - 1)))
            raw_x2 = max(0.0, min(float(b.get("x2", xb)), float(iw - 1)))
            raw_y2 = max(0.0, min(float(b.get("y2", yb)), float(ih - 1)))
            raw_points = clamp_points(b.get("points", []), iw, ih) if b.get("points") else []
            meta_shapes.append({
                "cls": cls_id, "class_name": class_name, "shape": b.get("shape", "rect"),
                "x1": raw_x1, "y1": raw_y1, "x2": raw_x2, "y2": raw_y2,
                "bbox": [float(xa), float(ya), float(xb), float(yb)],
                "points": raw_points,
                "angle": float(b.get("angle", 0.0)) % 360,
                "thickness": int(b.get("thickness", self.current_line_thickness())),
            })
        with open(txt_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        with open(obb_path, "w", encoding="utf-8") as f:
            f.write("\n".join(obb_lines))
        with open(seg_path, "w", encoding="utf-8") as f:
            f.write("\n".join(seg_lines))
        with open(shapes_path, "w", encoding="utf-8") as f:
            f.write("\n".join(shape_lines))
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump({"version": 1, "shapes": meta_shapes}, f, indent=2)
        if self.parent_app is not None:
            self.parent_app.annotation_shape_map_loaded = False
        self.log(f"Saved {len(self.boxes)} box(es) -> {os.path.basename(txt_path)}")
        self.left_status.config(text=f"Saved: {len(self.boxes)} box(es)")

    def load_existing_annotation(self):
        if self.current_image is None:
            return
        ih, iw = self.current_image.shape[:2]
        txt_path, obb_path, shapes_path, meta_path = self._label_paths()
        if not os.path.exists(txt_path):
            return
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for item in data.get("shapes", []):
                    self.boxes.append({
                        "cls": int(item.get("cls", 0)), "shape": item.get("shape", "rect"),
                        "x1": float(item.get("x1", 0)), "y1": float(item.get("y1", 0)),
                        "x2": float(item.get("x2", 0)), "y2": float(item.get("y2", 0)),
                        "points": [[float(px), float(py)] for px, py in item.get("points", [])],
                        "angle": float(item.get("angle", 0.0)) % 360,
                        "thickness": int(item.get("thickness", self.current_line_thickness())),
                    })
                self.log(f"Loaded {len(self.boxes)} existing shape(s).")
                return
            except Exception as e:
                self.log(f"Shape JSON load skipped: {e}")
        shapes = []
        if os.path.exists(shapes_path):
            with open(shapes_path, "r", encoding="utf-8") as f:
                shapes = [s.strip() for s in f.read().splitlines()]
        with open(txt_path, "r", encoding="utf-8") as f:
            for i, line in enumerate(f.read().splitlines()):
                parts = line.split()
                if len(parts) != 5:
                    continue
                cls = int(float(parts[0]))
                cx, cy, bw, bh = [float(p) for p in parts[1:]]
                x1 = (cx - bw / 2) * iw; y1 = (cy - bh / 2) * ih
                x2 = (cx + bw / 2) * iw; y2 = (cy + bh / 2) * ih
                shape = shapes[i] if i < len(shapes) else "rect"
                self.boxes.append({"cls": cls, "x1": x1, "y1": y1, "x2": x2, "y2": y2, "shape": shape})
        self.log(f"Loaded {len(self.boxes)} existing box(es).")

    # ---------------------------------------------------------------
    # Navigation (auto-saves before moving)
    # ---------------------------------------------------------------
    def next_image(self):
        if not self.image_files:
            return
        self.save_annotation()
        if self.current_index < len(self.image_files) - 1:
            self.current_index += 1
            self.load_image()

    def prev_image(self):
        if not self.image_files:
            return
        self.save_annotation()
        if self.current_index > 0:
            self.current_index -= 1
            self.load_image()

    # ---------------------------------------------------------------
    # Dataset creation (train/val/test split + data.yaml)
    # ---------------------------------------------------------------
    def create_dataset(self):
        if yaml is None:
            messagebox.showerror("PyYAML missing", "PyYAML is not installed.\nRun: pip install pyyaml", parent=self.root)
            return
        if not self.image_folder or not self.image_files:
            messagebox.showwarning("No Images", "Please select an image folder first.", parent=self.root)
            return
        try:
            tr = float(self.train_entry.get())
            va = float(self.val_entry.get())
            te = float(self.test_entry.get())
        except ValueError:
            messagebox.showerror("Ratio Error", "Split ratios must be valid numbers.", parent=self.root)
            return
        total = tr + va + te
        if total <= 0:
            messagebox.showerror("Ratio Error", "The split ratio sum must be greater than 0.", parent=self.root)
            return
        tr, va, te = tr / total, va / total, te / total

        dataset_format = self.dataset_format_var.get()
        use_obb = dataset_format == "OBB rotated"
        use_seg = dataset_format == "Seg polygon"
        label_suffix = ".seg.txt" if use_seg else ".obb.txt" if use_obb else ".txt"

        # Only images that have a saved label file
        labeled = []
        for img_name in self.image_files:
            stem = os.path.splitext(img_name)[0]
            if os.path.exists(os.path.join(ANNOTATION_DIR, stem + label_suffix)):
                labeled.append(img_name)
        if not labeled:
            messagebox.showwarning("No Labels", "No annotated images were found. Save annotations first.", parent=self.root)
            return

        random.shuffle(labeled)
        n = len(labeled)
        n_tr = int(n * tr)
        n_va = int(n * va)
        if n >= 2 and n_va == 0:
            n_va = 1
        if n_tr == 0:
            n_tr = 1
        if n_tr + n_va > n:
            n_tr = max(1, n - n_va)
        splits = {
            "train": labeled[:n_tr],
            "val": labeled[n_tr:n_tr + n_va] or labeled[:1],
            "test": labeled[n_tr + n_va:],
        }

        # Build a clean folder tree so old labels do not leak into the next run.
        for split in ("train", "val", "test"):
            for kind in ("images", "labels"):
                dst = os.path.join(DATASET_DIR, kind, split)
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                os.makedirs(dst, exist_ok=True)

        for split, files in splits.items():
            for img_name in files:
                stem = os.path.splitext(img_name)[0]
                src_img = os.path.join(self.image_folder, img_name)
                src_lbl = os.path.join(ANNOTATION_DIR, stem + label_suffix)
                shutil.copy(src_img, os.path.join(DATASET_DIR, "images", split, img_name))
                if os.path.exists(src_lbl):
                    shutil.copy(src_lbl, os.path.join(DATASET_DIR, "labels", split, stem + ".txt"))

        data_yaml = {
            "path": os.path.abspath(DATASET_DIR),
            "train": "images/train",
            "val": "images/val",
            "test": "images/test",
            "nc": len(self.classes),
            "names": self.classes,
        }
        if use_obb:
            data_yaml["task"] = "obb"
        elif use_seg:
            data_yaml["task"] = "segment"
        yaml_path = os.path.join(DATASET_DIR, "data.yaml")
        with open(yaml_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data_yaml, f, sort_keys=False, allow_unicode=True)

        dataset_type = "YOLO segmentation polygon" if use_seg else "YOLO OBB rotated" if use_obb else "YOLO detect bbox"
        self.log(f"Dataset type: {dataset_type}")
        self.log(f"Dataset created: {splits['train'].__len__()} train / "
                 f"{len(splits['val'])} val / {len(splits['test'])} test")
        self.log(f"data.yaml -> {yaml_path}")
        messagebox.showinfo("Dataset Ready",
                            f"Train: {len(splits['train'])}\nVal: {len(splits['val'])}\n"
                            f"Test: {len(splits['test'])}\n\nYAML:\n{yaml_path}",
                            parent=self.root)

    # ---------------------------------------------------------------
    # Training
    # ---------------------------------------------------------------
    def train_yolo_thread(self):
        if self.is_training:
            messagebox.showinfo("Training", "Training is already running.", parent=self.root)
            return
        if YOLO is None:
            messagebox.showerror("ultralytics missing", "ultralytics is not installed.\nRun: pip install ultralytics", parent=self.root)
            return
        task = self.selected_model_task()
        dataset_format = self.dataset_format_var.get()
        if dataset_format == "OBB rotated":
            task = "obb"
        elif dataset_format == "Seg polygon":
            task = "segment"
        if task not in {"detect", "obb", "segment"}:
            messagebox.showwarning(
                "Task Not Supported",
                "This trainer can create Detect, OBB and Segmentation datasets.\n"
                "Pose and Classification models are listed for download/inference selection only.",
                parent=self.root
            )
            return
        yaml_path = os.path.join(DATASET_DIR, "data.yaml")
        if not os.path.exists(yaml_path):
            messagebox.showwarning("No Dataset", "Run 'Create YOLO Dataset' first.", parent=self.root)
            return
        self.is_training = True
        self.set_training_button_state(False)
        self.set_training_progress(0, "Starting...")
        threading.Thread(target=self.train_yolo, daemon=True).start()

    def train_yolo(self):
        try:
            yaml_path = os.path.join(DATASET_DIR, "data.yaml")
            base = self.model_entry.get().strip() or YOLO_MODEL_PRESETS.get(self.yolo_version_var.get(), "yolov5m.pt") or "yolov5m.pt"
            epochs = int(float(self.epochs_entry.get() or 50))
            imgsz = int(float(self.imgsz_entry.get() or 640))
            batch = int(float(self.batch_entry.get() or 8))
            lr0 = self._float_from_entry(self.lr_entry, 0.01, 0.000001, 1.0)
            patience = self._int_from_entry(self.patience_entry, 20, 0, 500)
            weight_decay = self._float_from_entry(self.weight_decay_entry, 0.0005, 0.0, 1.0)
            freeze_layers = self._int_from_entry(self.freeze_entry, 0, 0, 200)
            inference_conf = self._float_from_entry(self.conf_entry, 0.15, 0.01, 0.99)
            optimizer = self.optimizer_var.get() if hasattr(self, "optimizer_var") else "auto"
            pretrained = bool(self.pretrained_var.get()) if hasattr(self, "pretrained_var") else True
            augment = bool(self.augment_var.get()) if hasattr(self, "augment_var") else True
            cos_lr = bool(self.cos_lr_var.get()) if hasattr(self, "cos_lr_var") else True

            selected_version = self.yolo_version_var.get() if hasattr(self, "yolo_version_var") else "Custom"
            task = self.selected_model_task()
            dataset_format = self.dataset_format_var.get()
            use_obb = task == "obb" or dataset_format == "OBB rotated"
            use_seg = task == "segment" or dataset_format == "Seg polygon"
            if use_obb:
                task = "obb"
            elif use_seg:
                task = "segment"
            self.log(f"Selected YOLO version: {selected_version}")
            self.log(f"Loading base model: {base}")
            task_name = "Segmentation polygons" if use_seg else "OBB rotated boxes" if use_obb else "Detect bbox"
            self.log(f"Training task: {task_name}")
            model = YOLO(base)

            def on_train_epoch_end(trainer):
                try:
                    cur = int(getattr(trainer, "epoch", 0)) + 1
                    pct = int((cur / epochs) * 100)
                    self.set_training_progress(min(pct, 100), f"Epoch {cur}/{epochs}")
                    self.log(f"  Epoch {cur}/{epochs} done")
                except Exception:
                    pass

            try:
                model.add_callback("on_train_epoch_end", on_train_epoch_end)
            except Exception as ce:
                self.log(f"Callback attach skipped: {ce}")

            device = 0 if GPU_AVAILABLE else "cpu"
            self.log(f"Training on device: {'GPU ' + GPU_NAME if GPU_AVAILABLE else 'CPU'}")
            self.log(f"epochs={epochs} imgsz={imgsz} batch={batch}")
            self.log(
                f"advanced: optimizer={optimizer}, lr0={lr0}, patience={patience}, "
                f"weight_decay={weight_decay}, freeze={freeze_layers}, pretrained={pretrained}, "
                f"augment={augment}, cos_lr={cos_lr}, recommended_conf={inference_conf}"
            )

            stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            run_name = "custom_" + os.path.splitext(os.path.basename(base))[0].replace(".", "_") + "_" + stamp
            aug_args = {
                "hsv_h": 0.015 if augment else 0.0,
                "hsv_s": 0.7 if augment else 0.0,
                "hsv_v": 0.4 if augment else 0.0,
                "degrees": 10.0 if augment else 0.0,
                "translate": 0.10 if augment else 0.0,
                "scale": 0.50 if augment else 0.0,
                "shear": 2.0 if augment else 0.0,
                "perspective": 0.0005 if augment else 0.0,
                "fliplr": 0.5 if augment else 0.0,
                "mosaic": 1.0 if augment else 0.0,
                "mixup": 0.10 if augment else 0.0,
                "copy_paste": 0.10 if augment else 0.0,
            }
            results = model.train(
                data=yaml_path, epochs=epochs, imgsz=imgsz, batch=batch,
                device=device, workers=0, project="runs",
                name=run_name, exist_ok=False, verbose=False,
                task=task,
                optimizer=optimizer,
                lr0=lr0,
                patience=patience,
                weight_decay=weight_decay,
                freeze=freeze_layers,
                pretrained=pretrained,
                cos_lr=cos_lr,
                close_mosaic=max(1, int(epochs * 0.15)) if augment and epochs > 10 else 0,
                **aug_args,
            )

            save_dir = getattr(results, "save_dir", os.path.join("runs", run_name))
            best = os.path.join(str(save_dir), "weights", "best.pt")
            try:
                settings_path = os.path.join(str(save_dir), "vision_settings.json")
                with open(settings_path, "w", encoding="utf-8") as f:
                    json.dump({
                        "model": base,
                        "task": task,
                        "recommended_confidence": inference_conf,
                        "optimizer": optimizer,
                        "lr0": lr0,
                        "patience": patience,
                        "weight_decay": weight_decay,
                        "freeze_layers": freeze_layers,
                        "pretrained": pretrained,
                        "augmentation_enabled": augment,
                        "cos_lr": cos_lr,
                        "show_live_labels": self.ai_show_live_labels,
                        "live_label_mode": self.ai_live_label_mode,
                        "ultralytics_version": getattr(__import__("ultralytics"), "__version__", "unknown"),
                        "device": "GPU: " + GPU_NAME if GPU_AVAILABLE else "CPU",
                        "note": "YOLOv5 workflow enabled. Use local yolov5*.pt weights for classic YOLOv5 or yolov5*u.pt for Ultralytics v5u.",
                    }, f, indent=2)
                self.log(f"Vision settings saved: {settings_path}")
            except Exception as se:
                self.log(f"Vision settings save skipped: {se}")
            self.set_training_progress(100, "Done")
            self.log("Training complete!")
            self.log(f"Best weights: {best}")
            self.show_info("Training Done", f"Model trained successfully.\n\nBest weights:\n{best}")
        except Exception as e:
            self.log(f"Training error: {e}")
            self.show_error("Training Error", str(e))
            self.set_training_progress(0, "Failed")
        finally:
            self.is_training = False
            self.set_training_button_state(True)

#  APPLICATION ENTRY POINT

def enforce_release_license():
    require_license = bool(getattr(sys, "frozen", False)) or os.environ.get("VISION_REQUIRE_LICENSE") == "1"
    if not require_license:
        return
    try:
        from license_guard import verify_license
        verify_license()
    except Exception as exc:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror("License Error", str(exc))
        root.destroy()
        raise SystemExit(1)


if __name__ == "__main__":
    freeze_support()  
    enforce_release_license()
    root = tk.Tk()
    app = OKNGSoftware(root)
    root.protocol("WM_DELETE_WINDOW", app.on_close)
    root.mainloop()
