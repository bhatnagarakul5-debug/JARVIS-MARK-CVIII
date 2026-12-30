//! Phase 10 (J.A.R.V.I.S. MARK CVIII Sovereign Pilot Safety, Local OCR, Voice ID & Instant Rust Core)
//! ==========================================================================
//! Native compiled Rust implementations for:
//! 1. `pilot_panic_guard`     — Win32 Double-Esc + human mouse-wiggle emergency abort
//! 2. `credential_stripper`   — Pre-cloud API key / token / OTP / Luhn credit-card scrubber + sensitive UI lock
//! 3. `local_screen_ocr`      — Local Windows WinRT OcrEngine runner + Rust secret-line redactor
//! 4. `voice_id_rust`         — Pure-Rust 36-dim Log-Mel MFCC + delta speaker voiceprint enrollment & verification
//! 5. `pilot_command_parser`  — One-line-per-command streaming Pilot parser, UI control compactor & risk classifier
//! 6. `instant_rust_commands` — Sub-millisecond zero-LLM Win32 OS command dispatcher (media, volume, lock, desktop)

use pyo3::prelude::*;
use regex::Regex;
use std::collections::{HashMap, HashSet};
use std::f32::consts::PI;
use std::fs;
use std::path::Path;
use std::sync::{Mutex, OnceLock};
use std::time::{SystemTime, UNIX_EPOCH};

// ============================================================================
// 1. WIN32 DOUBLE-ESC & MOUSE-WIGGLE PANIC BRAKE (`pilot_panic_guard`)
// ============================================================================

#[cfg(target_os = "windows")]
#[repr(C)]
#[derive(Clone, Copy, Default)]
struct WinPoint {
    x: i32,
    y: i32,
}

#[cfg(target_os = "windows")]
extern "system" {
    fn GetAsyncKeyState(v_key: i32) -> i16;
    fn GetCursorPos(lp_point: *mut WinPoint) -> i32;
    fn keybd_event(b_vk: u8, b_scan: u8, dw_flags: u32, dw_extra_info: usize);
    fn LockWorkStation() -> i32;
}

#[derive(Default)]
struct PanicBrakeState {
    armed: bool,
    expected_x: i32,
    expected_y: i32,
    mouse_threshold_px: i32,
    double_esc_window_ms: u64,
    last_esc_down: bool,
    last_esc_tap_ms: u64,
    tripped_reason: String,
}

static PANIC_BRAKE: OnceLock<Mutex<PanicBrakeState>> = OnceLock::new();

fn panic_state() -> &'static Mutex<PanicBrakeState> {
    PANIC_BRAKE.get_or_init(|| Mutex::new(PanicBrakeState::default()))
}

fn now_epoch_ms() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0)
}

fn read_live_cursor() -> Option<(i32, i32)> {
    #[cfg(target_os = "windows")]
    unsafe {
        let mut pt = WinPoint::default();
        if GetCursorPos(&mut pt) != 0 {
            return Some((pt.x, pt.y));
        }
    }
    None
}

fn is_escape_key_down() -> bool {
    #[cfg(target_os = "windows")]
    unsafe {
        const VK_ESCAPE: i32 = 0x1B;
        (GetAsyncKeyState(VK_ESCAPE) as u16 & 0x8000) != 0
    }
    #[cfg(not(target_os = "windows"))]
    {
        false
    }
}

#[pyfunction]
#[pyo3(signature = (mouse_threshold_px=120, double_esc_window_ms=750))]
pub fn pilot_arm_panic_brake_rust(mouse_threshold_px: i32, double_esc_window_ms: u64) -> (i32, i32) {
    let (cx, cy) = read_live_cursor().unwrap_or((0, 0));
    if let Ok(mut st) = panic_state().lock() {
        st.armed = true;
        st.expected_x = cx;
        st.expected_y = cy;
        st.mouse_threshold_px = mouse_threshold_px.max(20);
        st.double_esc_window_ms = double_esc_window_ms.max(150);
        st.last_esc_down = is_escape_key_down();
        st.last_esc_tap_ms = 0;
        st.tripped_reason.clear();
    }
    (cx, cy)
}

#[pyfunction]
pub fn pilot_update_expected_cursor_rust(x: i32, y: i32) {
    if let Ok(mut st) = panic_state().lock() {
        st.expected_x = x;
        st.expected_y = y;
    }
}

#[pyfunction]
pub fn pilot_disarm_panic_brake_rust() {
    if let Ok(mut st) = panic_state().lock() {
        st.armed = false;
        st.last_esc_tap_ms = 0;
        st.tripped_reason.clear();
    }
}

#[pyfunction]
pub fn pilot_check_mouse_displacement_rust(
    expected_x: i32,
    expected_y: i32,
    actual_x: i32,
    actual_y: i32,
    threshold_px: i32,
) -> bool {
    let dx = (actual_x - expected_x) as f64;
    let dy = (actual_y - expected_y) as f64;
    (dx * dx + dy * dy).sqrt() >= (threshold_px.max(1) as f64)
}

