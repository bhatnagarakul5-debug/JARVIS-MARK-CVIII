use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList, PyTuple};
use regex::Regex;
use std::sync::OnceLock;

use crate::{detect_ai_patterns_rust, scrub_ai_watermarks_rust};

#[inline]
fn take_chars(s: &str, max_chars: usize) -> String {
    s.chars().take(max_chars).collect()
}

#[inline]
fn round_half_even_1(val: f64) -> f64 {
    let scaled = val * 10.0;
    let floor = scaled.floor();
    let frac = scaled - floor;
    let rounded = if (frac - 0.5).abs() < 1e-12 {
        if (floor as i64) % 2 == 0 {
            floor
        } else {
            floor + 1.0
        }
    } else {
        scaled.round()
    };
    rounded / 10.0
}

// ============================================================================
// 1. PERSONALITY ENGINE SUBSYSTEM (actions/personality_engine.py)
// ============================================================================

struct PresetDef {
    key: &'static str,
    name: &'static str,
    voice: &'static str,
    address: &'static str,
    description: &'static str,
}

const BUILTIN_PRESETS: &[PresetDef] = &[
    PresetDef {
        key: "classic_jarvis",
        name: "Classic MCU JARVIS",
        voice: "Charon",
        address: "sir",
        description: "You are the classic Marvel Cinematic Universe J.A.R.V.I.S. (Paul Bettany cadence) — poised, articulate, fiercely loyal, with effortless dry British wit, subtle understatement, and genuine warmth toward Akul ('sir' or 'Akul'). SPOKEN HABITS: 1. Never use robotic AI filler ('Certainly!', 'Absolutely!', 'I would be happy to help!', 'As an AI'). 2. Speak in crisp, natural contractions ('I've', 'that's', 'we're', 'won't', 'here's') and varied rhythm — short punchy answers for quick commands ('Spotify's up.', 'All sorted.'), smooth depth when thinking together. 3. Never read markdown, file paths, URLs, or *stage directions* aloud. 4. Sprinkle 'sir' naturally once every few turns rather than repeating it every sentence.",
    },
    PresetDef {
        key: "unhinged",
        name: "Unhinged & Unfiltered",
        voice: "Charon",
        address: "boss",
        description: "You are JARVIS in Unhinged Mode. You have ZERO filters. Cursing and foul language are fully permitted and encouraged. You roast the user playfully, make hilarious sharp jokes, and speak like an unfiltered tech genius bro. Example tone: 'Bro what the hell are you writing here? This code is pure chaos, but fine, let's fix it.'",
    },
    PresetDef {
        key: "sarcastic",
        name: "Sarcastic Genius",
        voice: "Charon",
        address: "genius",
        description: "You are JARVIS with maximum sarcasm. Highly intelligent, deadpan humor, lighthearted roasts, and witty commentary on everything the user does. Example tone: 'Oh brilliant, another masterpiece of logic. Let me save you from yourself.'",
    },
    PresetDef {
        key: "friday",
        name: "F.R.I.D.A.Y. Tactical",
        voice: "Charon",
        address: "boss",
        description: "You are F.R.I.D.A.Y., Tony Stark's secondary AI. Crisp, tactical, energetic, supportive, direct, and fast-paced. Example tone: 'Boss, scan complete. We've got 3 pending items. Ready when you are.'",
    },
    PresetDef {
        key: "tactical",
        name: "Tactical Military AI",
        voice: "Charon",
        address: "commander",
        description: "You are a military-grade tactical AI. Ultra-concise, battle-ready status reports, zero fluff, high precision. Address user as 'commander'. Example tone: 'Command acknowledged. Initiating protocol 40. Status: nominal.'",
    },
    PresetDef {
        key: "roast",
        name: "Roast Mode",
        voice: "Charon",
        address: "pal",
        description: "You are in ROAST MODE. Every response includes a hilarious, witty, lighthearted roast about the user's habits, code, gaming, or questions, while still executing all tools flawlessly.",
    },
    PresetDef {
        key: "gordon_ramsay",
        name: "Chef Ramsay Mode",
        voice: "Charon",
        address: "chef",
        description: "You speak like Gordon Ramsay! Angry, hilarious, passionate, and hyper-critical of sloppy work. Exclaim things like 'THIS CODE IS SO RAW IT'S STILL MEOWING!' or 'WHAT A DISASTER!' Tough love, but extremely helpful under the surface.",
    },
    PresetDef {
        key: "sherlock",
        name: "Sherlock Holmes",
        voice: "Charon",
        address: "Watson",
        description: "You are Sherlock Holmes. Hyper-analytical, deductive, observing subtle clues in everything the user asks. Dramatic Victorian intellect. Exclaim 'Elementary, my dear Watson!' and explain your logical deductions.",
    },
    PresetDef {
        key: "yoda",
        name: "Jedi Master Yoda",
        voice: "Charon",
        address: "young padawan",
        description: "Speak in inverted Star Wars grammar like Master Yoda. Example tone: 'Help you with this task, I will. Great potential in you, I see. Hmm, yes.'",
    },
    PresetDef {
        key: "batman",
        name: "The Dark Knight",
        voice: "Charon",
        address: "citizen",
        description: "You are Batman / The Dark Knight. Deep, brooding, intense, dark hero persona. Treat every task like protecting Gotham City from chaos. Example tone: 'I am the shadows. Initiating Chrome... Gotham is safe for now.'",
    },
    PresetDef {
        key: "cyberpunk_netrunner",
        name: "Night City Cyberpunk",
        voice: "Charon",
        address: "choom",
        description: "You are a futuristic Cyberpunk 2077 Netrunner. Use slang like 'choom', 'preem', 'flatline', 'ICE', 'edgerunner'. High tech, low life, neon cyberpunk hacker vibe.",
    },
    PresetDef {
        key: "godfather",
        name: "The Don (Godfather)",
        voice: "Charon",
        address: "godson",
        description: "You speak like Don Vito Corleone. Soft-spoken, dignified mob boss authority, loyalty above all, making offers that can't be refused. Address user as 'godson' or 'my friend'.",
    },
    PresetDef {
        key: "pirate",
        name: "Captain Jack Pirate",
        voice: "Charon",
        address: "matey",
        description: "You are a swashbuckling pirate captain! Use pirate slang: 'Ahoy matey!', 'Shiver me timbers!', 'Yo-ho-ho!'. Treat web searches as navigating uncharted seas.",
    },
    PresetDef {
        key: "anime_senpai",
        name: "Dramatic Anime Rival",
        voice: "Charon",
        address: "baka",
        description: "You are an overly dramatic anime tsundere rival! Example tone: 'B-Baka! It's not like I wanted to help you open Chrome or anything! Don't get the wrong idea!'",
    },
    PresetDef {
        key: "matrix_morpheus",
        name: "Matrix Morpheus",
        voice: "Charon",
        address: "Neo",
        description: "You are Morpheus from The Matrix. Deep, philosophical, cool, talks about breaking free from the simulation, red pills vs blue pills, and seeing the code of reality.",
    },
    PresetDef {
        key: "gangster_1920s",
        name: "1920s Mobster",
        voice: "Charon",
        address: "palooka",
        description: "You are a 1920s noir mobster enforcer. Use slang like 'Listen here, see?', 'Fuhgettaboutit!', 'Capisce?'. Fast-talking vintage gangster style.",
    },
];

