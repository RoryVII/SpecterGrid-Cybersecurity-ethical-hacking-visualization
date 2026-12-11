# 🛡️ SpecterGrid: Cyber Range — Done By RA

> **Interactive Ethical Hacking, Normal-to-Attack Visualizer & CEH Defense Studio for Windows**

**SpecterGrid** is a 100% self-contained, visual ethical hacking sandbox inspired by Certified Ethical Hacker (CEH) concepts. Watch how enterprise systems operate normally, trigger live attacks to see packet flows, SQL query trees, and GPU password cracking in real time, and engage Blue-Team countermeasures to neutralize each threat—with zero real network traffic ever leaving your machine.

### 🖥️ Visual Tour: Normal → Attack → Defense

#### 1. 🟢 Normal Operations (Healthy Baseline)

See how legitimate users, clean packets, and everyday systems communicate before any threat occurs.

![SpecterGrid Normal Operations](norm_sc.png)

#### 2. 🔴 Attacker Mode (Live Exploit in Progress)

Trigger real-time attack vectors—watch ARP tables poison, SQL query trees break open, botnets flood TCP queues, and GPUs race to crack weak hashes.

![SpecterGrid Attacker Mode](attacker_sc.png)

#### 3. 🛡️ Defending Mode (Blue-Team Shield Engaged)

Activate enterprise countermeasures—Dynamic ARP Inspection, Prepared Statements, SYN Cookies, CSP, EDR containment, and DPoP Token Binding—to block the attack live.

![SpecterGrid Defending Mode](defender_sc.png)

### ✨ Interactive CEH Cyber Labs (8 Modules)

1. 🌐 **ARP Spoofing & MITM Wiretap** (`MITRE T1557.002`) — Gratuitous ARP poisoning vs. Switch Dynamic ARP Inspection (DAI) & TLS 1.3.

2. 💉 **SQL Injection (SQLi)** (`MITRE T1190`) — `' OR '1'='1' --` & `UNION SELECT` AST manipulation vs. Parameterized Prepared Statements.

3. 📜 **Stored Cross-Site Scripting (XSS)** (`MITRE T1059.007`) — Unsafe `innerHTML` script execution vs. HTML entity escaping & CSP.

4. 🌊 **DDoS TCP SYN Flood** (`MITRE T1498.001`) — 32-slot kernel `SYN_RECV` backlog saturation vs. Stateless SYN Cookies & Edge Scrubbing.

5. 🔐 **Password & Hash Vault** (`MITRE T1110.002`) — Real cryptographic `hashlib` entropy analyzer & 3-lane GPU cracking race (MD5, SHA-256, Salted Argon2id).

6. 🔒 **Ransomware Kill Chain** (`MITRE T1566 → T1486`) — Macro execution, `vssadmin` shadow wipe & AES-256/RSA-4096 file locking vs. EDR & Immutable WORM Backups.

7. 💻 **OS Command Injection** (`MITRE T1059.004`) — `; bash -i` reverse shell callbacks vs. `shell=False` argument arrays & Egress Firewalls.

8. 🔑 **Session Hijacking & Token Replay** (`MITRE T1550.004`) — Stolen cookie/JWT replay bypassing MFA vs. Device Token Binding (DPoP) & Token Rotation.

Plus: **Click-to-Inspect Network Nodes**, a **Live Activity & Hex Sniffer** (with `.md` lab report export), **How It Works** breakdowns, and a **16-Question CEH Exam Quiz**.

### 🚀 Quick Start

#### Option 1: Standalone `.exe` (No Python Required)

1. Go to the [**Releases**](https://github.com/RoryVII/SpecterGrid-Cybersecurity-ethical-hacking-visualization/releases) page and download **`SpecterGrid.exe`**.

2. Double-click to launch *(if Windows SmartScreen appears, click **More info → Run anyway**)*.

#### Option 2: Run from Source (`.py`)

1. **Install dependencies:**

   ```
   pip install -r requirements.txt
   
   ```

2. **Launch SpecterGrid:**

   ```
   python specter_grid.py
   
   ```

### 🛠️ Build a Single Portable `.exe` Yourself

```
py -m PyInstaller --noconfirm --clean --onefile --windowed --noupx --name "SpecterGrid" --icon "logo.ico" --add-data "logo.ico;." --add-data "logo.png;." specter_grid.py

```

### ☕ Support the Journey

Enjoying **SpecterGrid**? If you'd like to support my journey, you can [**Buy Me A Coffee? :3**](https://www.paypal.com/ncp/payment/VT3V6ALUF2UQA)

### ⚠️ Educational Disclaimer & License

**SpecterGrid** is strictly an offline, visual educational simulator built with [PyQt6](https://www.riverbankcomputing.com/software/pyqt/). It performs **no** live network scanning, packet injection, or exploitation.

Released under the **MIT License** — see [`LICENSE`](LICENSE) for details.