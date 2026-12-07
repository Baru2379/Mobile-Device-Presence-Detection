
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import serial
import csv
import hashlib
import shutil
from pathlib import Path
from datetime import datetime, timezone
from statistics import mean

# ================= CONFIGURATION =================

BASE_DIR = Path(__file__).resolve().parent
PORT = "COM8"
BAUD_RATE = 115200

BG = "#0f172a"
PANEL = "#1e293b"
WHITE = "#ffffff"
GREEN = "#22c55e"
RED = "#ef4444"
BLUE = "#2563eb"
MUTED = "#94a3b8"

HEADERS = [
    "Timestamp_UTC",
    "Event",
    "Elapsed_ms",
    "Device_Name",
    "RSSI_dBm"
]

connection = None
running = False
evidence_file = None
file_handle = None
writer = None
records = []
serial_buffer = b""

# ================= MAIN WINDOW =================

root = tk.Tk()
root.title("Mobile Device Forensics Dashboard")
root.geometry("1250x820")
root.minsize(950, 700)
root.configure(bg=BG)

style = ttk.Style()
style.theme_use("clam")

style.configure(
    "Treeview",
    background=PANEL,
    foreground=WHITE,
    fieldbackground=PANEL,
    rowheight=28,
    font=("Arial", 10)
)

style.configure(
    "Treeview.Heading",
    background="#334155",
    foreground=WHITE,
    font=("Arial", 10, "bold")
)

# ================= HEADER =================

tk.Label(
    root,
    text="MOBILE DEVICE FORENSICS",
    font=("Arial", 24, "bold"),
    bg=BG,
    fg=WHITE
).pack(pady=(18, 3))

tk.Label(
    root,
    text="Mobile Device Presence Detection System",
    font=("Arial", 13),
    bg=BG,
    fg=MUTED
).pack()

tk.Label(
    root,
    text="BHARATH KUMAR S | 26MSDFR005",
    font=("Arial", 10),
    bg=BG,
    fg=MUTED
).pack(pady=5)

# ================= STATUS CARDS =================

cards = tk.Frame(root, bg=BG)
cards.pack(fill="x", padx=20, pady=12)

def create_card(title, value, color):
    frame = tk.Frame(cards, bg=PANEL)
    frame.pack(
        side="left",
        expand=True,
        fill="both",
        padx=5
    )

    tk.Label(
        frame,
        text=title,
        bg=PANEL,
        fg=MUTED,
        font=("Arial", 11)
    ).pack(pady=(12, 5))

    label = tk.Label(
        frame,
        text=value,
        bg=PANEL,
        fg=color,
        font=("Arial", 18, "bold")
    )
    label.pack(pady=(0, 12))

    return label

connection_label = create_card(
    "ESP32 CONNECTION", "OFFLINE", RED
)

device_label = create_card(
    "REGISTERED DEVICE", "Hiro", WHITE
)

presence_label = create_card(
    "DEVICE STATUS", "UNKNOWN", MUTED
)

rssi_label = create_card(
    "LIVE RSSI", "-- dBm", GREEN
)

count_label = create_card(
    "EVIDENCE RECORDS", "0", WHITE
)

integrity_label = create_card(
    "INTEGRITY", "NOT VERIFIED", MUTED
)

# ================= EVIDENCE TABLE =================

tk.Label(
    root,
    text="LIVE FORENSIC EVIDENCE",
    bg=BG,
    fg=WHITE,
    font=("Arial", 14, "bold")
).pack(anchor="w", padx=25)

table_frame = tk.Frame(root, bg=BG)
table_frame.pack(
    fill="both",
    expand=True,
    padx=25,
    pady=8
)

table = ttk.Treeview(
    table_frame,
    columns=HEADERS,
    show="headings",
    height=8
)

widths = [250, 110, 120, 120, 100]

for column, width in zip(HEADERS, widths):
    table.heading(column, text=column)
    table.column(column, width=width, anchor="center")

table.tag_configure("PRESENT", foreground=GREEN)
table.tag_configure("ABSENT", foreground=RED)
table.tag_configure("SEEN", foreground="#93c5fd")

scrollbar = ttk.Scrollbar(
    table_frame,
    orient="vertical",
    command=table.yview
)

table.configure(yscrollcommand=scrollbar.set)

scrollbar.pack(side="right", fill="y")
table.pack(fill="both", expand=True)

# ================= OUTPUT PANEL =================

output = tk.Text(
    root,
    height=8,
    bg="#020617",
    fg=GREEN,
    font=("Consolas", 10),
    wrap="word"
)

output.pack(fill="x", padx=25, pady=8)

def log(message):
    output.insert("end", str(message) + "\n")
    output.see("end")