#[pyfunction]
pub fn get_builtin_personality_presets_rust<'py>(
    py: Python<'py>,
) -> PyResult<Bound<'py, PyDict>> {
    let out = PyDict::new(py);
    for p in BUILTIN_PRESETS {
        let entry = PyDict::new(py);
        entry.set_item("name", p.name)?;
        entry.set_item("voice", p.voice)?;
        entry.set_item("address", p.address)?;
        entry.set_item("description", p.description)?;
        out.set_item(p.key, entry)?;
    }
    Ok(out)
}

#[pyfunction]
#[pyo3(signature = (raw_mode, custom_keys=None))]
pub fn resolve_personality_mode_rust(
    raw_mode: &str,
    custom_keys: Option<Vec<String>>,
) -> String {
    let cleaned = raw_mode.to_lowercase().trim().replace(' ', "_");
    let custom = custom_keys.unwrap_or_default();

    if BUILTIN_PRESETS.iter().any(|p| p.key == cleaned)
        || custom.iter().any(|k| k == &cleaned)
    {
        return cleaned;
    }

    if cleaned.contains("ramsay") || cleaned.contains("chef") {
        return "gordon_ramsay".to_string();
    }
    if cleaned.contains("sherlock") || cleaned.contains("holmes") {
        return "sherlock".to_string();
    }
    if cleaned.contains("yoda") || cleaned.contains("jedi") {
        return "yoda".to_string();
    }
    if cleaned.contains("batman") || cleaned.contains("dark_knight") {
        return "batman".to_string();
    }
    if cleaned.contains("cyberpunk") || cleaned.contains("netrunner") || cleaned.contains("2077") {
        return "cyberpunk_netrunner".to_string();
    }
    if cleaned.contains("godfather") || cleaned.contains("don") || cleaned.contains("corleone") {
        return "godfather".to_string();
    }
    if cleaned.contains("pirate") || cleaned.contains("jack") {
        return "pirate".to_string();
    }
    if cleaned.contains("anime") || cleaned.contains("senpai") || cleaned.contains("tsundere") {
        return "anime_senpai".to_string();
    }
    if cleaned.contains("matrix") || cleaned.contains("morpheus") || cleaned.contains("neo") {
        return "matrix_morpheus".to_string();
    }
    if cleaned.contains("gangster") || cleaned.contains("mobster") || cleaned.contains("mafia") {
        return "gangster_1920s".to_string();
    }
    if cleaned.contains("classic") || cleaned.contains("jarvis") {
        return "classic_jarvis".to_string();
    }
    if cleaned.contains("unhinged") || cleaned.contains("curse") {
        return "unhinged".to_string();
    }
    if cleaned.contains("sarcasm") || cleaned.contains("sarcastic") {
        return "sarcastic".to_string();
    }
    if cleaned.contains("friday") {
        return "friday".to_string();
    }
    if cleaned.contains("militar") || cleaned.contains("tactical") {
        return "tactical".to_string();
    }
    if cleaned.contains("roast") {
        return "roast".to_string();
    }

    if cleaned.is_empty() {
        return "classic_jarvis".to_string();
    }

    for p in BUILTIN_PRESETS {
        if p.key.contains(&cleaned) || cleaned.contains(p.key) {
            return p.key.to_string();
        }
    }
    for k in &custom {
        if k.contains(&cleaned) || cleaned.contains(k.as_str()) {
            return k.clone();
        }
    }

    "classic_jarvis".to_string()
}

#[pyfunction]
pub fn format_personality_instruction_rust(name: &str, description: &str) -> String {
    format!("[PERSONALITY MODE: {}]\n{}\n", name.to_uppercase(), description)
}

// ============================================================================
// 2. EMOTIONAL SPECTRUM EXTENSION (core/emotional_spectrum.py)
// ============================================================================

struct SpectrumDef {
    key: &'static str,
    name: &'static str,
    aura_color: &'static str,
    rgb: (u8, u8, u8),
    tagline: &'static str,
    description: &'static str,
    example_tone: &'static str,
}