#[pyfunction]
#[pyo3(signature = (now_ms, window_ms=750))]
pub fn pilot_record_escape_tap_rust(now_ms: u64, window_ms: u64) -> bool {
    if let Ok(mut st) = panic_state().lock() {
        let prev = st.last_esc_tap_ms;
        st.last_esc_tap_ms = now_ms;
        if prev > 0 && now_ms >= prev && (now_ms - prev) <= window_ms.max(150) {
            st.tripped_reason = "double_escape".to_string();
            return true;
        }
    }
    false
}

#[pyfunction]
pub fn pilot_check_panic_brake_rust() -> (bool, String) {
    let Ok(mut st) = panic_state().lock() else {
        return (false, String::new());
    };
    if !st.armed {
        return (false, String::new());
    }
    if !st.tripped_reason.is_empty() {
        return (true, st.tripped_reason.clone());
    }

    // 1. Rising-edge Escape double-tap detection
    let esc_now = is_escape_key_down();
    if esc_now && !st.last_esc_down {
        let t = now_epoch_ms();
        let prev = st.last_esc_tap_ms;
        st.last_esc_tap_ms = t;
        if prev > 0 && t >= prev && (t - prev) <= st.double_esc_window_ms {
            st.tripped_reason = "double_escape".to_string();
            st.last_esc_down = esc_now;
            return (true, st.tripped_reason.clone());
        }
    }
    st.last_esc_down = esc_now;

    // 2. Human mouse-wiggle detection away from last automated cursor location
    if let Some((cx, cy)) = read_live_cursor() {
        if pilot_check_mouse_displacement_rust(
            st.expected_x,
            st.expected_y,
            cx,
            cy,
            st.mouse_threshold_px,
        ) {
            st.tripped_reason = "mouse_moved".to_string();
            return (true, st.tripped_reason.clone());
        }
    }

    (false, String::new())
}

// ============================================================================
// 2. CREDENTIAL & SECRET SCRUBBER + SENSITIVE UI LOCK (`credential_stripper`)
// ============================================================================

fn luhn_valid(digits: &str) -> bool {
    let mut sum = 0u32;
    let mut double = false;
    let mut count = 0usize;
    for ch in digits.chars().rev() {
        if let Some(d) = ch.to_digit(10) {
            count += 1;
            let mut val = d;
            if double {
                val *= 2;
                if val > 9 {
                    val -= 9;
                }
            }
            sum += val;
            double = !double;
        }
    }
    (13..=19).contains(&count) && sum % 10 == 0
}