# ================= STOP MONITORING =================

def stop_monitoring():

    global running, connection
    global file_handle, writer

    running = False

    if connection:
        connection.close()
        connection = None

    if file_handle:
        file_handle.close()
        file_handle = None

    writer = None

    connection_label.config(
        text="OFFLINE", fg=RED
    )

    presence_label.config(
        text="UNKNOWN", fg=MUTED
    )

    rssi_label.config(text="-- dBm")

    log("Monitoring stopped.")

    if evidence_file:
        log(f"Evidence file: {evidence_file.name}")

# ================= PROCESS SERIAL DATA =================

def process_event(line):

    if line == "SYSTEM,READY":
        presence_label.config(
            text="UNKNOWN", fg=MUTED
        )
        log("ESP32 initialized.")
        return

    parts = line.split(",")

    if len(parts) != 4:
        return

    event, elapsed, device, rssi = parts

    if event not in ("PRESENT", "SEEN", "ABSENT"):
        return

    try:
        int(elapsed)

        if event != "ABSENT":
            int(rssi)

    except ValueError:
        return

    timestamp = datetime.now(
        timezone.utc
    ).isoformat(timespec="milliseconds")

    row = [
        timestamp,
        event,
        elapsed,
        device,
        rssi
    ]

    writer.writerow(row)
    file_handle.flush()

    records.append(row)

    table.insert(
        "",
        "end",
        values=row,
        tags=(event,)
    )

    table.yview_moveto(1)

    device_label.config(text=device)

    count_label.config(
        text=str(len(records))
    )

    integrity_label.config(
        text="NOT VERIFIED", fg=MUTED
    )

    if event in ("PRESENT", "SEEN"):

        presence_label.config(
            text="PRESENT", fg=GREEN
        )

        rssi_label.config(
            text=f"{rssi} dBm"
        )

    else:

        presence_label.config(
            text="ABSENT", fg=RED
        )

        rssi_label.config(
            text="-- dBm"
        )

# ================= LIVE SERIAL READING =================

def read_serial():

    global serial_buffer

    if running and connection:

        try:

            available = connection.in_waiting

            if available:

                serial_buffer += connection.read(
                    min(available, 8192)
                )

                while b"\n" in serial_buffer:

                    raw, serial_buffer = (
                        serial_buffer.split(b"\n", 1)
                    )

                    line = raw.decode(
                        "utf-8", errors="replace"
                    ).strip()

                    process_event(line)

        except Exception as error:

            log(f"Serial error: {error}")
            stop_monitoring()

    root.after(100, read_serial)

# ================= START MONITORING =================

def start_monitoring():

    global connection, running
    global evidence_file, file_handle
    global writer, serial_buffer

    if running:
        messagebox.showinfo(
            "Monitoring",
            "Monitoring is already running."
        )
        return

    try:

        connection = serial.Serial(
            PORT,
            BAUD_RATE,
            timeout=0
        )

        filename = datetime.now().strftime(
            "dashboard_evidence_%Y%m%d_%H%M%S_%f.csv"
        )

        evidence_file = BASE_DIR / filename

        file_handle = evidence_file.open(
            "x",
            newline="",
            encoding="utf-8"
        )

        writer = csv.writer(file_handle)
        writer.writerow(HEADERS)
        file_handle.flush()

        records.clear()
        serial_buffer = b""

        for item in table.get_children():
            table.delete(item)

        count_label.config(text="0")

        integrity_label.config(
            text="NOT VERIFIED", fg=MUTED
        )

        presence_label.config(
            text="UNKNOWN", fg=MUTED
        )

        running = True

        connection_label.config(
            text="CONNECTED", fg=GREEN
        )

        log("ESP32 connected successfully.")
        log(f"Monitoring {PORT} at {BAUD_RATE} baud.")
        log(f"Evidence file: {filename}")

    except Exception as error:

        stop_monitoring()

        messagebox.showerror(
            "Connection Error",
            str(error)
        )

# ================= SELECT EVIDENCE =================

def select_evidence():

    filename = filedialog.askopenfilename(
        initialdir=BASE_DIR,
        title="Select Evidence File",
        filetypes=[("CSV Evidence", "*.csv")]
    )

    return Path(filename) if filename else None

# ================= FORENSIC ANALYSIS =================