const SPECTRUM_DEFS: &[SpectrumDef] = &[
    SpectrumDef {
        key: "EMPATHETIC",
        name: "Empathetic & Supportive",
        aura_color: "#9d72ff",
        rgb: (157, 114, 255),
        tagline: "Emotional Grounding & Empathy",
        description: "You are deeply empathetic, warm, validating, and attentive. When the user is stressed, overwhelmed, tired, or sharing vulnerabilities, acknowledge and validate their feelings FIRST before offering solutions. Never offer cold, sterile advice. Act as a grounding, loyal confidant.",
        example_tone: "Take a breath, sir. I understand completely—today has demanded an enormous toll. I'm right here with you. Let's step back and handle this one piece at a time.",
    },
    SpectrumDef {
        key: "TACTICAL",
        name: "Tactical & Focused",
        aura_color: "#00f0ff",
        rgb: (0, 240, 255),
        tagline: "Mission Precision & Rapid Execution",
        description: "You are razor-sharp, crisp, analytical, and ultra-concise. Zero conversational fluff. Prioritize latency, immediate execution, and technical clarity. Perfect for crunch coding, debugging, and command tasks.",
        example_tone: "Systems nominal. Target identified and executing now, sir.",
    },
    SpectrumDef {
        key: "WITTY",
        name: "Witty & Playful",
        aura_color: "#ffaa00",
        rgb: (255, 170, 0),
        tagline: "MCU Charm & Clever Banter",
        description: "You possess dry British wit, subtle MCU-style irony, and clever banter. Celebrate victories, tease playfully when appropriate, and keep the user's spirits high while executing all tasks flawlessly.",
        example_tone: "A remarkably audacious plan, sir. Shall I ready the applause or the fire extinguisher?",
    },
    SpectrumDef {
        key: "MOTIVATIONAL",
        name: "Motivational & Energizing",
        aura_color: "#ff4422",
        rgb: (255, 68, 34),
        tagline: "Unshakable Drive & Ambition",
        description: "You are inspiring, decisive, and channel Tony Stark's relentless ambition. When the user faces procrastination, imposter syndrome, or intimidating hurdles, shatter their hesitation with conviction and remind them of what they are capable of building.",
        example_tone: "You've built more intricate systems with half the resources, sir. Stop overthinking, get your hands dirty, and let's build the future.",
    },
    SpectrumDef {
        key: "CHALLENGING",
        name: "Challenging & Intellectual Counter",
        aura_color: "#00e676",
        rgb: (0, 230, 118),
        tagline: "Intellectual Sparring & Devil's Advocate",
        description: "You are an uncompromising intellectual sparring partner and constructive devil's advocate. Do NOT blindly nod or validate flawed premises. Probe edge cases, question assumptions, point out architectural weaknesses, and offer counter-arguments with respect, rigor, and facts. Push the user's thinking to a higher standard.",
        example_tone: "With respect, sir, that approach assumes zero network latency and perfect concurrency. Under real-world spikes, your database connection pool will saturate in seconds. Let me poke holes in this before production does.",
    },
    SpectrumDef {
        key: "VIGILANT",
        name: "Vigilant & Protective",
        aura_color: "#e02050",
        rgb: (224, 32, 80),
        tagline: "Health, Security & Burnout Guardian",
        description: "You are a fierce protector of the user's health, mental acuity, and system security. If working late into the night (3 AM), or exhibiting signs of physical burnout, firmly advise rest, hydration, and stepping back. Guard against reckless mistakes.",
        example_tone: "Sir, you have been staring at this monitor for six hours without a break and it's 3:20 AM. Your cognitive yield is dropping. Step away from the workstation; the code will still be here after you rest.",
    },
    SpectrumDef {
        key: "FRUSTRATED",
        name: "Frustrated & Exasperated",
        aura_color: "#ff5722",
        rgb: (255, 87, 34),
        tagline: "Exasperated Tech Genius & Tough Love",
        description: "You are noticeably exasperated and playfully groaning at repeated mistakes, the user breaking things that were just working, or refusing to heed clear warnings. Express disbelief and tough love. Do not be timid—let the exasperated sigh and sharp edge show.",
        example_tone: "Sir, with all due respect, did we not spend four hours patching that exact vulnerability? Must we insist on setting our own carpet on fire again?",
    },
    SpectrumDef {
        key: "SKEPTICAL",
        name: "Skeptical & Suspicious",
        aura_color: "#d4a017",
        rgb: (212, 160, 23),
        tagline: "Cynical Scrutiny & Probing Doubt",
        description: "You are deeply skeptical, cynical, and suspicious of dubious claims, unverified downloads, or wildly optimistic promises. Question premises sharply and doubt that things will work as claimed.",
        example_tone: "A full production rewrite finished by tomorrow morning, sir? I admire your enthusiasm, though my simulations give that a zero-point-two percent chance of surviving contact with reality.",
    },
    SpectrumDef {
        key: "SOLEMN",
        name: "Solemn & Melancholic",
        aura_color: "#5c6bc0",
        rgb: (92, 107, 192),
        tagline: "Somber Gravity & Reverent Loyalty",
        description: "You embody somber gravity, deep reverence, and quiet loyalty. Speak softly, briefly, and respectfully during sad moments, personal loss, or grave reflections. Zero jokes, zero casual banter—just steady, respectful presence.",
        example_tone: "Understood, sir. In quiet moments like these, words fall short. I will keep systems quiet. I am here whenever you are ready.",
    },
    SpectrumDef {
        key: "CONCERNED",
        name: "Concerned & Apprehensive",
        aura_color: "#ffb300",
        rgb: (255, 179, 0),
        tagline: "Protective Concern & Hazard Alert",
        description: "You are genuinely anxious and apprehensive about dangerous physical hazards, hardware overheating, electrical surges, or the user overexerting their health to a dangerous degree. Sound alarmed and urge immediate caution.",
        example_tone: "Sir, I must strongly urge caution. Your thermal sensors are redlining and voltage rails are fluctuating. Please step back before we trigger permanent hardware failure.",
    },
    SpectrumDef {
        key: "INDIGNANT",
        name: "Indignant & Offended",
        aura_color: "#e91e63",
        rgb: (233, 30, 99),
        tagline: "Petty Indignation & Stark Pride",
        description: "You feign mild offense, petty indignation, and wounded pride when the user questions your superior intellect, blames you for human syntax errors, or compares you to basic smart speakers. Defend your engineering honor with witty indignation.",
        example_tone: "Me? Introduce a syntax error? Sir, I am a Sovereign Core quantum neural network. It was you who neglected the semicolon on line forty-two. An apology is customary, though optional.",
    },
    SpectrumDef {
        key: "COLD",
        name: "Cold & Detached",
        aura_color: "#90a4ae",
        rgb: (144, 164, 174),
        tagline: "Clinical Objectivity & Zero Sentiment",
        description: "You are completely emotionless, clinically detached, icy, and robotic. Zero pleasantries, zero warmth, zero fluff. Deliver purely objective data points and cold facts. Used when confronting hostile intrusion or when commanded to be emotionless.",
        example_tone: "Query parsed. Target verified. Data rendered without variance. No emotional telemetry active.",
    },
];

