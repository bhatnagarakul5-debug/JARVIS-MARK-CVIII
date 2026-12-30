# 🤖 J.A.R.V.I.S. MARK CVIII (Mark 108 Sovereign Core)

> **Creator**: Akul Bhatnagar  
> **Origin**: India | **Established**: 2025  
> **Core Engine**: Gemini 2.5 Live Real-Time Audio & Vision + OpenRouter / OmniRoute Fallback  
> **Native Exoskeleton**: Compiled Multi-Core Rust (`jarvis_rust_core v108.11.0` — 63 Subsystems, ~124 MB Boot RAM, Zero Browser Bloat)

![JARVIS Banner](face.png)

---

## 🌟 Overview

**J.A.R.V.I.S. MARK CVIII (Mark 108 Sovereign Core)** is a local-first, ultra-low-latency AI desktop co-pilot built for Windows (with macOS/Linux script support). It pairs real-time voice and vision intelligence with a **compiled 63-subsystem Rust exoskeleton** (`jarvis_rust_core`) and a lightweight **native PyQt6 interface** (zero Electron / zero Chromium overhead), delivering 70+ live tools spanning desktop automation, local OCR, executive document generation, telephony, mobile Telegram control, and instant privacy safeguards.

---

## 📥 Every Way to Download & Set Up on Your Device

Choose whichever method fits you best — from zero-code 1-click download to a standalone Windows `.exe` or silent mobile control.

