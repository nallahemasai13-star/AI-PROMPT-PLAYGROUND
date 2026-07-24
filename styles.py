"""
styles.py
---------
All custom CSS lives here as a single string, injected once via
`st.markdown(..., unsafe_allow_html=True)` from app.py. Keeping CSS out of
app.py keeps the layout logic readable.

The theme is an original palette *inspired by* modern chat assistants but
not copying any specific brand's logos, wordmarks, or exact color tokens.
Two palettes (light / dark) are provided; `get_custom_css(theme)` swaps the
CSS custom-property values while every other rule stays identical, which is
what makes the runtime light/dark toggle in app.py work with zero
duplicated layout code.
"""

# --------------------------------------------------------------------------
# Palettes
# --------------------------------------------------------------------------
_LIGHT_VARS = """
    --bg-primary: #ffffff;
    --bg-secondary: #f8f8fc;
    --bg-tertiary: #f2f2fa;
    --bg-elevated: #eceefc;
    --border-subtle: #e6e7f0;
    --text-primary: #1f2130;
    --text-secondary: #5b5d6e;
    --text-muted: #9799a8;
    --accent: #6d5ef0;
    --accent-hover: #5c4cdb;
    --accent-soft: rgba(109, 94, 240, 0.12);
    --user-bubble-bg: #eef0fd;
    --user-bubble-border: #dcdffa;
    --assistant-bubble-bg: #ffffff;
    --assistant-bubble-border: #e6e7f0;
    --warning-bg: #fff8ec;
    --warning-border: #ffdca8;
    --warning-icon: #f59e0b;
    --success: #16a34a;
    --danger: #dc2626;
    --shadow-sm: 0 1px 2px rgba(16, 24, 40, 0.06);
    --shadow-md: 0 4px 14px rgba(16, 24, 40, 0.08);
    --avatar-user-grad: linear-gradient(135deg, #7c6ff0, #5b4bd6);
    --avatar-assistant-grad: linear-gradient(135deg, #b7c1ff, #8f9dfb);
"""

_DARK_VARS = """
    --bg-primary: #0f0f13;
    --bg-secondary: #17171d;
    --bg-tertiary: #1e1e26;
    --bg-elevated: #262633;
    --border-subtle: #2c2c38;
    --text-primary: #ececf1;
    --text-secondary: #a8a8b8;
    --text-muted: #74748a;
    --accent: #8b7bf7;
    --accent-hover: #a297f9;
    --accent-soft: rgba(139, 123, 247, 0.18);
    --user-bubble-bg: #2b2a45;
    --user-bubble-border: #3c3a5e;
    --assistant-bubble-bg: #1a1a22;
    --assistant-bubble-border: #2c2c38;
    --warning-bg: #2e2411;
    --warning-border: #5a4419;
    --warning-icon: #f0b656;
    --success: #22c55e;
    --danger: #ef4444;
    --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.35);
    --shadow-md: 0 4px 14px rgba(0, 0, 0, 0.45);
    --avatar-user-grad: linear-gradient(135deg, #8b7bf7, #5c4cdb);
    --avatar-assistant-grad: linear-gradient(135deg, #4b4a63, #35354a);
"""