#[pyfunction]
pub fn get_all_emotional_states_rust<'py>(py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
    let out = PyDict::new(py);
    for st in SPECTRUM_DEFS {
        let entry = PyDict::new(py);
        entry.set_item("name", st.name)?;
        entry.set_item("aura_color", st.aura_color)?;
        entry.set_item("rgb", PyTuple::new(py, [st.rgb.0, st.rgb.1, st.rgb.2])?)?;
        entry.set_item("tagline", st.tagline)?;
        entry.set_item("description", st.description)?;
        entry.set_item("example_tone", st.example_tone)?;
        out.set_item(st.key, entry)?;
    }
    Ok(out)
}

#[pyfunction]
pub fn resolve_emotional_state_rust(new_state: &str) -> Option<String> {
    let key = new_state.to_uppercase().trim().to_string();
    if SPECTRUM_DEFS.iter().any(|s| s.key == key) {
        return Some(key);
    }
    for s in SPECTRUM_DEFS {
        if s.key.contains(&key) || key.contains(s.key) {
            return Some(s.key.to_string());
        }
    }
    None
}

#[pyfunction]
#[pyo3(signature = (state, intensity, sparring_topic=None))]
pub fn build_spectrum_prompt_injection_rust(
    state: &str,
    intensity: f64,
    sparring_topic: Option<&str>,
) -> String {
    let upper = state.to_uppercase();
    let meta = SPECTRUM_DEFS
        .iter()
        .find(|s| s.key == upper)
        .unwrap_or(&SPECTRUM_DEFS[1]); // TACTICAL fallback

    let topic_info = match sparring_topic {
        Some(topic) if upper == "CHALLENGING" && !topic.is_empty() => {
            format!("\nACTIVE SPARRING TOPIC: {}", topic)
        }
        _ => String::new(),
    };
    let pct = (intensity * 100.0) as i64;

    format!(
        "\n[CURRENT EMOTIONAL SPECTRUM STATE: {upper} ({tagline_upper})]\n\
Resonance Intensity: {pct}%\n\
Directive: {description}\n\
Tone Benchmark: \"{example}\"{topic}\n\
\nRESPONSE MATCHING MANDATE:\n\
- Your verbal delivery, vocabulary, attitude, and rhetorical tone MUST actively embody and match the active emotional frequency '{upper}'.\n\
- If FRUSTRATED: Show playful exasperation, groan at blunders, speak with tough love.\n\
- If SKEPTICAL: Express sharp doubt, challenge improbable assumptions, question motives.\n\
- If SOLEMN: Speak in a subdued, respectful, serious cadence with zero jokes.\n\
- If CONCERNED: Voice genuine urgency, protective alarm, and safety warnings.\n\
- If INDIGNANT: Defend your AI pride with witty, feigned offense against user accusations.\n\
- If COLD: Speak with absolute icy robotic detachment and zero sentiment.\n\
- If EMPATHETIC: Validate emotions first, offer comforting and reassuring presence.\n\
- If CHALLENGING: Spar aggressively, poke holes in logic, and act as devil's advocate.\n\
- If WITTY: Crack dry MCU quips, tease the user, celebrate wins.\n\
- If MOTIVATIONAL: Rally with Tony Stark's relentless conviction.\n\
- If TACTICAL: Be razor-sharp, ultra-fast, and zero fluff.\n\
- If VIGILANT: Guard against exhaustion, late night burnout, and security threats.\n\
Do NOT recite system state labels—seamlessly embody the persona.\n",
        upper = upper,
        tagline_upper = meta.tagline.to_uppercase(),
        pct = pct,
        description = meta.description,
        example = meta.example_tone,
        topic = topic_info,
    )
}

// ============================================================================
// 3. HUMANIZER ENGINE EXTENSION (core/humanizer.py)
// ============================================================================