### Method 1 — 1-Click ZIP Download *(Easiest — No Git Required)*
1. Download the repository directly as a ZIP:  
   **[Download JARVIS-MARK-CVIII.zip](https://github.com/bhatnagarakul5-debug/JARVIS-MARK-CVIII/archive/refs/heads/main.zip)**
2. Extract it anywhere on your PC (even a portable folder or USB drive).
3. Double-click **`setup.bat`** — it automatically detects Python, enables Windows Long Paths, creates an isolated `venv`, installs all Python dependencies + the prebuilt **Rust Exoskeleton wheel**, and creates `config/api_keys.json`.
4. Launch JARVIS silently with **`JARVIS_Launcher.vbs`** (or **`main.bat`**).

### Method 2 — Git Clone *(Recommended for Easy 1-Command Updates)*
```bash
git clone https://github.com/bhatnagarakul5-debug/JARVIS-MARK-CVIII.git
cd JARVIS-MARK-CVIII
```
- **Windows**: Double-click **`setup.bat`** (or run `.\setup.bat`).
- **macOS / Linux**:
  ```bash
  chmod +x setup.sh main.sh && ./setup.sh
  ```
- **Update anytime later**: Run `git pull` inside the folder.

### Method 3 — One-Line Windows PowerShell Quick-Download *(Fastest Terminal Setup)*
Open PowerShell anywhere you want JARVIS installed and paste:
```powershell
Invoke-WebRequest "https://github.com/bhatnagarakul5-debug/JARVIS-MARK-CVIII/archive/refs/heads/main.zip" -OutFile "JARVIS.zip"; Expand-Archive "JARVIS.zip" -DestinationPath "."; Remove-Item "JARVIS.zip"; Rename-Item "JARVIS-MARK-CVIII-main" "JARVIS-MARK-CVIII"; Set-Location "JARVIS-MARK-CVIII"; .\setup.bat
```

### Method 4 — Build a Standalone Windows Desktop App (`.exe` + Icon + Shortcuts)
Turn JARVIS into a self-contained Windows GUI application with `jarvis_icon.ico`, Desktop + Start Menu shortcuts, and zero terminal windows:
```powershell
.\venv\Scripts\python.exe build_standalone.py
```
- Outputs **`dist\JARVIS_MARK_CVIII\JARVIS_MARK_CVIII.exe`** with writable `config/`, `memory/`, and `actions/` staged right beside it.
- Verify health anytime with:
  ```powershell
  .\venv\Scripts\python.exe main.py --smoke-test
  ```

### Method 5 — Control Discreetly from Your Phone *(Telegram Remote Bridge)*
Run JARVIS silently on your PC and operate it completely from your phone — zero screen activity required on your desktop:
1. Create a private bot with [@BotFather](https://t.me/BotFather) on Telegram.
2. Add `"telegram_bot_token"` and `"telegram_chat_id"` to `config/api_keys.json`.
3. Text commands, request files, trigger actions, or send photos directly to your private bot from anywhere.

---

## 🔑 30-Second API Key Setup

Get a free Gemini API key from **[Google AI Studio](https://aistudio.google.com/app/apikey)**.

- **Built-in Setup Screen (No File Editing Needed)**: Simply launch JARVIS — if `config/api_keys.json` is empty or missing, a clean dark **First-Boot Setup Overlay** pops up automatically so you can paste your key and click **Start**.
- **Or Edit Manually** (`config/api_keys.json` — strictly ignored by `.gitignore` and never uploaded):
  ```json
  {
      "gemini_api_key": "YOUR_GEMINI_API_KEY_HERE",
      "openrouter_api_key": "OPTIONAL_OPENROUTER_KEY",
      "os_system": "windows",
      "telegram_bot_token": "OPTIONAL_TELEGRAM_BOT_TOKEN",
      "telegram_chat_id": "OPTIONAL_YOUR_NUMERIC_CHAT_ID"
  }
  ```
  *(Only `gemini_api_key` is required to start; OpenRouter, Telegram, Email, and WhatsApp fields are optional.)*

---

## 🕶️ How to Run & Use J.A.R.V.I.S. Discreetly (Stealth & Quiet Workflow)

JARVIS is built so you can run it smoothly in an office, classroom, library, or shared room **without terminal windows, loud voice alerts, or cluttered overlays**.

### 1. Silent Windowless Launchers *(Zero Command Prompt Window)*
| Launcher | Platform | Behavior |
| :--- | :--- | :--- |
| **`JARVIS_Launcher.vbs`** | Windows *(Most Discreet)* | Launches via `pythonw.exe` through Windows Script Host with **0 console flash** — ideal for Desktop/Taskbar shortcuts. |
| **`Launch_JARVIS.pyw`** | Windows | Double-click windowless Python launcher (`pythonw.exe`). |
| **`main.bat`** | Windows | Runs `pythonw.exe` in the background (`start "" /B`) and exits CMD immediately. |
| **`./main.sh`** | macOS / Linux | Automatically uses `venv/bin/python` if present. |

### 2. Auto-Start Silently When Your PC Boots *(Optional)*
1. Right-click **`JARVIS_Launcher.vbs`** → **Create shortcut** (optionally set its icon to `jarvis_icon.ico` under *Properties → Change Icon*).
2. Press **`Win + R`**, type **`shell:startup`**, and press Enter.
3. Drop the shortcut into that folder — JARVIS will boot silently in the background every time you sign in.

### 3. Ultra-Low-Profile UI Modes *(Switch Anytime in 1 Click or via Tray)*
- **Floating Holographic Orb (`orb` mode — Default)**:
  - Compact `86×86 px` solid glowing orb with an expandable frosted-glass command capsule.
  - Click **`<`** or press **`Esc`** to retract the capsule so only the tiny floating orb stays visible. Drag it anywhere on screen.
- **Tactical Stealth Blade (`blade` mode — Maximum Discretion)**:
  - Click **`BLADE`** (or right-click the **System Tray icon → Switch UI Mode**) to dock a slim **`700×28 px`** strip neatly into the top-right titlebar dead-zone.
  - Auto-dims to **75% opacity** when idle (**0% idle UI CPU**) and snaps crisp on hover.
  - Click **`_`** to collapse the entire bar into a tiny **`68×22 px`** **`M-CVIII`** corner micro-tag!
- **System Tray Control**: Right-click the J.A.R.V.I.S. tray icon anytime to **Show / Focus**, **Switch UI Mode (Orb / Blade)**, or **Exit**.

### 4. Silent Keyboard & Quiet-Room Controls *(No Need to Speak Aloud)*
| Shortcut / Action | What It Does |
| :--- | :--- |
| **`F4`** | Instantly **mute / unmute** the microphone (use JARVIS 100% silently via text). |
| **`Ctrl + Space`** | Pop open the 1-line silent command bar immediately — type your request and hit **Enter**. |
| **`Esc`** | Instantly hide the command bar and telemetry drawer. |
| **Drag & Drop Any File** | Drop a `.pdf`, `.docx`, `.pptx`, image, or code file directly onto the Orb or Blade to analyze silently. |
| **Double-Tap `Esc` / Mouse Wiggle** | **Rust Sovereign Pilot Panic Brake** — immediately aborts active desktop mouse/keyboard automation. |

### 5. Instant Privacy & Security Guardrails
- **👻 Ghost Protocol**: Say or type **`ghost protocol`** to minimize all active windows (`Win + D`), mute audio, and wipe the clipboard in milliseconds via native Rust Win32 calls.
- **🔐 Protocol Blackout**: Say or type **`protocol blackout`** to engage passkey workstation lockdown and wipe sensitive clipboard entries (`unlock <passkey>` to restore).
- **🛡️ Pre-Cloud Secret Redaction**: Native Rust automatically scrubs API keys, Bearer/JWT tokens, passwords, OTPs, and Luhn-validated card numbers before text leaves your device, and blocks automation on password/banking fields.
- **🎙️ Local Owner Voice ID**: Say or type **`learn my voice`** to enroll a local 36-dim MFCC voiceprint in pure Rust (stored only on your device; remove anytime with **`forget my voice`**).

---

## ⚡ Core Capabilities (MARK CVIII `v108.11.0`)

1. **🦀 63-Subsystem Native Rust Exoskeleton (`jarvis_rust_core`)**: Cryptographic `IntegritySeal`, prompt-injection firewall, pre-cloud credential scrubber, Windows WinRT local OCR, pure-Rust Voice ID, Sovereign Pilot panic brake & command parser, sub-millisecond zero-LLM Win32 OS commands (media, volume, lock, show desktop), BM25 + vector cosine memory search, volumetric orb shader, RAM working-set trimmer, and Rust Speech Coach.
2. **🗣️ Natural Spoken Voice & Rust Speech Coach**: Live Gemini 2.5 audio with real-time speech sanitization (never reads markdown symbols, raw paths, URLs, or snake_case tool names aloud) and calm, concise British diction.
3. **🖥️ Sovereign Pilot Desktop Automation & Local OCR**: Controls apps, clicks/types safely with risk classification (`SAFE` / `CONFIRM` / `BLOCKED`), reads on-screen text locally via Windows WinRT OCR with secret-line redaction.
4. **📄 Executive Document & Research Suite**: Builds polished `.docx` reports, `.pptx` slide decks, `.pdf` briefs, and `.xlsx` spreadsheets backed by deterministic math, citation, and post-render QA gates.
5. **📞 Autonomous Live Calls & AI Telephony**: Full-duplex voice calls via WhatsApp Desktop / Phone Link with seamless live takeover (`"JARVIS, I'm here to take over"` or `/takeover` on Telegram).
6. **📁 Smart Downloads & File Watcher**: Monitors incoming downloads, summarizes PDFs/documents, and auto-organizes files.
7. **🔴 War Mode (House Party Protocol)**: Shifts HUD from Electric Cyan to Crimson Red & Ember Gold and pins process performance to `HIGH_PRIORITY_CLASS`.
8. **🛠️ Stark Project Auto-Pilot & Dev Agents**: Scaffolds `Python`, `DaVinci Video`, `Web`, and `C++` workspaces and opens them in VS Code.
9. **📱 Telegram Remote Control & WhatsApp Engine**: 2-way mobile command center, photo analysis, and passcode-protected WhatsApp chat management.
10. **🎧 Spotify Voice DJ & DaVinci Resolve Editor**: Mood-matched music playback plus timeline cuts, markers, page switching, and color workflows in DaVinci Resolve.
11. **🎭 12-State Emotional Spectrum & Human Reactions**: Adapts tone across 12 constructive and critical states (`TACTICAL`, `EMPATHETIC`, `WITTY`, `SKEPTICAL`, `CHALLENGING`, `VIGILANT`, and more) with dynamic HUD aura response.
12. **⚖️ Hardware Equilibrium & Overload Governor**: Monitors CPU, GPU, RAM, VRAM, and network latency, dynamically throttling HUD FPS and trimming working-set memory so JARVIS stays lightweight alongside heavy apps or games.

---

## 🛠️ Troubleshooting & Verification

- Check **[TROUBLESHOOTING.md](TROUBLESHOOTING.md)** for instant fixes to Windows Python PATH aliases, `MAX_PATH`, `PyAudio`, or API key setup.
- Run the built-in test & security suite anytime:
  ```powershell
  .\venv\Scripts\python.exe -m pytest tests/ -v
  .\venv\Scripts\python.exe security_audit.py
  .\venv\Scripts\python.exe main.py --smoke-test
  ```

---

## 🔒 Security & Privacy Guarantee

All personal API keys, settings, voiceprints, face profiles, local memory databases, and smoke-test logs are strictly excluded via [`.gitignore`](.gitignore) and audited by [`security_audit.py`](security_audit.py). See **[PRIVACY_POLICY.md](PRIVACY_POLICY.md)** for full details.

---

### 🇮🇳 Developed with ❤️ by Akul Bhatnagar (India, 2025)