def analyse_evidence():

    path = select_evidence()

    if not path:
        return

    try:

        with path.open(
            encoding="utf-8",
            newline=""
        ) as file:

            reader = csv.DictReader(file)

            if reader.fieldnames != HEADERS:
                raise ValueError(
                    "Invalid evidence CSV format."
                )

            rows = list(reader)

        valid = []

        for row in rows:

            if row["Event"] not in (
                "PRESENT", "SEEN", "ABSENT"
            ):
                raise ValueError(
                    "Invalid evidence record detected."
                )

            valid.append(row)

        present = sum(
            r["Event"] == "PRESENT" for r in valid
        )

        absent = sum(
            r["Event"] == "ABSENT" for r in valid
        )

        seen = sum(
            r["Event"] == "SEEN" for r in valid
        )

        signals = [
            int(r["RSSI_dBm"])
            for r in valid
            if r["RSSI_dBm"]
        ]

        report = [
            "\n===== FORENSIC ANALYSIS =====",
            f"File: {path.name}",
            f"Total Records: {len(valid)}",
            f"PRESENT Events: {present}",
            f"ABSENT Events: {absent}",
            f"SEEN Events: {seen}"
        ]

        if signals:

            report.extend([
                f"Strongest RSSI: {max(signals)} dBm",
                f"Weakest RSSI: {min(signals)} dBm",
                f"Average RSSI: {mean(signals):.2f} dBm"
            ])

        if valid:

            first = datetime.fromisoformat(
                valid[0]["Timestamp_UTC"]
            )

            last = datetime.fromisoformat(
                valid[-1]["Timestamp_UTC"]
            )

            duration = (last - first).total_seconds()

            report.append(
                f"Observation Duration: {duration:.2f} seconds"
            )

        report.append("\n--- FORENSIC TIMELINE ---")

        for row in valid:

            if row["Event"] in ("PRESENT", "ABSENT"):

                report.append(
                    f'{row["Timestamp_UTC"]} | '
                    f'{row["Event"]} | '
                    f'{row["Device_Name"]}'
                )

        result = "\n".join(report)

        log(result)

        messagebox.showinfo(
            "Forensic Analysis",
            result
        )

    except Exception as error:

        messagebox.showerror(
            "Analysis Error",
            str(error)
        )

# ================= SHA-256 =================

def calculate_hash(path):

    sha256 = hashlib.sha256()

    with path.open("rb") as file:

        for block in iter(
            lambda: file.read(65536), b""
        ):
            sha256.update(block)

    return sha256.hexdigest().upper()

# ================= GENERATE HASH =================

def generate_hash():

    if running:

        messagebox.showwarning(
            "Warning",
            "Stop monitoring before hashing evidence."
        )
        return

    path = select_evidence()

    if not path:
        return

    try:

        digest = calculate_hash(path)

        hash_path = path.with_suffix(
            ".sha256.txt"
        )

        if hash_path.exists():

            messagebox.showwarning(
                "Reference Exists",
                "Existing reference hash will not be overwritten."
            )
            return

        with hash_path.open(
            "x", encoding="utf-8"
        ) as file:

            file.write(digest + "\n")

        log("\n===== SHA-256 GENERATED =====")
        log(digest)
        log(f"Saved: {hash_path.name}")

        integrity_label.config(
            text="HASH SAVED", fg=GREEN
        )

        messagebox.showinfo(
            "SHA-256",
            digest
        )

    except Exception as error:

        messagebox.showerror(
            "Hash Error", str(error)
        )

# ================= VERIFY INTEGRITY =================

def verify_integrity():

    if running:

        messagebox.showwarning(
            "Warning",
            "Stop monitoring before verification."
        )
        return

    path = select_evidence()

    if not path:
        return

    reference = filedialog.askopenfilename(
        initialdir=BASE_DIR,
        title="Select Trusted SHA-256 Reference",
        filetypes=[("Text Files", "*.txt")]
    )

    if not reference:
        return

    try:

        original_hash = Path(reference).read_text(
            encoding="utf-8-sig"
        ).strip().upper()

        if len(original_hash) != 64 or any(
            c not in "0123456789ABCDEF"
            for c in original_hash
        ):
            raise ValueError(
                "Reference must contain one SHA-256 hash."
            )

        current_hash = calculate_hash(path)

        log("\n===== INTEGRITY VERIFICATION =====")
        log(f"Stored Hash: {original_hash}")
        log(f"Current Hash: {current_hash}")

        if original_hash == current_hash:

            integrity_label.config(
                text="VERIFIED", fg=GREEN
            )

            log("RESULT: TRUE - Hashes match.")

            messagebox.showinfo(
                "Integrity Verification",
                "PASS: Evidence matches the reference."
            )

        else:

            integrity_label.config(
                text="MISMATCH", fg=RED
            )

            log("RESULT: FALSE - Hash mismatch.")

            messagebox.showwarning(
                "Integrity Alert",
                "Evidence differs from the reference."
            )

    except Exception as error:

        messagebox.showerror(
            "Verification Error",
            str(error)
        )