# --------------------------------------------------------------------------
# Static rules (identical for both themes — everything reads var(--...))
# --------------------------------------------------------------------------
_BASE_CSS = """
:root {
    --radius-sm: 8px;
    --radius-md: 12px;
    --radius-lg: 18px;
    --radius-pill: 999px;
}

html, body, [class*="css"] {
    font-family: "Inter", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
}

.stApp {
    background-color: var(--bg-primary);
    color: var(--text-primary);
    transition: background-color 0.2s ease, color 0.2s ease;
}

#MainMenu, footer, header {visibility: hidden;}

.block-container {
    padding-top: 1rem !important;
    padding-bottom: 9rem !important;
    max-width: 900px;
}

/* ---------------------------------------------------------------------- */
/* Sidebar                                                                 */
/* ---------------------------------------------------------------------- */
section[data-testid="stSidebar"] {
    background-color: var(--bg-secondary);
    border-right: 1px solid var(--border-subtle);
}
section[data-testid="stSidebar"] .block-container {
    padding-top: 1.2rem;
}

.sidebar-brand {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 1.1rem;
    padding: 0 0.1rem;
}
.sidebar-brand-icon {
    width: 38px;
    height: 38px;
    border-radius: 11px;
    background: var(--avatar-user-grad);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.15rem;
    flex-shrink: 0;
    box-shadow: var(--shadow-sm);
}
.sidebar-brand-text h1 {
    font-size: 1.05rem;
    font-weight: 700;
    color: var(--text-primary);
    margin: 0;
    line-height: 1.2;
}
.sidebar-brand-text p {
    font-size: 0.75rem;
    color: var(--text-muted);
    margin: 0;
    letter-spacing: 0.02em;
}

.sidebar-section-label {
    font-size: 0.7rem;
    text-transform: uppercase;
    letter-spacing: 0.07em;
    color: var(--text-muted);
    margin: 1.2rem 0 0.5rem 0.2rem;
    font-weight: 700;
}

/* ---------------------------------------------------------------------- */
/* Buttons - general                                                      */
/* ---------------------------------------------------------------------- */
.stButton > button {
    background-color: var(--bg-primary);
    color: var(--text-primary);
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-md);
    padding: 0.5rem 0.9rem;
    font-size: 0.87rem;
    font-weight: 500;
    box-shadow: var(--shadow-sm);
    transition: background-color 0.15s ease, border-color 0.15s ease, box-shadow 0.15s ease, color 0.15s ease;
    width: 100%;
}
.stButton > button:hover {
    background-color: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent);
}
.stButton > button:active { background-color: var(--accent-soft); }

button[kind="primary"] {
    background: var(--avatar-user-grad) !important;
    border-color: transparent !important;
    color: white !important;
    font-weight: 600 !important;
    box-shadow: var(--shadow-md) !important;
}
button[kind="primary"]:hover { filter: brightness(1.06); }

/* ---------------------------------------------------------------------- */
/* Top status bar                                                         */
/* ---------------------------------------------------------------------- */
.top-bar {
    display: flex;
    justify-content: flex-end;
    align-items: center;
    gap: 0.6rem;
    padding: 0.2rem 0 1rem 0;
}
.status-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.4rem 0.9rem;
    border: 1px solid var(--border-subtle);
    border-radius: var(--radius-pill);
    background-color: var(--bg-primary);
    box-shadow: var(--shadow-sm);
    font-size: 0.82rem;
    color: var(--text-secondary);
}
.status-badge .model-name { color: var(--text-primary); font-weight: 600; }
.status-dot {
    width: 7px; height: 7px; border-radius: 50%;
    display: inline-block;
}
.status-dot.connected { background-color: var(--success); box-shadow: 0 0 0 3px rgba(22,163,74,0.15); }
.status-dot.disconnected { background-color: var(--danger); box-shadow: 0 0 0 3px rgba(220,38,38,0.15); }
.status-text.connected { color: var(--success); font-weight: 600; }
.status-text.disconnected { color: var(--danger); font-weight: 600; }

/* Theme toggle button, rendered via Streamlit button but compact + round */
.theme-toggle-wrap .stButton > button {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    padding: 0;
    font-size: 1.05rem;
    box-shadow: var(--shadow-sm);
}

/* ---------------------------------------------------------------------- */
/* Chat header (empty state)                                             */
/* ---------------------------------------------------------------------- */
.chat-header {
    display: flex;
    flex-direction: column;
    align-items: center;
    text-align: center;
    padding: 2rem 0 2.5rem 0;
    color: var(--text-secondary);
}
.chat-header h1 { font-size: 1.6rem; color: var(--text-primary); margin-bottom: 0.3rem; }
.chat-header p { font-size: 0.92rem; color: var(--text-muted); }

/* ---------------------------------------------------------------------- */
/* Chat bubbles                                                          */
/* ---------------------------------------------------------------------- */
.msg-row {
    display: flex;
    width: 100%;
    margin-bottom: 1.4rem;
    align-items: flex-start;
    animation: fadeIn 0.25s ease;
}
.msg-row.user { justify-content: flex-end; }
.msg-row.assistant { justify-content: flex-start; }

.msg-bubble {
    max-width: 78%;
    padding: 0.85rem 1.05rem;
    border-radius: var(--radius-lg);
    line-height: 1.55;
    font-size: 0.96rem;
    white-space: pre-wrap;
    word-wrap: break-word;
    box-shadow: var(--shadow-sm);
}
.msg-bubble.user {
    background-color: var(--user-bubble-bg);
    color: var(--text-primary);
    border: 1px solid var(--user-bubble-border);
    border-bottom-right-radius: 4px;
}
.msg-bubble.assistant {
    background-color: var(--assistant-bubble-bg);
    color: var(--text-primary);
    border: 1px solid var(--assistant-bubble-border);
    border-bottom-left-radius: 4px;
}
.msg-bubble.assistant.warning {
    background-color: var(--warning-bg);
    border-color: var(--warning-border);
    display: flex;
    gap: 0.6rem;
    align-items: flex-start;
}
.msg-bubble.assistant.warning .warning-icon { color: var(--warning-icon); flex-shrink: 0; }

.msg-meta {
    font-size: 0.7rem;
    color: var(--text-muted);
    margin-top: 0.35rem;
    padding: 0 0.2rem;
    display: flex;
    align-items: center;
    gap: 0.3rem;
}
.msg-row.user .msg-meta { justify-content: flex-end; }
.msg-row.user .msg-meta .read-check { color: var(--accent); }

.avatar {
    width: 32px;
    height: 32px;
    border-radius: 50%;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 0.9rem;
    flex-shrink: 0;
    box-shadow: var(--shadow-sm);
}
.avatar.user { background: var(--avatar-user-grad); color: white; margin-left: 10px; }
.avatar.assistant { background: var(--avatar-assistant-grad); color: white; margin-right: 10px; }

/* ---------------------------------------------------------------------- */
/* Typing indicator                                                       */
/* ---------------------------------------------------------------------- */
.typing-indicator {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 0.75rem 1.1rem;
    background-color: var(--assistant-bubble-bg);
    border: 1px solid var(--assistant-bubble-border);
    border-radius: var(--radius-lg);
    border-bottom-left-radius: 4px;
    box-shadow: var(--shadow-sm);
}
.typing-dot {
    width: 7px; height: 7px; border-radius: 50%;
    background-color: var(--accent);
    animation: typingBounce 1.2s infinite ease-in-out;
}
.typing-dot:nth-child(2) { animation-delay: 0.18s; }
.typing-dot:nth-child(3) { animation-delay: 0.36s; }

@keyframes typingBounce {
    0%, 60%, 100% { transform: translateY(0); opacity: 0.5; }
    30% { transform: translateY(-5px); opacity: 1; }
}
@keyframes fadeIn {
    from { opacity: 0; transform: translateY(4px); }
    to { opacity: 1; transform: translateY(0); }
}

/* ---------------------------------------------------------------------- */
/* Prompt input area                                                      */
/* ---------------------------------------------------------------------- */
div[data-testid="stChatInput"] {
    background-color: var(--bg-primary);
    border-top: 1px solid var(--border-subtle);
}
div[data-testid="stChatInput"] textarea {
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
    border-radius: var(--radius-pill) !important;
    border: 1px solid var(--border-subtle) !important;
    box-shadow: var(--shadow-sm) !important;
    padding-left: 1.1rem !important;
}
div[data-testid="stChatInput"] textarea::placeholder { color: var(--text-muted) !important; }
div[data-testid="stChatInput"] button {
    background: var(--avatar-user-grad) !important;
    border-radius: 50% !important;
    border: none !important;
}
div[data-testid="stChatInput"] button svg { fill: white !important; }

/* ---------------------------------------------------------------------- */
/* Inline action row (copy / regenerate)                                  */
/* ---------------------------------------------------------------------- */
.action-row { display: flex; gap: 0.4rem; margin-top: 0.35rem; }

/* ---------------------------------------------------------------------- */
/* Evaluation card / expander                                            */
/* ---------------------------------------------------------------------- */
.eval-score-badge {
    display: inline-block;
    padding: 0.15rem 0.65rem;
    border-radius: var(--radius-pill);
    font-weight: 700;
    font-size: 0.82rem;
    margin-bottom: 0.5rem;
}
div[data-testid="stExpander"] {
    border: 1px solid var(--border-subtle) !important;
    border-radius: var(--radius-md) !important;
    background-color: var(--bg-secondary) !important;
    box-shadow: var(--shadow-sm);
    margin-bottom: 1rem;
}

/* ---------------------------------------------------------------------- */
/* History cards (bordered containers)                                   */
/* ---------------------------------------------------------------------- */
[data-testid="stVerticalBlockBorderWrapper"] {
    border-radius: var(--radius-md) !important;
    border-color: var(--border-subtle) !important;
    background-color: var(--bg-primary) !important;
    box-shadow: var(--shadow-sm);
    margin-bottom: 0.55rem;
    transition: border-color 0.15s ease, background-color 0.15s ease;
}
[data-testid="stVerticalBlockBorderWrapper"]:has(.active-chat-marker) {
    border-color: var(--accent) !important;
    background-color: var(--accent-soft) !important;
}
.history-card-title {
    font-size: 0.86rem;
    font-weight: 600;
    color: var(--text-primary);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
}
.history-card-time { font-size: 0.72rem; color: var(--text-muted); }

/* ---------------------------------------------------------------------- */
/* Segmented control (Prompt Type radio)                                 */
/* ---------------------------------------------------------------------- */
div[data-testid="stRadio"] > div[role="radiogroup"] {
    display: flex;
    gap: 4px;
    background-color: var(--bg-tertiary);
    padding: 4px;
    border-radius: var(--radius-md);
}
div[data-testid="stRadio"] label {
    flex: 1;
    justify-content: center;
    border-radius: var(--radius-sm);
    padding: 0.35rem 0.6rem !important;
    margin: 0 !important;
    font-size: 0.83rem;
    transition: background-color 0.15s ease, color 0.15s ease;
}
div[data-testid="stRadio"] label:has(input:checked) {
    background-color: var(--bg-primary);
    box-shadow: var(--shadow-sm);
}
div[data-testid="stRadio"] label:has(input:checked) p {
    color: var(--accent) !important;
    font-weight: 600;
}
div[data-testid="stRadio"] label > div:first-child { display: none; }

/* ---------------------------------------------------------------------- */
/* Misc widget theming                                                    */
/* ---------------------------------------------------------------------- */
.stTextArea textarea, .stTextInput input {
    background-color: var(--bg-primary) !important;
    color: var(--text-primary) !important;
    border: 1px solid var(--border-subtle) !important;
    border-radius: var(--radius-md) !important;
}
.stSelectbox > div > div {
    background-color: var(--bg-primary) !important;
    border-radius: var(--radius-md) !important;
    border: 1px solid var(--border-subtle) !important;
}
.stSlider [data-baseweb="slider"] div[role="slider"] { background-color: var(--accent) !important; }
hr { border-color: var(--border-subtle); }
.stCheckbox label p, .stRadio label p, label { color: var(--text-primary) !important; }
.stCaption, [data-testid="stCaptionContainer"] { color: var(--text-muted) !important; }

/* Responsive tweaks */
@media (max-width: 640px) {
    .msg-bubble { max-width: 90%; }
    .block-container { padding-left: 0.6rem; padding-right: 0.6rem; }
}
"""


def get_custom_css(theme: str = "light") -> str:
    """
    Build the full <style> block for the requested theme ('light' or
    'dark'). Only the :root variable values change between themes — every
    other rule in `_BASE_CSS` references `var(--token)` so it adapts
    automatically.
    """
    palette = _DARK_VARS if theme == "dark" else _LIGHT_VARS
    return f"<style>\n:root {{\n{palette}\n}}\n{_BASE_CSS}\n</style>"


# Backwards-compatible default export (light theme) for any external code
# that still imports CUSTOM_CSS directly.
CUSTOM_CSS = get_custom_css("light")