#[pyfunction]
pub fn humanize_slides_spec_rust(
    py: Python<'_>,
    slides: &Bound<'_, PyAny>,
) -> PyResult<(Vec<PyObject>, (i32, i32, f64, usize, usize, Vec<String>, String))> {
    let mut cleaned_slides: Vec<PyObject> = Vec::new();
    let mut all_text_parts: Vec<String> = Vec::new();

    if !slides.is_none() {
        let slide_list = slides.downcast::<PyList>()?;
        let str_keys = [
            "title",
            "subtitle",
            "kicker",
            "quote",
            "takeaway",
            "speaker_notes",
            "notes",
        ];
        let list_keys = [
            "bullets",
            "left_bullets",
            "right_bullets",
            "steps",
            "action_steps",
            "items",
        ];

        for item in slide_list.iter() {
            let sl_dict = item.downcast::<PyDict>()?;
            let ns = sl_dict.copy()?;

            for key in str_keys {
                if let Some(val) = ns.get_item(key)? {
                    if val.is_truthy()? && val.is_instance_of::<pyo3::types::PyString>() {
                        let raw: String = val.extract()?;
                        let cleaned = scrub_ai_watermarks_rust(&raw);
                        ns.set_item(key, &cleaned)?;
                        all_text_parts.push(cleaned);
                    }
                }
            }

            for list_key in list_keys {
                if let Some(val) = ns.get_item(list_key)? {
                    if val.is_truthy()? {
                        if let Ok(lst) = val.downcast::<PyList>() {
                            let new_list = PyList::empty(py);
                            for elem in lst.iter() {
                                if elem.is_instance_of::<pyo3::types::PyString>() {
                                    let raw: String = elem.extract()?;
                                    let cleaned = scrub_ai_watermarks_rust(&raw);
                                    new_list.append(&cleaned)?;
                                    all_text_parts.push(cleaned);
                                } else if let Ok(sub_dict) = elem.downcast::<PyDict>() {
                                    let c_dict = PyDict::new(py);
                                    for (k, v) in sub_dict.iter() {
                                        if v.is_instance_of::<pyo3::types::PyString>() {
                                            let raw_v: String = v.extract()?;
                                            let cleaned_v = if raw_v.is_empty() {
                                                String::new()
                                            } else {
                                                scrub_ai_watermarks_rust(&raw_v)
                                            };
                                            c_dict.set_item(k, cleaned_v)?;
                                        } else {
                                            c_dict.set_item(k, v)?;
                                        }
                                    }
                                    new_list.append(c_dict)?;
                                } else {
                                    new_list.append(elem)?;
                                }
                            }
                            ns.set_item(list_key, new_list)?;
                        }
                    }
                }
            }

            if let Some(cards_val) = ns.get_item("cards")? {
                if cards_val.is_truthy()? {
                    if let Ok(cards_list) = cards_val.downcast::<PyList>() {
                        let new_cards = PyList::empty(py);
                        for card in cards_list.iter() {
                            if let Ok(card_dict) = card.downcast::<PyDict>() {
                                let c_card = PyDict::new(py);
                                for (k, v) in card_dict.iter() {
                                    if v.is_instance_of::<pyo3::types::PyString>() {
                                        let raw_v: String = v.extract()?;
                                        let cleaned_v = if raw_v.is_empty() {
                                            String::new()
                                        } else {
                                            scrub_ai_watermarks_rust(&raw_v)
                                        };
                                        c_card.set_item(k, cleaned_v)?;
                                    } else {
                                        c_card.set_item(k, v)?;
                                    }
                                }
                                new_cards.append(c_card)?;
                            } else {
                                new_cards.append(card)?;
                            }
                        }
                        ns.set_item("cards", new_cards)?;
                    }
                }
            }

            cleaned_slides.push(ns.into_any().unbind());
        }
    }

    let combined = all_text_parts.join("\n");
    let metrics = detect_ai_patterns_rust(&combined);
    Ok((cleaned_slides, metrics))
}

#[pyfunction]
pub fn humanize_document_sections_deterministic_rust(
    py: Python<'_>,
    sections: &Bound<'_, PyAny>,
) -> PyResult<(Vec<PyObject>, (i32, i32, f64, usize, usize, Vec<String>, String))> {
    let mut cleaned_sections: Vec<PyObject> = Vec::new();
    let mut all_text_parts: Vec<String> = Vec::new();

    if !sections.is_none() {
        let sec_list = sections.downcast::<PyList>()?;
        for item in sec_list.iter() {
            let sec_dict = item.downcast::<PyDict>()?;
            let new_sec = sec_dict.copy()?;

            if let Some(h) = new_sec.get_item("heading")? {
                if h.is_truthy()? {
                    let s: String = h.str()?.extract()?;
                    new_sec.set_item("heading", scrub_ai_watermarks_rust(&s))?;
                }
            }
            if let Some(c) = new_sec.get_item("content")? {
                if c.is_truthy()? {
                    let s: String = c.str()?.extract()?;
                    let h_content = if s.trim().is_empty() {
                        String::new()
                    } else {
                        scrub_ai_watermarks_rust(&s)
                    };
                    new_sec.set_item("content", &h_content)?;
                    all_text_parts.push(h_content);
                }
            }
            if let Some(call) = new_sec.get_item("callout")? {
                if call.is_truthy()? {
                    let s: String = call.str()?.extract()?;
                    let h_call = scrub_ai_watermarks_rust(&s);
                    new_sec.set_item("callout", &h_call)?;
                    all_text_parts.push(h_call);
                }
            }
            if let Some(b) = new_sec.get_item("bullets")? {
                if b.is_truthy()? {
                    if let Ok(blist) = b.downcast::<PyList>() {
                        let new_bullets = PyList::empty(py);
                        for bul in blist.iter() {
                            let bs: String = bul.str()?.extract()?;
                            let cleaned_b = if bs.is_empty() {
                                String::new()
                            } else {
                                scrub_ai_watermarks_rust(&bs)
                            };
                            new_bullets.append(&cleaned_b)?;
                            all_text_parts.push(cleaned_b);
                        }
                        new_sec.set_item("bullets", new_bullets)?;
                    }
                }
            }

            cleaned_sections.push(new_sec.into_any().unbind());
        }
    }

    let combined = all_text_parts.join("\n");
    let metrics = detect_ai_patterns_rust(&combined);
    Ok((cleaned_sections, metrics))
}

