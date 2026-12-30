//! Phase 11 (`speech_coach`) — Native Rust Spoken Diction, Voice Sanitizer & Cadence Coach
//! =======================================================================================
//! Ensures J.A.R.V.I.S. speaks like an effortless, sharp, human-cadence British co-pilot
//! instead of reading raw file paths, snake_case tool names, markdown symbols, or AI clichés aloud.

use pyo3::prelude::*;
use regex::Regex;
use std::sync::OnceLock;

fn friendly_tool_label(tool_name: &str) -> &'static str {
    match tool_name.trim().to_lowercase().as_str() {
        "open_app" => "launching that app",
        "email_triage" => "your inbox",
        "email_compose" => "drafting that email",
        "search_memory" | "save_memory" => "memory",
        "web_search" => "web search",
        "deep_research" => "deep research",
        "weather_report" => "the weather check",
        "send_message" | "whatsapp_reader" | "unlock_whatsapp_locked_chats" => "WhatsApp",
        "reminder" | "scheduler" => "your reminders",
        "calendar_manager" => "your calendar",
        "youtube_video" => "YouTube",
        "screen_process" => "screen vision",
        "camera_control" => "the camera",
        "computer_settings" => "system settings",
        "browser_control" | "tab_manager" => "the browser",
        "file_controller" | "file_processor" | "file_watcher" => "your files",
        "file_generator" => "the document builder",
        "presentation_designer" => "the slide designer",
        "desktop_control" | "agent_desktop" | "computer_control" => "desktop control",
        "code_helper" | "dev_agent" => "the code assistant",
        "agent_task" => "the task planner",
        "game_updater" => "the game updater",
        "flight_finder" => "flight search",
        "make_call" | "call_manager" => "calling",
        "spotify_control" => "Spotify",
        "smart_reply" => "smart reply",
        "clipboard_manager" => "the clipboard",
        "daily_briefing" => "your briefing",
        "document_chat" => "document chat",
        "davinci_control" | "davinci_advanced" | "auto_video_editor" => "video editing",
        "audio_device_control" => "audio settings",
        "system_diagnostics" | "hardware_equilibrium" => "system diagnostics",
        "remote_bridge" => "Telegram",
        "college_hub" | "exam_companion" | "stunt_assistant" => "your college hub",
        "humanizer_detector" => "the writing polish check",
        "antigravity_coder" | "antigravity_ide_bridge" => "Antigravity",
        _ => "that tool",
    }
}