# ================= TAMPERING TEST =================

def test_tampering():

    if running:

        messagebox.showwarning(
            "Warning",
            "Stop monitoring before tampering test."
        )
        return

    path = select_evidence()

    if not path:
        return

    if not messagebox.askyesno(
        "Tampering Demonstration",
        "Create and modify a duplicate file?\n"
        "The selected source will remain unchanged."
    ):
        return

    try:

        original_hash = calculate_hash(path)

        stamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        duplicate = BASE_DIR / (
            f"dashboard_tampered_{stamp}.csv"
        )

        shutil.copyfile(path, duplicate)

        with duplicate.open("ab") as file:

            file.write(b"\nTAMPERED_DATA\n")

        modified_hash = calculate_hash(duplicate)

        original_unchanged = (
            original_hash == calculate_hash(path)
        )

        tampering_detected = (
            original_hash != modified_hash
        )

        log("\n===== TAMPERING TEST =====")
        log(f"Source Hash: {original_hash}")
        log(f"Modified Hash: {modified_hash}")
        log(f"Source Unchanged: {original_unchanged}")
        log(f"Tampering Detected: {tampering_detected}")
        log(f"Duplicate: {duplicate.name}")

        passed = original_unchanged and tampering_detected

        messagebox.showinfo(
            "Tampering Test",
            f"Test Passed: {passed}\n"
            f"Source Unchanged: {original_unchanged}\n"
            f"Tampering Detected: {tampering_detected}"
        )

    except Exception as error:

        messagebox.showerror(
            "Tampering Error",
            str(error)
        )

# ================= EXPORT EVIDENCE =================

def export_evidence():

    if running:

        messagebox.showwarning(
            "Warning",
            "Stop monitoring before exporting."
        )
        return

    path = select_evidence()

    if not path:
        return

    destination = filedialog.asksaveasfilename(
        initialfile=path.name,
        defaultextension=".csv",
        filetypes=[("CSV Files", "*.csv")]
    )

    if destination:

        try:

            target = Path(destination)

            if target.exists():
                raise FileExistsError(
                    "Choose a new filename to avoid overwriting."
                )

            shutil.copyfile(path, target)

            log(f"Evidence exported: {target}")

        except Exception as error:

            messagebox.showerror(
                "Export Error",
                str(error)
            )

# ================= RESET DISPLAY =================

def reset_display():

    if running:

        messagebox.showwarning(
            "Warning",
            "Stop monitoring before resetting."
        )
        return

    for item in table.get_children():
        table.delete(item)

    records.clear()
    count_label.config(text="0")
    presence_label.config(text="UNKNOWN", fg=MUTED)
    rssi_label.config(text="-- dBm")
    integrity_label.config(
        text="NOT VERIFIED", fg=MUTED
    )

    output.delete("1.0", "end")
    log("Display reset. Evidence files preserved.")

# ================= CONTROL BUTTONS =================

buttons = tk.Frame(root, bg=BG)
buttons.pack(fill="x", padx=20, pady=10)

controls = [
    ("START MONITORING", start_monitoring, "#16a34a"),
    ("STOP MONITORING", stop_monitoring, "#dc2626"),
    ("ANALYSE EVIDENCE", analyse_evidence, BLUE),
    ("GENERATE SHA-256", generate_hash, "#7c3aed"),
    ("VERIFY INTEGRITY", verify_integrity, "#0d9488"),
    ("TEST TAMPERING", test_tampering, "#d97706"),
    ("EXPORT EVIDENCE", export_evidence, "#475569"),
    ("RESET DISPLAY", reset_display, "#475569")
]

for index, (name, command, color) in enumerate(controls):

    tk.Button(
        buttons,
        text=name,
        command=command,
        bg=color,
        fg=WHITE,
        activeforeground=WHITE,
        font=("Arial", 10, "bold"),
        relief="flat",
        cursor="hand2",
        pady=12
    ).grid(
        row=index // 4,
        column=index % 4,
        padx=5,
        pady=5,
        sticky="ew"
    )

for column in range(4):
    buttons.columnconfigure(column, weight=1)

# ================= FOOTER =================

tk.Label(
    root,
    text="ESP32 | BLE | Python | SHA-256 | Digital Forensics",
    bg=BG,
    fg=MUTED,
    font=("Arial", 10)
).pack(pady=8)

def close_app():
    stop_monitoring()
    root.destroy()

root.protocol("WM_DELETE_WINDOW", close_app)

log("Forensic Dashboard Ready.")
log("Connect ESP32 and click START MONITORING.")

root.after(100, read_serial)
root.mainloop()