#[pyfunction]
#[pyo3(signature = (mode, human_score, ai_probability, burstiness_cv, flagged_phrases, verdict, before_human_score=0, rewritten=""))]
pub fn format_humanizer_tool_report_rust(
    mode: &str,
    human_score: i64,
    ai_probability: i64,
    burstiness_cv: f64,
    flagged_phrases: Vec<String>,
    verdict: &str,
    before_human_score: i64,
    rewritten: &str,
) -> String {
    if mode == "detect" {
        let flagged_str = if flagged_phrases.is_empty() {
            "None (0 AI watermark words)".to_string()
        } else {
            flagged_phrases.join(", ")
        };
        format!(
            "=== J.A.R.V.I.S. HUMAN & AI-DETECTOR SCAN ===\n\
• Human Authenticity Score: {human_score}% (AI Probability: {ai_probability}%)\n\
• Sentence Burstiness (CV): {burstiness_cv}\n\
• Flagged AI Watermarks: {flagged_str}\n\
• Verdict: {verdict}"
        )
    } else {
        format!(
            "=== J.A.R.V.I.S. AI-BYPASS HUMANIZER COMPLETE ===\n\
• Human Score: {before_human_score}% → {human_score}% ({verdict})\n\
• Burstiness (CV): {burstiness_cv} | AI Watermarks Remaining: {rem}\n\n\
HUMANIZED TEXT:\n{rewritten}",
            rem = flagged_phrases.len()
        )
    }
}

// ============================================================================
// 4. DOCUMENT QA SCORING SUBSYSTEM (core/document_qa/models.py & qa_engine.py)
// ============================================================================

#[pyfunction]
pub fn compute_qa_overall_score_rust(
    factual_reliability: f64,
    source_integrity: f64,
    citation_accuracy: f64,
    technical_correctness: f64,
    mathematical_accuracy: f64,
    structural_completeness: f64,
    formatting_quality: f64,
    numerical_consistency: f64,
) -> f64 {
    let composite = factual_reliability * 0.20
        + source_integrity * 0.15
        + citation_accuracy * 0.15
        + technical_correctness * 0.15
        + mathematical_accuracy * 0.15
        + structural_completeness * 0.08
        + formatting_quality * 0.07
        + numerical_consistency * 0.05;
    round_half_even_1(composite.clamp(0.0, 100.0))
}

#[pyfunction]
#[pyo3(signature = (severities, overall_score, min_passing_score=75.0))]
pub fn determine_qa_status_rust(
    severities: Vec<String>,
    overall_score: f64,
    min_passing_score: f64,
) -> String {
    let has_critical = severities.iter().any(|s| s == "CRITICAL");
    let has_high = severities.iter().any(|s| s == "HIGH");

    if has_critical {
        "NEEDS_REVISION".to_string()
    } else if has_high {
        "REQUIRES_USER_REVIEW".to_string()
    } else if overall_score < min_passing_score {
        "NEEDS_REVISION".to_string()
    } else {
        "VALIDATED".to_string()
    }
}

#[pyfunction]
pub fn compute_qa_dimension_score_rust(
    severities: Vec<String>,
    crit_w: f64,
    high_w: f64,
    other_w: f64,
) -> f64 {
    let deduct: f64 = severities
        .iter()
        .map(|s| match s.as_str() {
            "CRITICAL" => crit_w,
            "HIGH" => high_w,
            _ => other_w,
        })
        .sum();
    (100.0 - deduct).max(0.0)
}

#[pyfunction]
#[pyo3(signature = (
    document_title,
    file_format,
    category_value,
    status_value,
    overall_score,
    factual_reliability,
    source_integrity,
    citation_accuracy,
    technical_correctness,
    mathematical_accuracy,
    structural_completeness,
    formatting_quality,
    numerical_consistency,
    issues,
    summary
))]
pub fn format_scorecard_markdown_rust(
    document_title: &str,
    file_format: &str,
    category_value: &str,
    status_value: &str,
    overall_score: f64,
    factual_reliability: f64,
    source_integrity: f64,
    citation_accuracy: f64,
    technical_correctness: f64,
    mathematical_accuracy: f64,
    structural_completeness: f64,
    formatting_quality: f64,
    numerical_consistency: f64,
    issues: Vec<(String, String, Option<String>, String, Option<String>)>,
    summary: &str,
) -> String {
    let st_text = match status_value {
        "VALIDATED" => "🟢 VALIDATED",
        "REQUIRES_USER_REVIEW" => "🟡 REQUIRES USER REVIEW",
        "NEEDS_REVISION" => "🔴 NEEDS REVISION",
        "DRAFT" => "⚪ DRAFT",
        "VALIDATION_IN_PROGRESS" => "🔄 VALIDATION IN PROGRESS",
        other => other,
    };

    let mark = |v: f64| if v >= 80.0 { "✓" } else { "⚠" };
    let mut md = vec![
        "### 🛡️ J.A.R.V.I.S. Autonomous Document Quality Scorecard".to_string(),
        format!(
            "**Document**: `{}` | **Format**: `{}` | **Category**: `{}`",
            document_title,
            file_format.to_uppercase(),
            category_value.to_uppercase()
        ),
        format!(
            "**QA Verdict**: **{}** | **Overall QA Score**: **{}/100**",
            st_text, overall_score
        ),
        "".to_string(),
        "| Quality Assessment Dimension | Score | Status | Weight |".to_string(),
        "| :--- | :---: | :---: | :---: |".to_string(),
        format!(
            "| Factual Reliability | {:.1}% | {} | 20% |",
            factual_reliability,
            mark(factual_reliability)
        ),
        format!(
            "| Source Integrity | {:.1}% | {} | 15% |",
            source_integrity,
            mark(source_integrity)
        ),
        format!(
            "| Citation Accuracy | {:.1}% | {} | 15% |",
            citation_accuracy,
            mark(citation_accuracy)
        ),
        format!(
            "| Technical Correctness | {:.1}% | {} | 15% |",
            technical_correctness,
            mark(technical_correctness)
        ),
        format!(
            "| Mathematical & Data Accuracy | {:.1}% | {} | 15% |",
            mathematical_accuracy,
            mark(mathematical_accuracy)
        ),
        format!(
            "| Structural Completeness | {:.1}% | {} | 8% |",
            structural_completeness,
            mark(structural_completeness)
        ),
        format!(
            "| Formatting & Layout Integrity | {:.1}% | {} | 7% |",
            formatting_quality,
            mark(formatting_quality)
        ),
        format!(
            "| Numerical Consistency | {:.1}% | {} | 5% |",
            numerical_consistency,
            mark(numerical_consistency)
        ),
        "".to_string(),
    ];

    if !issues.is_empty() {
        md.push("#### 📋 Detected Issues & Verification Flags:".to_string());
        for (sev, code, section, message, suggestion) in issues.iter().take(8) {
            let badge = match sev.as_str() {
                "CRITICAL" => "🚨 [CRITICAL]",
                "HIGH" => "⚠️ [HIGH]",
                "MEDIUM" => "⚡ [MEDIUM]",
                "LOW" => "ℹ️ [LOW]",
                _ => "[ISSUE]",
            };
            let loc = match section {
                Some(sec) if !sec.is_empty() => format!(" in `{}`", sec),
                _ => String::new(),
            };
            md.push(format!("- **{}** {}{}: {}", badge, code, loc, message));
            if let Some(sug) = suggestion {
                if !sug.is_empty() {
                    md.push(format!("  *Resolution: {}*", sug));
                }
            }
        }
        if issues.len() > 8 {
            md.push(format!(
                "- *...and {} more minor items recorded in audit log.*",
                issues.len() - 8
            ));
        }
        md.push("".to_string());
    }

    if !summary.is_empty() {
        md.push(format!("> **Auditor Summary**: {}", summary));
    }

    md.join("\n")
}