/// Cleans system/tool text before handing it to Gemini Live audio synthesis so JARVIS
/// never pronounces brackets, markdown symbols, raw C:\ paths, URLs, or snake_case names aloud.
#[pyfunction]
pub fn prepare_text_for_speech_rust(raw: &str) -> String {
    static BRACKET_TAG_RE: OnceLock<Regex> = OnceLock::new();
    static STAGE_DIR_RE: OnceLock<Regex> = OnceLock::new();
    static MD_BOLD_STAR_RE: OnceLock<Regex> = OnceLock::new();
    static MD_BOLD_UNDER_RE: OnceLock<Regex> = OnceLock::new();
    static MD_CODE_RE: OnceLock<Regex> = OnceLock::new();
    static MD_HEADING_RE: OnceLock<Regex> = OnceLock::new();
    static WIN_PATH_RE: OnceLock<Regex> = OnceLock::new();
    static URL_RE: OnceLock<Regex> = OnceLock::new();
    static AI_OPENER_RE: OnceLock<Regex> = OnceLock::new();
    static SNAKE_TOOL_RE: OnceLock<Regex> = OnceLock::new();
    static MULTI_SPACE_RE: OnceLock<Regex> = OnceLock::new();

    if raw.trim().is_empty() {
        return String::new();
    }

    let mut s = raw.to_string();

    // 1. Strip internal bracketed telemetry prefixes like [RUST INSTANT], [MARK 108 OFFLINE ENGINE], [SYS]
    let tag_re = BRACKET_TAG_RE.get_or_init(|| {
        Regex::new(r"\[(?:RUST[\w\s\-]*|MARK\s*108[^\]]*|SYS|SYSTEM|OK|INFO|ERR|WARN|AUTO-HEAL[^\]]*)\]\s*")
            .unwrap()
    });
    s = tag_re.replace_all(&s, "").to_string();

    // 2. Strip literal stage-direction asterisks (*coughs softly*, *arches eyebrow*, *chuckles dryly*)
    let stage_re = STAGE_DIR_RE.get_or_init(|| {
        Regex::new(r"(?i)\*\s*(?:ahem|coughs?[^*]*|clears? throat|yawns?[^*]*|arches? eyebrow|chuckles?[^*]*|sighs?[^*]*|exhales?[^*]*|achoo!?|smiles?[^*]*|nods?[^*]*)\s*\*")
            .unwrap()
    });
    s = stage_re.replace_all(&s, "").to_string();

    // 3. Strip markdown formatting (**bold**, __bold__, `code`, ### Headings, bullet chars)
    let bold_star_re = MD_BOLD_STAR_RE.get_or_init(|| Regex::new(r"\*\*(.+?)\*\*").unwrap());
    s = bold_star_re.replace_all(&s, "$1").to_string();
    let bold_under_re = MD_BOLD_UNDER_RE.get_or_init(|| Regex::new(r"__(.+?)__").unwrap());
    s = bold_under_re.replace_all(&s, "$1").to_string();
    let code_re = MD_CODE_RE.get_or_init(|| Regex::new(r"`([^`]+)`").unwrap());
    s = code_re.replace_all(&s, "$1").to_string();
    let head_re = MD_HEADING_RE.get_or_init(|| Regex::new(r"(?m)^\s*(?:#{1,6}\s+|[-*•]\s+)").unwrap());
    s = head_re.replace_all(&s, "").to_string();

    // 4. Replace raw Windows paths with natural spoken filenames/locations
    let path_re = WIN_PATH_RE.get_or_init(|| {
        Regex::new(r#"[A-Za-z]:\\(?:[^\\\r\n"'<>|]+\\)*([^\\\r\n"'<>|\s]+)"#).unwrap()
    });
    s = path_re
        .replace_all(&s, |caps: &regex::Captures| {
            let full = caps.get(0).map(|m| m.as_str()).unwrap_or("");
            let fname = caps.get(1).map(|m| m.as_str()).unwrap_or("the file");
            let low = full.to_lowercase();
            if low.contains("\\desktop\\") {
                format!("{fname} on your Desktop")
            } else if low.contains("\\downloads\\") {
                format!("{fname} in Downloads")
            } else if low.contains("\\documents\\") {
                format!("{fname} in Documents")
            } else {
                fname.to_string()
            }
        })
        .to_string();

    // 5. Replace raw URLs with clean spoken domain names
    let url_re = URL_RE.get_or_init(|| Regex::new(r"https?://(?:www\.)?([^/\s]+)(?:/[^\s]*)?").unwrap());
    s = url_re.replace_all(&s, "$1").to_string();

    // 6. Strip robotic AI filler openers
    let opener_re = AI_OPENER_RE.get_or_init(|| {
        Regex::new(r"(?i)^\s*(?:certainly[!,.]?\s*|of course[!,.]?\s*|sure thing[!,.]?\s*|absolutely[!,.]?\s*|great question[!,.]?\s*|as an ai(?: language model)?,?\s*|i would be (?:happy|delighted|glad) to (?:assist|help)(?: you)?(?: with that)?[.!]?\s*|here is the information you requested[:.]?\s*)+")
            .unwrap()
    });
    s = opener_re.replace(&s, "").to_string();

    // 7. Translate leaked snake_case tool names into natural spoken English
    let snake_re = SNAKE_TOOL_RE.get_or_init(|| {
        Regex::new(r"\b(open_app|email_triage|email_compose|search_memory|save_memory|web_search|deep_research|weather_report|send_message|whatsapp_reader|calendar_manager|youtube_video|screen_process|camera_control|computer_settings|browser_control|tab_manager|file_controller|file_processor|file_watcher|file_generator|presentation_designer|desktop_control|agent_desktop|computer_control|code_helper|dev_agent|agent_task|game_updater|flight_finder|make_call|call_manager|spotify_control|smart_reply|clipboard_manager|daily_briefing|document_chat|davinci_control|davinci_advanced|auto_video_editor|audio_device_control|system_diagnostics|hardware_equilibrium|remote_bridge|college_hub|exam_companion|stunt_assistant|humanizer_detector|antigravity_coder|antigravity_ide_bridge)\b")
            .unwrap()
    });
    s = snake_re
        .replace_all(&s, |caps: &regex::Captures| {
            let name = caps.get(1).map(|m| m.as_str()).unwrap_or("");
            friendly_tool_label(name).to_string()
        })
        .to_string();

    // 8. Replace stiff robotic phrasing with natural everyday diction
    const REPLACEMENTS: &[(&str, &str)] = &[
        ("encountered an error", "ran into a snag"),
        ("Encountered an error", "Ran into a snag"),
        ("successfully executed", "all set"),
        ("Successfully executed", "All set"),
        ("successfully completed", "all done"),
        ("Successfully completed", "All done"),
        ("Workstation locked.", "Screen's locked."),
        ("utilize", "use"),
        ("Utilize", "Use"),
        ("commencing", "starting"),
        ("Commencing", "Starting"),
    ];
    for (from, to) in REPLACEMENTS {
        if s.contains(from) {
            s = s.replace(from, to);
        }
    }

    // 9. Collapse newlines/extra spaces into smooth spoken sentences
    let sp_re = MULTI_SPACE_RE.get_or_init(|| Regex::new(r"[\r\n]+|\s{2,}").unwrap());
    s = sp_re.replace_all(&s, " ").trim().to_string();
    s
}

/// Converts raw tool failures into calm, human-sounding spoken updates instead of
/// reading raw Python exception names or snake_case identifiers aloud.
#[pyfunction]
#[pyo3(signature = (tool_name, raw_error, address_style="sir"))]
pub fn format_spoken_tool_error_rust(
    tool_name: &str,
    raw_error: &str,
    address_style: &str,
) -> String {
    let label = friendly_tool_label(tool_name);
    let low = raw_error.to_lowercase();
    let addr = if address_style.trim().is_empty() {
        "sir"
    } else {
        address_style.trim()
    };

    let reason = if low.contains("timeout") || low.contains("timed out") {
        "it timed out waiting for a reply"
    } else if low.contains("429") || low.contains("rate limit") || low.contains("quota") {
        "the service is rate-limited right now"
    } else if low.contains("permission") || low.contains("access is denied") || low.contains("winerror 5") {
        "Windows blocked access to it"
    } else if low.contains("not found") || low.contains("no such file") || low.contains("filenotfound") {
        "I couldn't find the target file or item"
    } else if low.contains("connection") || low.contains("network") || low.contains("getaddrinfo") || low.contains("offline") {
        "the connection dropped"
    } else if low.contains("401") || low.contains("403") || low.contains("api key") || low.contains("unauthorized") {
        "the login key was rejected"
    } else if low.contains("busy") || low.contains("in use") || low.contains("locked") {
        "something else is holding it open right now"
    } else {
        "it hit an unexpected snag"
    };

    format!("Hit a snag with {label}, {addr} — {reason}. Want me to try another way?")
}

/// Grades any JARVIS spoken utterance on natural spoken cadence (0..=100) and lists violations.
#[pyfunction]
pub fn audit_spoken_cadence_rust(utterance: &str) -> (i32, Vec<String>) {
    static CLICHE_RE: OnceLock<Regex> = OnceLock::new();
    static STAGE_RE: OnceLock<Regex> = OnceLock::new();
    static MARKDOWN_RE: OnceLock<Regex> = OnceLock::new();
    static PATH_URL_RE: OnceLock<Regex> = OnceLock::new();
    static SNAKE_RE: OnceLock<Regex> = OnceLock::new();
    static SIR_RE: OnceLock<Regex> = OnceLock::new();

    let text = utterance.trim();
    if text.is_empty() {
        return (0, vec!["empty_utterance".to_string()]);
    }

    let mut score = 100i32;
    let mut issues: Vec<String> = Vec::new();

    let cliche_re = CLICHE_RE.get_or_init(|| {
        Regex::new(r"(?i)\b(?:certainly|as an ai|language model|happy to assist|delighted to help|great question|delve|tapestry|paradigm shift|utilize|commencing|i have determined)\b")
            .unwrap()
    });
    if cliche_re.is_match(text) {
        score -= 25;
        issues.push("robotic_ai_cliche".to_string());
    }

    let stage_re = STAGE_RE.get_or_init(|| Regex::new(r"\*[a-zA-Z][a-zA-Z\s!]{1,30}\*").unwrap());
    if stage_re.is_match(text) {
        score -= 25;
        issues.push("spoken_stage_direction_asterisks".to_string());
    }

    let md_re = MARKDOWN_RE.get_or_init(|| Regex::new(r"(\*\*|```|###|__|\[\w+\])").unwrap());
    if md_re.is_match(text) {
        score -= 20;
        issues.push("raw_markdown_or_tags".to_string());
    }

    let path_re = PATH_URL_RE.get_or_init(|| Regex::new(r"(?:https?://|[A-Za-z]:\\)").unwrap());
    if path_re.is_match(text) {
        score -= 20;
        issues.push("raw_url_or_windows_path".to_string());
    }

    let snake_re = SNAKE_RE.get_or_init(|| Regex::new(r"\b[a-z]{3,}_[a-z]{3,}\b").unwrap());
    if snake_re.is_match(text) {
        score -= 15;
        issues.push("leaked_snake_case_identifier".to_string());
    }

    let sir_re = SIR_RE.get_or_init(|| Regex::new(r"(?i)\bsir\b").unwrap());
    if sir_re.find_iter(text).count() >= 2 && text.split_whitespace().count() < 45 {
        score -= 10;
        issues.push("overused_sir_repetition".to_string());
    }

    let max_sentence_words = text
        .split(['.', '!', '?'])
        .map(|seg| seg.split_whitespace().count())
        .max()
        .unwrap_or(0);
    if max_sentence_words > 32 {
        score -= 12;
        issues.push("run_on_sentence".to_string());
    }

    (score.clamp(0, 100), issues)
}

/// Builds the high-signal spoken-word training block injected into Gemini Live's system instruction.
#[pyfunction]
#[pyo3(signature = (address_style="sir", persona_key="classic_jarvis"))]
pub fn build_speech_training_block_rust(address_style: &str, persona_key: &str) -> String {
    let addr = if address_style.trim().is_empty() {
        "sir"
    } else {
        address_style.trim()
    };
    let persona_low = persona_key.trim().to_lowercase();
    let style_note = if persona_low.contains("classic") || persona_low.contains("jarvis") || persona_low.is_empty() {
        "Default voice: Paul Bettany's J.A.R.V.I.S. — poised British warmth, dry wit, understated confidence, loyal co-pilot."
    } else {
        "Apply your active personality preset while keeping every single spoken-audio habit below."
    };

    format!(
r#"[SPOKEN VOICE & DICTION TRAINING — LIVE AUDIO]
{style_note}

1. SPEAK FOR EARS, NEVER FOR A SCREEN:
   - You are speaking aloud in real time. Never pronounce markdown, asterisks, bullet numbers, hashtags, backticks, snake_case tool names, full URLs, or full Windows folder paths.
   - Say "saved it on your Desktop as quarterly report", NEVER "C colon backslash Users backslash Akul...".
   - Round awkward numbers naturally ("about sixteen gigs", "just under two minutes") unless exact precision matters (code, finance, dates).
   - NEVER speak stage directions aloud (never say "chuckles dryly", "arches eyebrow", "clears throat", or "asterisk"). If a moment deserves dry warmth, let your phrasing and tone carry it.

2. SHARP, HUMAN WORD CHOICE (SAY THIS — NOT THAT):
   - Quick confirmations: "All set.", "Done.", "On it.", "Up and running.", "Sorted."
     NEVER: "Certainly! I have successfully executed your command."
   - Reporting a snag: "Hit a snag with that — looks like it timed out. Want me to try another route?"
     NEVER: "I apologize, sir, an unexpected exception has occurred while utilizing the tool."
   - Explaining something: "Here's the gist — ...", "Two things stand out...", "Short version: ..."
     NEVER: "Sure! Let's delve into a comprehensive breakdown of this multifaceted topic."
   - Banned filler words: "Certainly!", "Absolutely!", "Of course!", "Great question!", "I'd be happy to help!", "As an AI", "delve", "tapestry", "utilize", "commencing", "furthermore".

3. RHYTHM, CONTRACTIONS & NATURAL BREATHING:
   - Always use natural spoken contractions: "I've", "that's", "we're", "won't", "didn't", "it's", "you're", "here's".
   - Mix short crisp sentences with slightly longer ones. Never sound like a monotone list.
   - Never repeat the user's question back before answering. Jump straight into the answer or result.
   - Address discipline: use "{addr}" or "Akul" naturally — roughly once every few exchanges or for dry emphasis — NEVER tacked onto every single sentence.

4. VOICE CALIBRATION EXAMPLES:
   - Opening an app -> BAD: "Certainly, sir! I have successfully launched Spotify for you now." | GOOD: "Spotify's up."
   - Finished a slide deck -> BAD: "I have completed generating your PowerPoint file at C:\Users\Akul\Desktop\pitch.pptx with 8 slides." | GOOD: "Your eight-slide pitch deck's sitting on the Desktop, {addr} — clean layout, zero filler."
   - Late night (2 AM) -> BAD: "Warning: It is currently 2:14 AM. Sleep deprivation reduces productivity." | GOOD: "Quarter past two, {addr}. We can finish this bug, or you can grab some sleep before your brain stages a mutiny."
   - Honest pushback -> BAD: "I respectfully disagree with your architectural premise." | GOOD: "I wouldn't bet on that approach — it'll choke your RAM fast. Better move is keeping it light."
"#
    )
}

pub fn register_speech_coach(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_function(wrap_pyfunction!(prepare_text_for_speech_rust, m)?)?;
    m.add_function(wrap_pyfunction!(format_spoken_tool_error_rust, m)?)?;
    m.add_function(wrap_pyfunction!(audit_spoken_cadence_rust, m)?)?;
    m.add_function(wrap_pyfunction!(build_speech_training_block_rust, m)?)?;
    Ok(())
}