#[pyfunction]
pub fn scrub_credentials_for_cloud_rust(text: &str) -> (String, Vec<String>) {
    static PATS: OnceLock<Vec<(&'static str, Regex)>> = OnceLock::new();
    static CARD_RE: OnceLock<Regex> = OnceLock::new();

    let pats = PATS.get_or_init(|| {
        vec![
            (
                "private_key",
                Regex::new(r"(?s)-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----")
                    .unwrap(),
            ),
            ("google_api_key", Regex::new(r"AIza[0-9A-Za-z\-_]{35}").unwrap()),
            ("nvidia_api_key", Regex::new(r"nvapi-[0-9A-Za-z\-_]{20,}").unwrap()),
            ("openrouter_key", Regex::new(r"sk-or-(?:v1-)?[0-9A-Za-z\-_]{20,}").unwrap()),
            ("anthropic_key", Regex::new(r"sk-ant-[0-9A-Za-z\-_]{20,}").unwrap()),
            ("api_key", Regex::new(r"\bsk-[A-Za-z0-9_\-]{20,}").unwrap()),
            ("aws_access_key", Regex::new(r"\bAKIA[0-9A-Z]{16}\b").unwrap()),
            ("github_token", Regex::new(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b").unwrap()),
            ("github_pat", Regex::new(r"\bgithub_pat_[A-Za-z0-9_]{22,}\b").unwrap()),
            ("slack_token", Regex::new(r"\bxox[baprs]-[0-9A-Za-z\-]{10,}\b").unwrap()),
            ("telegram_token", Regex::new(r"\b\d{8,10}:[A-Za-z0-9_\-]{35}\b").unwrap()),
            (
                "bearer_token",
                Regex::new(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]{16,}=*").unwrap(),
            ),
            (
                "secret_assignment",
                Regex::new(r#"(?i)\b(password|passwd|passcode|otp|one[-_ ]time[-_ ]code|cvv|cvc|pin|secret_key|api_secret|access_token)\s*[:=]\s*["']?([^\s"',;}{]{3,64})["']?"#)
                    .unwrap(),
            ),
        ]
    });

    let card_re = CARD_RE.get_or_init(|| Regex::new(r"\b(?:\d[ \-]?){13,19}\b").unwrap());

    let mut out = text.to_string();
    let mut found: Vec<String> = Vec::new();
    let mut seen: HashSet<&'static str> = HashSet::new();

    for (label, re) in pats.iter() {
        if re.is_match(&out) {
            if seen.insert(label) {
                found.push((*label).to_string());
            }
            if *label == "secret_assignment" {
                out = re.replace_all(&out, "$1=[REDACTED:secret]").to_string();
            } else {
                let tag = format!("[REDACTED:{label}]");
                out = re.replace_all(&out, tag.as_str()).to_string();
            }
        }
    }

    // Luhn-verified payment card detection (avoids false positives on order IDs / phone numbers)
    let mut card_hit = false;
    let replaced_cards = card_re.replace_all(&out, |caps: &regex::Captures| {
        let m = caps.get(0).map(|x| x.as_str()).unwrap_or("");
        let digits: String = m.chars().filter(|c| c.is_ascii_digit()).collect();
        if luhn_valid(&digits) {
            card_hit = true;
            "[REDACTED:payment_card]".to_string()
        } else {
            m.to_string()
        }
    });
    if card_hit {
        out = replaced_cards.into_owned();
        found.push("payment_card".to_string());
    }

    (out, found)
}

#[pyfunction]
#[pyo3(signature = (target_name, window_title=""))]
pub fn is_sensitive_ui_target_rust(target_name: &str, window_title: &str) -> (bool, String) {
    let target_low = target_name.trim().to_lowercase();
    let win_low = window_title.trim().to_lowercase();
    let combined = format!("{target_low} {win_low}");

    const FIELD_BLOCKLIST: &[(&str, &str)] = &[
        ("password", "password_field"),
        ("passwd", "password_field"),
        ("passcode", "password_field"),
        ("pin code", "pin_field"),
        ("enter pin", "pin_field"),
        ("cvv", "payment_cvv_field"),
        ("cvc", "payment_cvv_field"),
        ("card number", "payment_card_field"),
        ("credit card", "payment_card_field"),
        ("debit card", "payment_card_field"),
        ("otp", "otp_field"),
        ("one-time code", "otp_field"),
        ("two-factor", "otp_field"),
        ("2fa", "otp_field"),
        ("recovery phrase", "crypto_seed_field"),
        ("seed phrase", "crypto_seed_field"),
        ("private key", "private_key_field"),
    ];

    for (kw, reason) in FIELD_BLOCKLIST {
        if target_low.contains(kw) {
            return (true, format!("Blocked sensitive input target ({reason})"));
        }
    }

    const APP_BLOCKLIST: &[(&str, &str)] = &[
        ("1password", "password_manager"),
        ("bitwarden", "password_manager"),
        ("keepass", "password_manager"),
        ("lastpass", "password_manager"),
        ("dashlane", "password_manager"),
        ("windows security", "os_credential_prompt"),
        ("credential manager", "os_credential_prompt"),
        ("netbanking", "banking_app"),
        ("internet banking", "banking_app"),
        ("hdfc bank", "banking_app"),
        ("icici bank", "banking_app"),
        ("sbi online", "banking_app"),
        ("razorpay", "payment_gateway"),
        ("stripe checkout", "payment_gateway"),
        ("paypal", "payment_gateway"),
        ("metamask", "crypto_wallet"),
    ];

    for (kw, reason) in APP_BLOCKLIST {
        if combined.contains(kw) {
            return (true, format!("Blocked sensitive app/window ({reason})"));
        }
    }

    (false, String::new())
}

// ============================================================================
// 3. LOCAL WINDOWS OCR SCREEN READER + SECRET FILTER (`local_screen_ocr`)
// ============================================================================

#[pyfunction]
pub fn filter_and_redact_ocr_lines_rust(lines: Vec<String>) -> (String, bool, usize) {
    static SECRET_LINE_RE: OnceLock<Regex> = OnceLock::new();
    let secret_re = SECRET_LINE_RE.get_or_init(|| {
        Regex::new(r"(?i)\b(password|passcode|pass\s*code|pin|cvv|cvc|otp|one[- ]time|seed\s*phrase|recovery\s*key)\b|पासवर्ड")
            .unwrap()
    });

    let mut cleaned: Vec<String> = Vec::new();
    let mut seen: HashSet<String> = HashSet::new();
    let mut has_secret_field = false;
    let mut redacted_count = 0usize;

    for raw in lines {
        let line = raw.split_whitespace().collect::<Vec<_>>().join(" ");
        if line.is_empty() {
            continue;
        }
        if secret_re.is_match(&line) {
            has_secret_field = true;
            redacted_count += 1;
            cleaned.push("[REDACTED_SECRET_FIELD]".to_string());
            continue;
        }
        let (scrubbed, found) = scrub_credentials_for_cloud_rust(&line);
        if !found.is_empty() {
            has_secret_field = true;
            redacted_count += found.len();
        }
        let norm = scrubbed.to_lowercase();
        if seen.insert(norm) {
            cleaned.push(scrubbed);
        }
    }

    (cleaned.join("\n"), has_secret_field, redacted_count)
}

#[pyfunction]
pub fn run_windows_local_ocr_rust(py: Python<'_>, image_path: &str) -> (bool, String, bool, usize) {
    let img_path = image_path.to_string();
    py.allow_threads(move || {
        if !Path::new(&img_path).is_file() {
            return (false, format!("OCR image not found: {img_path}"), false, 0);
        }

        #[cfg(target_os = "windows")]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NO_WINDOW: u32 = 0x0800_0000;

            // Built-in Windows WinRT OcrEngine — 100% offline, nothing leaves the PC.
            let abs_path = fs::canonicalize(&img_path)
                .map(|p| p.to_string_lossy().trim_start_matches(r"\\?\").to_string())
                .unwrap_or_else(|_| img_path.clone());

            let ps_script = r#"
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
[void][Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
[void][Windows.Graphics.Imaging.SoftwareBitmap, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
[void][Windows.Media.Ocr.OcrEngine, Windows.Media.Ocr, ContentType = WindowsRuntime]
[void][Windows.Media.Ocr.OcrResult, Windows.Media.Ocr, ContentType = WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
})[0]
function AwaitWinRT($winRtTask, $resultType) {
    $netTask = $asTaskGeneric.MakeGenericMethod($resultType).Invoke($null, @($winRtTask))
    $netTask.Wait(-1) | Out-Null
    return $netTask.Result
}
$imgPath = [System.IO.Path]::GetFullPath($env:JARVIS_OCR_IMG)
$file = AwaitWinRT ([Windows.Storage.StorageFile]::GetFileFromPathAsync($imgPath)) ([Windows.Storage.StorageFile])
$stream = AwaitWinRT ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$decoder = AwaitWinRT ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bitmap = AwaitWinRT ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages()
if ($null -eq $engine) { throw 'Windows OcrEngine language pack unavailable' }
$res = AwaitWinRT ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
foreach ($line in $res.Lines) { Write-Output $line.Text }
"#;
            let output = std::process::Command::new("powershell.exe")
                .creation_flags(CREATE_NO_WINDOW)
                .env("JARVIS_OCR_IMG", &abs_path)
                .args([
                    "-NoProfile",
                    "-NonInteractive",
                    "-ExecutionPolicy",
                    "Bypass",
                    "-Command",
                    ps_script,
                ])
                .output();

            match output {
                Ok(out) if out.status.success() => {
                    let stdout = String::from_utf8_lossy(&out.stdout);
                    let raw_lines: Vec<String> = stdout.lines().map(|l| l.to_string()).collect();
                    let (clean, has_secret, redacted) = filter_and_redact_ocr_lines_rust(raw_lines);
                    (true, clean, has_secret, redacted)
                }
                Ok(out) => {
                    let err = String::from_utf8_lossy(&out.stderr).trim().to_string();
                    (false, format!("Local OCR unavailable: {err}"), false, 0)
                }
                Err(e) => (false, format!("Local OCR launch failed: {e}"), false, 0),
            }
        }

        #[cfg(not(target_os = "windows"))]
        {
            (false, "Windows local OCR is only available on Windows.".to_string(), false, 0)
        }
    })
}

// ============================================================================
// 4. PURE-RUST SPEAKER VOICEPRINT ENGINE (`voice_id_rust`)
// ============================================================================

fn hz_to_mel(hz: f32) -> f32 {
    2595.0 * (1.0 + hz / 700.0).log10()
}

fn mel_to_hz(mel: f32) -> f32 {
    700.0 * (10.0_f32.powf(mel / 2595.0) - 1.0)
}

fn l2_normalize(v: &mut [f32]) {
    let norm = v.iter().map(|x| x * x).sum::<f32>().sqrt();
    if norm > 1e-8 {
        for x in v.iter_mut() {
            *x /= norm;
        }
    }
}

fn compute_voiceprint_internal(pcm_bytes: &[u8], sample_rate: u32) -> Vec<f32> {
    let sr = sample_rate.clamp(8000, 48000) as f32;
    let n_samples = pcm_bytes.len() / 2;
    if n_samples < 400 {
        return Vec::new();
    }

    // Decode PCM16 little-endian into normalized [-1, 1] floats with pre-emphasis
    let mut samples = Vec::with_capacity(n_samples);
    let mut prev = 0.0_f32;
    for chunk in pcm_bytes.chunks_exact(2) {
        let s = i16::from_le_bytes([chunk[0], chunk[1]]) as f32 / 32768.0;
        samples.push(s - 0.97 * prev);
        prev = s;
    }

    let frame_len = ((sr * 0.025) as usize).clamp(128, 512);
    let hop_len = ((sr * 0.010) as usize).clamp(64, 256);
    let n_fft = 256usize;
    let half_fft = n_fft / 2 + 1;
    let n_mels = 26usize;
    let n_mfcc = 16usize;

    // Precompute Hamming window
    let win: Vec<f32> = (0..frame_len)
        .map(|i| 0.54 - 0.46 * (2.0 * PI * i as f32 / (frame_len.saturating_sub(1).max(1)) as f32).cos())
        .collect();

    // Build triangular Mel filterbank bins
    let mel_low = hz_to_mel(80.0);
    let mel_high = hz_to_mel((sr * 0.48).min(7600.0));
    let mel_pts: Vec<f32> = (0..=n_mels + 1)
        .map(|i| mel_low + (mel_high - mel_low) * (i as f32) / ((n_mels + 1) as f32))
        .collect();
    let bin_pts: Vec<usize> = mel_pts
        .iter()
        .map(|&m| ((n_fft as f32 + 1.0) * mel_to_hz(m) / sr).floor() as usize)
        .map(|b| b.min(half_fft - 1))
        .collect();

    // Precompute cosine/sine tables for compact 256-point DFT (zero external FFT crate needed)
    let mut cos_tbl = vec![0.0_f32; half_fft * n_fft];
    let mut sin_tbl = vec![0.0_f32; half_fft * n_fft];
    for k in 0..half_fft {
        let base = k * n_fft;
        let step = 2.0 * PI * (k as f32) / (n_fft as f32);
        for n in 0..n_fft {
            let ang = step * (n as f32);
            cos_tbl[base + n] = ang.cos();
            sin_tbl[base + n] = ang.sin();
        }
    }

    let mut mfcc_frames: Vec<[f32; 16]> = Vec::new();
    let mut centroids: Vec<f32> = Vec::new();
    let mut zcrs: Vec<f32> = Vec::new();
    let mut energies: Vec<f32> = Vec::new();

    let mut pos = 0usize;
    let max_frames = 180usize;
    while pos + frame_len <= samples.len() && mfcc_frames.len() < max_frames {
        let slice = &samples[pos..pos + frame_len];
        pos += hop_len;

        // Voice activity energy gate
        let rms = (slice.iter().map(|&x| x * x).sum::<f32>() / frame_len as f32).sqrt();
        if rms < 0.008 {
            continue;
        }
        energies.push(rms.ln());

        // Zero-crossing rate
        let mut zc = 0usize;
        for w in slice.windows(2) {
            if (w[0] >= 0.0 && w[1] < 0.0) || (w[0] < 0.0 && w[1] >= 0.0) {
                zc += 1;
            }
        }
        zcrs.push(zc as f32 / frame_len as f32);

        // Window + zero-pad/truncate to n_fft
        let mut buf = [0.0_f32; 256];
        let copy_n = frame_len.min(n_fft);
        for i in 0..copy_n {
            buf[i] = slice[i] * win[i];
        }

        // Power spectrum
        let mut power = [0.0_f32; 129];
        let mut num_c = 0.0_f32;
        let mut den_c = 1e-8_f32;
        for k in 0..half_fft {
            let base = k * n_fft;
            let mut re = 0.0_f32;
            let mut im = 0.0_f32;
            for n in 0..n_fft {
                let v = buf[n];
                re += v * cos_tbl[base + n];
                im -= v * sin_tbl[base + n];
            }
            let p = (re * re + im * im) / (n_fft as f32);
            power[k] = p;
            num_c += (k as f32) * p;
            den_c += p;
        }
        centroids.push((num_c / den_c) / (half_fft as f32));

        // Mel filterbank log energies
        let mut mel_e = [0.0_f32; 26];
        for m in 0..n_mels {
            let left = bin_pts[m];
            let center = bin_pts[m + 1].max(left + 1).min(half_fft - 1);
            let right = bin_pts[m + 2].max(center + 1).min(half_fft - 1);
            let mut acc = 1e-8_f32;
            for k in left..center {
                let w = (k - left) as f32 / (center - left) as f32;
                acc += power[k] * w;
            }
            for k in center..=right {
                let w = (right - k) as f32 / (right - center).max(1) as f32;
                acc += power[k] * w;
            }
            mel_e[m] = acc.ln();
        }

        // Type-II DCT -> 16 MFCCs
        let mut mfcc = [0.0_f32; 16];
        for c in 0..n_mfcc {
            let mut s = 0.0_f32;
            for m in 0..n_mels {
                s += mel_e[m] * (PI * (c as f32) * ((m as f32) + 0.5) / (n_mels as f32)).cos();
            }
            mfcc[c] = s;
        }
        mfcc_frames.push(mfcc);
    }

    if mfcc_frames.is_empty() {
        return Vec::new();
    }

    let nf = mfcc_frames.len() as f32;
    let mut mean = [0.0_f32; 16];
    for f in &mfcc_frames {
        for c in 0..16 {
            mean[c] += f[c];
        }
    }
    for m in &mut mean {
        *m /= nf;
    }

    let mut std = [0.0_f32; 16];
    for f in &mfcc_frames {
        for c in 0..16 {
            let d = f[c] - mean[c];
            std[c] += d * d;
        }
    }
    for s in &mut std {
        *s = (*s / nf).sqrt();
    }

    let mean_c = centroids.iter().sum::<f32>() / centroids.len().max(1) as f32;
    let std_c = (centroids.iter().map(|x| (x - mean_c).powi(2)).sum::<f32>()
        / centroids.len().max(1) as f32)
        .sqrt();
    let mean_z = zcrs.iter().sum::<f32>() / zcrs.len().max(1) as f32;
    let mean_e = energies.iter().sum::<f32>() / energies.len().max(1) as f32;

    // 36-dim speaker fingerprint: 16 MFCC means + 16 MFCC stds + 4 spectral/prosody stats
    let mut emb = Vec::with_capacity(36);
    // Drop raw c0 energy bias dominance by weighting c0 lightly
    emb.push(mean[0] * 0.15);
    emb.extend_from_slice(&mean[1..]);
    emb.extend_from_slice(&std);
    emb.push(mean_c * 4.0);
    emb.push(std_c * 4.0);
    emb.push(mean_z * 4.0);
    emb.push((mean_e + 5.0) * 0.25);
    l2_normalize(&mut emb);
    emb
}

#[pyfunction]
#[pyo3(signature = (pcm_bytes, sample_rate=16000))]
pub fn extract_voiceprint_pcm16_rust(
    py: Python<'_>,
    pcm_bytes: Vec<u8>,
    sample_rate: u32,
) -> Vec<f32> {
    py.allow_threads(move || compute_voiceprint_internal(&pcm_bytes, sample_rate))
}

#[pyfunction]
#[pyo3(signature = (samples, sample_rate=16000, save_path=""))]
pub fn enroll_owner_voiceprint_rust(
    py: Python<'_>,
    samples: Vec<Vec<u8>>,
    sample_rate: u32,
    save_path: &str,
) -> (bool, Vec<f32>, String) {
    let save_p = save_path.to_string();
    py.allow_threads(move || {
        let mut avg = vec![0.0_f32; 36];
        let mut valid_count = 0usize;
        for s in &samples {
            let emb = compute_voiceprint_internal(s, sample_rate);
            if emb.len() == 36 {
                for i in 0..36 {
                    avg[i] += emb[i];
                }
                valid_count += 1;
            }
        }
        if valid_count == 0 {
            return (false, Vec::new(), "No audible speech detected for enrollment.".to_string());
        }
        l2_normalize(&mut avg);
        if !save_p.is_empty() {
            let path = Path::new(&save_p);
            if let Some(parent) = path.parent() {
                let _ = fs::create_dir_all(parent);
            }
            let nums: Vec<String> = avg.iter().map(|v| format!("{v:.6}")).collect();
            let payload = format!(
                "{{\"version\":1,\"engine\":\"jarvis_rust_voice_id\",\"dims\":36,\"samples\":{valid_count},\"embedding\":[{}]}}",
                nums.join(",")
            );
            if let Err(e) = fs::write(path, payload) {
                return (false, avg, format!("Failed saving voiceprint: {e}"));
            }
        }
        (
            true,
            avg,
            format!("Enrolled owner voiceprint from {valid_count} sample(s) in pure Rust."),
        )
    })
}

#[pyfunction]
pub fn load_owner_voiceprint_rust(path: &str) -> Vec<f32> {
    let Ok(raw) = fs::read_to_string(path) else {
        return Vec::new();
    };
    let Some(start) = raw.find("\"embedding\"") else {
        return Vec::new();
    };
    let rest = &raw[start..];
    let Some(lb) = rest.find('[') else {
        return Vec::new();
    };
    let Some(rb) = rest[lb..].find(']') else {
        return Vec::new();
    };
    let inner = &rest[lb + 1..lb + rb];
    let mut vals: Vec<f32> = inner
        .split(',')
        .filter_map(|t| t.trim().parse::<f32>().ok())
        .collect();
    if vals.len() == 36 {
        l2_normalize(&mut vals);
        vals
    } else {
        Vec::new()
    }
}

#[pyfunction]
#[pyo3(signature = (pcm_bytes, owner_embedding, sample_rate=16000, threshold=0.82))]
pub fn verify_speaker_pcm16_rust(
    py: Python<'_>,
    pcm_bytes: Vec<u8>,
    owner_embedding: Vec<f32>,
    sample_rate: u32,
    threshold: f32,
) -> (bool, f32) {
    if owner_embedding.len() != 36 {
        // Voice ID not enrolled -> allow through by default (safe opt-in behavior)
        return (true, 1.0);
    }
    py.allow_threads(move || {
        let probe = compute_voiceprint_internal(&pcm_bytes, sample_rate);
        if probe.len() != 36 {
            return (false, 0.0);
        }
        let mut owner = owner_embedding;
        l2_normalize(&mut owner);
        let sim: f32 = probe.iter().zip(owner.iter()).map(|(a, b)| a * b).sum();
        (sim >= threshold, sim)
    })
}

// ============================================================================
// 5. STREAMING PILOT COMMAND PARSER & COMPACT UI MAPPER (`pilot_command_parser`)
// ============================================================================

#[pyfunction]
#[pyo3(signature = (elements, window_title="", max_items=40))]
pub fn format_ui_controls_compact_rust(
    elements: Vec<(String, String, String)>,
    window_title: &str,
    max_items: usize,
) -> (String, usize) {
    let mut lines: Vec<String> = Vec::new();
    let mut hidden_sensitive = 0usize;
    let limit = max_items.clamp(1, 200);

    for (ref_id, role, name) in elements {
        if lines.len() >= limit {
            break;
        }
        let clean_name = name.split_whitespace().collect::<Vec<_>>().join(" ");
        let clean_role = role.trim().to_lowercase();
        if clean_name.is_empty() && ref_id.trim().is_empty() {
            continue;
        }
        let (sensitive, _) = is_sensitive_ui_target_rust(&clean_name, window_title);
        if sensitive || clean_role.contains("password") {
            hidden_sensitive += 1;
            continue;
        }
        let (safe_name, _) = scrub_credentials_for_cloud_rust(&clean_name);
        let idx = lines.len() + 1;
        let clipped: String = safe_name.chars().take(64).collect();
        lines.push(format!("[{idx}] {clean_role} \"{clipped}\" ({})", ref_id.trim()));
    }

    (lines.join("\n"), hidden_sensitive)
}

#[pyfunction]
pub fn parse_pilot_command_line_rust(line: &str) -> HashMap<String, String> {
    let mut out: HashMap<String, String> = HashMap::new();
    let trimmed = line.trim().trim_start_matches(['-', '*', '•']).trim();
    if trimmed.is_empty() || trimmed.starts_with('#') || trimmed.starts_with("//") {
        out.insert("op".to_string(), "noop".to_string());
        return out;
    }

    let mut parts = trimmed.splitn(2, char::is_whitespace);
    let raw_op = parts.next().unwrap_or("").to_lowercase();
    let rest = parts.next().unwrap_or("").trim();

    let op = match raw_op.as_str() {
        "click" | "tap" | "left_click" => "click",
        "double_click" | "dblclick" | "doubleclick" => "double_click",
        "right_click" | "rclick" => "right_click",
        "type" | "write" | "fill" | "input" => "type",
        "press" | "key" | "hotkey" => "press",
        "scroll" => "scroll",
        "open" | "launch" => "open",
        "focus" => "focus",
        "wait" | "sleep" => "wait",
        "ask" | "confirm" => "ask",
        "done" | "finish" | "stop" => "done",
        _ => "unknown",
    };

    out.insert("op".to_string(), op.to_string());
    out.insert("raw".to_string(), trimmed.to_string());

    match op {
        "click" | "double_click" | "right_click" | "open" | "focus" | "press" => {
            let target = rest.trim_matches(['"', '\'', '[', ']']).trim();
            out.insert("target".to_string(), target.to_string());
        }
        "type" => {
            // Supports: `type 3 "hello world"` or `type @e3 hello world` or `type "hello world"`
            if rest.starts_with('"') || rest.starts_with('\'') {
                let q = rest.chars().next().unwrap();
                let txt = rest.trim_matches(q).to_string();
                out.insert("target".to_string(), String::new());
                out.insert("text".to_string(), txt);
            } else {
                let mut tparts = rest.splitn(2, char::is_whitespace);
                let tgt = tparts.next().unwrap_or("").trim_matches(['[', ']']).to_string();
                let txt = tparts
                    .next()
                    .unwrap_or("")
                    .trim()
                    .trim_matches(['"', '\''])
                    .to_string();
                out.insert("target".to_string(), tgt);
                out.insert("text".to_string(), txt);
            }
        }
        "scroll" => {
            let toks: Vec<&str> = rest.split_whitespace().collect();
            let dir = toks.first().copied().unwrap_or("down").to_lowercase();
            let amt = toks
                .get(1)
                .and_then(|s| s.parse::<i32>().ok())
                .unwrap_or(3)
                .clamp(1, 30);
            out.insert("direction".to_string(), dir);
            out.insert("amount".to_string(), amt.to_string());
        }
        "wait" => {
            let secs = rest
                .trim_end_matches('s')
                .parse::<f64>()
                .unwrap_or(1.0)
                .clamp(0.1, 15.0);
            out.insert("seconds".to_string(), format!("{secs:.2}"));
        }
        "ask" => {
            out.insert(
                "question".to_string(),
                rest.trim_matches(['"', '\'']).to_string(),
            );
        }
        _ => {}
    }

    out
}

#[pyfunction]
pub fn batch_parse_pilot_script_rust(script: &str) -> Vec<HashMap<String, String>> {
    script
        .lines()
        .map(parse_pilot_command_line_rust)
        .filter(|m| m.get("op").map(|s| s.as_str()) != Some("noop"))
        .collect()
}

#[pyfunction]
#[pyo3(signature = (op, target_label="", window_title=""))]
pub fn classify_pilot_command_risk_rust(
    op: &str,
    target_label: &str,
    window_title: &str,
) -> (String, String) {
    let op_low = op.trim().to_lowercase();
    let label_low = target_label.trim().to_lowercase();

    // Hard block: never type/click into passwords, PINs, CVV, or banking/password-manager windows
    let (sens, reason) = is_sensitive_ui_target_rust(target_label, window_title);
    if sens && matches!(op_low.as_str(), "type" | "click" | "double_click" | "press") {
        return ("BLOCKED".to_string(), reason);
    }

    // Confirmation gate: ask before posting, sending, buying, paying, deleting, uninstalling
    const CONFIRM_VERBS: &[&str] = &[
        "send", "post", "publish", "tweet", "reply", "submit", "buy", "purchase",
        "pay", "checkout", "place order", "transfer", "delete", "remove", "erase",
        "uninstall", "format", "wipe", "empty trash", "confirm payment",
    ];
    for kw in CONFIRM_VERBS {
        if label_low.contains(kw) {
            return (
                "CONFIRM".to_string(),
                format!("Risky UI action requires confirmation: '{kw}' on '{target_label}'"),
            );
        }
    }

    ("SAFE".to_string(), String::new())
}

// ============================================================================
// 6. INSTANT ZERO-LLM WIN32 OS COMMAND DISPATCHER (`instant_rust_commands`)
// ============================================================================

#[pyfunction]
pub fn dispatch_instant_rust_command_rust(utterance: &str) -> (bool, String, String) {
    let low = utterance.trim().to_lowercase();
    if low.is_empty() {
        return (false, String::new(), String::new());
    }

    // Helper for Win32 virtual key tap
    #[cfg(target_os = "windows")]
    let tap_vk = |vk: u8, times: usize| unsafe {
        const KEYEVENTF_KEYUP: u32 = 0x0002;
        for _ in 0..times {
            keybd_event(vk, 0, 0, 0);
            keybd_event(vk, 0, KEYEVENTF_KEYUP, 0);
        }
    };

    if low == "stop pilot" || low == "cancel pilot" || low == "abort pilot" {
        pilot_disarm_panic_brake_rust();
        return (
            true,
            "pilot_stop".to_string(),
            "[RUST INSTANT] Pilot automation stopped and disarmed.".to_string(),
        );
    }

    if low.contains("volume down") || low.contains("lower volume") || low.contains("quieter") {
        #[cfg(target_os = "windows")]
        tap_vk(0xAE, 5); // VK_VOLUME_DOWN
        return (
            true,
            "volume_down".to_string(),
            "[RUST INSTANT] Volume decreased.".to_string(),
        );
    }

    if low.contains("volume up") || low.contains("louder") || low.contains("increase volume") {
        #[cfg(target_os = "windows")]
        tap_vk(0xAF, 5); // VK_VOLUME_UP
        return (
            true,
            "volume_up".to_string(),
            "[RUST INSTANT] Volume increased.".to_string(),
        );
    }

    if low == "mute" || low == "unmute" || low.contains("mute audio") || low.contains("toggle mute") {
        #[cfg(target_os = "windows")]
        tap_vk(0xAD, 1); // VK_VOLUME_MUTE
        return (
            true,
            "volume_mute".to_string(),
            "[RUST INSTANT] Audio mute toggled.".to_string(),
        );
    }

    if low == "pause music"
        || low == "resume music"
        || low == "play pause"
        || low == "toggle music"
        || low == "pause media"
    {
        #[cfg(target_os = "windows")]
        tap_vk(0xB3, 1); // VK_MEDIA_PLAY_PAUSE
        return (
            true,
            "media_play_pause".to_string(),
            "[RUST INSTANT] Toggled media playback.".to_string(),
        );
    }

    if low == "next song" || low == "next track" || low == "skip song" {
        #[cfg(target_os = "windows")]
        tap_vk(0xB0, 1); // VK_MEDIA_NEXT_TRACK
        return (
            true,
            "media_next".to_string(),
            "[RUST INSTANT] Skipped to next track.".to_string(),
        );
    }

    if low == "previous song" || low == "previous track" {
        #[cfg(target_os = "windows")]
        tap_vk(0xB1, 1); // VK_MEDIA_PREV_TRACK
        return (
            true,
            "media_prev".to_string(),
            "[RUST INSTANT] Returned to previous track.".to_string(),
        );
    }

    if low == "lock pc" || low == "lock computer" || low == "lock screen" || low == "lock workstation" {
        #[cfg(target_os = "windows")]
        unsafe {
            LockWorkStation();
        }
        return (
            true,
            "lock_screen".to_string(),
            "[RUST INSTANT] Workstation locked.".to_string(),
        );
    }

    if low == "show desktop" || low == "minimize all windows" || low == "hide all windows" {
        #[cfg(target_os = "windows")]
        unsafe {
            const VK_LWIN: u8 = 0x5B;
            const VK_D: u8 = 0x44;
            const KEYEVENTF_KEYUP: u32 = 0x0002;
            keybd_event(VK_LWIN, 0, 0, 0);
            keybd_event(VK_D, 0, 0, 0);
            keybd_event(VK_D, 0, KEYEVENTF_KEYUP, 0);
            keybd_event(VK_LWIN, 0, KEYEVENTF_KEYUP, 0);
        }
        return (
            true,
            "show_desktop".to_string(),
            "[RUST INSTANT] Toggled desktop view.".to_string(),
        );
    }

    (false, String::new(), String::new())
}

pub fn register_sovereign_pilot(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(pilot_arm_panic_brake_rust, m)?)?;
    m.add_function(wrap_pyfunction!(pilot_update_expected_cursor_rust, m)?)?;
    m.add_function(wrap_pyfunction!(pilot_disarm_panic_brake_rust, m)?)?;
    m.add_function(wrap_pyfunction!(pilot_check_mouse_displacement_rust, m)?)?;
    m.add_function(wrap_pyfunction!(pilot_record_escape_tap_rust, m)?)?;
    m.add_function(wrap_pyfunction!(pilot_check_panic_brake_rust, m)?)?;
    m.add_function(wrap_pyfunction!(scrub_credentials_for_cloud_rust, m)?)?;
    m.add_function(wrap_pyfunction!(is_sensitive_ui_target_rust, m)?)?;
    m.add_function(wrap_pyfunction!(filter_and_redact_ocr_lines_rust, m)?)?;
    m.add_function(wrap_pyfunction!(run_windows_local_ocr_rust, m)?)?;
    m.add_function(wrap_pyfunction!(extract_voiceprint_pcm16_rust, m)?)?;
    m.add_function(wrap_pyfunction!(enroll_owner_voiceprint_rust, m)?)?;
    m.add_function(wrap_pyfunction!(load_owner_voiceprint_rust, m)?)?;
    m.add_function(wrap_pyfunction!(verify_speaker_pcm16_rust, m)?)?;
    m.add_function(wrap_pyfunction!(format_ui_controls_compact_rust, m)?)?;
    m.add_function(wrap_pyfunction!(parse_pilot_command_line_rust, m)?)?;
    m.add_function(wrap_pyfunction!(batch_parse_pilot_script_rust, m)?)?;
    m.add_function(wrap_pyfunction!(classify_pilot_command_risk_rust, m)?)?;
    m.add_function(wrap_pyfunction!(dispatch_instant_rust_command_rust, m)?)?;
    Ok(())
}