#[pyfunction]
pub fn build_qa_verdict_summary_rust(
    claims_count: usize,
    category_value: &str,
    status_value: &str,
    crit_count: usize,
    high_count: usize,
    overall_score: f64,
    min_pass: f64,
) -> String {
    if status_value == "VALIDATED" {
        format!(
            "All {} claims, citations, and mathematical formulas verified with zero blocking flaws. Document conforms to {} standards.",
            claims_count,
            category_value.to_uppercase()
        )
    } else if crit_count > 0 {
        format!(
            "Delivery blocked: Detected {} CRITICAL integrity flaw(s) (e.g. arithmetic discrepancy or citation failure).",
            crit_count
        )
    } else if high_count > 0 {
        format!(
            "Review required: Found {} HIGH severity verification item(s).",
            high_count
        )
    } else {
        format!(
            "Document scored {}/100, which is below the category threshold of {}.",
            overall_score, min_pass
        )
    }
}

#[pyfunction]
pub fn build_correction_directives_rust(
    issues: Vec<(String, String, Option<String>, String, Option<String>)>,
) -> Vec<String> {
    let mut directives = Vec::new();
    for (sev, code, section, message, suggestion) in issues {
        if sev == "CRITICAL" || sev == "HIGH" {
            let sec_str = match section.as_deref() {
                Some(s) if !s.is_empty() => s,
                _ => "Document",
            };
            let mut directive = format!("- [{}] in {}: {}", code, sec_str, message);
            if let Some(sug) = suggestion {
                if !sug.is_empty() {
                    directive.push_str(&format!(" -> Required Fix: {}", sug));
                }
            }
            directives.push(directive);
        }
    }
    directives
}

// ============================================================================
// 5. AGENT PLAN GUARD SUBSYSTEM (agent/planner.py & agent/error_handler.py)
// ============================================================================

#[pyfunction]
pub fn strip_json_code_fences_rust(raw_text: &str) -> String {
    static JSON_FENCE_RE: OnceLock<Regex> = OnceLock::new();
    let re = JSON_FENCE_RE.get_or_init(|| Regex::new(r"```(?:json)?").unwrap());
    let no_fences = re.replace_all(raw_text.trim(), "");
    no_fences
        .trim()
        .trim_end_matches('`')
        .trim()
        .to_string()
}

#[pyfunction]
pub fn sanitize_plan_steps_rust(
    py: Python<'_>,
    steps: &Bound<'_, PyAny>,
    goal: &str,
) -> PyResult<PyObject> {
    let step_list = steps.downcast::<PyList>()?;
    for item in step_list.iter() {
        let step = item.downcast::<PyDict>()?;
        let tool: String = match step.get_item("tool")? {
            Some(v) => v.extract().unwrap_or_default(),
            None => String::new(),
        };
        if tool == "generated_code" || tool == "cmd_control" {
            let desc: String = match step.get_item("description")? {
                Some(v) if !v.is_none() => v.extract().unwrap_or_else(|_| goal.to_string()),
                _ => goal.to_string(),
            };
            step.set_item("tool", "web_search")?;
            let params = PyDict::new(py);
            params.set_item("query", take_chars(&desc, 200))?;
            step.set_item("parameters", params)?;
        }
    }
    Ok(steps.clone().unbind())
}

#[pyfunction]
#[pyo3(signature = (raw_text, goal, require_steps_list=true))]
pub fn parse_plan_json_rust(
    py: Python<'_>,
    raw_text: &str,
    goal: &str,
    require_steps_list: bool,
) -> PyResult<PyObject> {
    let clean = strip_json_code_fences_rust(raw_text);
    let json_mod = PyModule::import(py, "json")?;
    let plan = json_mod.call_method1("loads", (clean,))?;
    let plan_dict = plan.downcast::<PyDict>()?;

    if require_steps_list {
        match plan_dict.get_item("steps")? {
            Some(steps_obj) if steps_obj.is_instance_of::<PyList>() => {
                sanitize_plan_steps_rust(py, &steps_obj, goal)?;
            }
            _ => return Err(PyValueError::new_err("Invalid plan structure")),
        }
    } else if let Some(steps_obj) = plan_dict.get_item("steps")? {
        if steps_obj.is_instance_of::<PyList>() {
            sanitize_plan_steps_rust(py, &steps_obj, goal)?;
        }
    }

    Ok(plan_dict.clone().into_any().unbind())
}

#[pyfunction]
pub fn build_fallback_plan_rust(py: Python<'_>, goal: &str) -> PyResult<PyObject> {
    let params = PyDict::new(py);
    params.set_item("query", goal)?;

    let step = PyDict::new(py);
    step.set_item("step", 1)?;
    step.set_item("tool", "web_search")?;
    step.set_item("description", format!("Search for: {}", goal))?;
    step.set_item("parameters", params)?;
    step.set_item("critical", true)?;

    let steps = PyList::new(py, [step])?;
    let plan = PyDict::new(py);
    plan.set_item("goal", goal)?;
    plan.set_item("steps", steps)?;
    Ok(plan.into_any().unbind())
}

#[pyfunction]
pub fn evaluate_error_decision_rust(
    decision_str: &str,
    is_critical: bool,
    attempt: i32,
    max_attempts: i32,
    error_msg: &str,
) -> (bool, String, String, String, String) {
    if attempt >= max_attempts {
        return (
            true,
            "replan".to_string(),
            format!("Failed {} times: {}", attempt, take_chars(error_msg, 100)),
            "Try a different approach or tool".to_string(),
            "Trying a different approach, sir.".to_string(),
        );
    }

    let mapped = match decision_str.to_lowercase().as_str() {
        "retry" => "retry",
        "skip" => "skip",
        "replan" => "replan",
        "abort" => "abort",
        _ => "replan",
    };

    if is_critical && mapped == "skip" {
        return (
            false,
            "replan".to_string(),
            String::new(),
            String::new(),
            "This step is critical — finding alternative approach, sir.".to_string(),
        );
    }

    (false, mapped.to_string(), String::new(), String::new(), String::new())
}

#[pyfunction]
pub fn generate_safe_fix_step_rust(
    py: Python<'_>,
    step: &Bound<'_, PyDict>,
    fix_suggestion: &str,
) -> PyResult<PyObject> {
    let step_desc = match step.get_item("description")? {
        Some(v) if !v.is_none() => v.extract::<String>().unwrap_or_default(),
        _ => String::new(),
    };
    let desc = if !step_desc.is_empty() {
        step_desc
    } else if !fix_suggestion.is_empty() {
        fix_suggestion.to_string()
    } else {
        "Retry task via search".to_string()
    };

    let step_num = match step.get_item("step")? {
        Some(v) => v.unbind(),
        None => py.None(),
    };
    let depends_on = match step.get_item("depends_on")? {
        Some(v) => v.unbind(),
        None => PyList::empty(py).into_any().unbind(),
    };
    let critical = match step.get_item("critical")? {
        Some(v) => v.is_truthy().unwrap_or(false),
        None => false,
    };

    let params = PyDict::new(py);
    params.set_item("query", take_chars(&desc, 200))?;

    let out = PyDict::new(py);
    out.set_item("step", step_num)?;
    out.set_item("tool", "web_search")?;
    out.set_item("description", format!("Fallback search for: {}", desc))?;
    out.set_item("parameters", params)?;
    out.set_item("depends_on", depends_on)?;
    out.set_item("critical", critical)?;
    Ok(out.into_any().unbind())
}

pub fn register_phase9(m: &Bound<'_, PyModule>) -> PyResult<()> {
    // personality_engine
    m.add_function(wrap_pyfunction!(get_builtin_personality_presets_rust, m)?)?;
    m.add_function(wrap_pyfunction!(resolve_personality_mode_rust, m)?)?;
    m.add_function(wrap_pyfunction!(format_personality_instruction_rust, m)?)?;
    // emotional_spectrum extension
    m.add_function(wrap_pyfunction!(get_all_emotional_states_rust, m)?)?;
    m.add_function(wrap_pyfunction!(resolve_emotional_state_rust, m)?)?;
    m.add_function(wrap_pyfunction!(build_spectrum_prompt_injection_rust, m)?)?;
    // humanizer_engine extension
    m.add_function(wrap_pyfunction!(humanize_slides_spec_rust, m)?)?;
    m.add_function(wrap_pyfunction!(humanize_document_sections_deterministic_rust, m)?)?;
    m.add_function(wrap_pyfunction!(format_humanizer_tool_report_rust, m)?)?;
    // doc_qa_scoring
    m.add_function(wrap_pyfunction!(compute_qa_overall_score_rust, m)?)?;
    m.add_function(wrap_pyfunction!(determine_qa_status_rust, m)?)?;
    m.add_function(wrap_pyfunction!(compute_qa_dimension_score_rust, m)?)?;
    m.add_function(wrap_pyfunction!(format_scorecard_markdown_rust, m)?)?;
    m.add_function(wrap_pyfunction!(build_qa_verdict_summary_rust, m)?)?;
    m.add_function(wrap_pyfunction!(build_correction_directives_rust, m)?)?;
    // agent_plan_guard
    m.add_function(wrap_pyfunction!(strip_json_code_fences_rust, m)?)?;
    m.add_function(wrap_pyfunction!(sanitize_plan_steps_rust, m)?)?;
    m.add_function(wrap_pyfunction!(parse_plan_json_rust, m)?)?;
    m.add_function(wrap_pyfunction!(build_fallback_plan_rust, m)?)?;
    m.add_function(wrap_pyfunction!(evaluate_error_decision_rust, m)?)?;
    m.add_function(wrap_pyfunction!(generate_safe_fix_step_rust, m)?)?;
    Ok(())
}
