# 🧠 AI Prompt Playground

A production-ready, ChatGPT-inspired prompt engineering playground built with
**Python** and **Streamlit**, powered by the **Groq (xAI) API**.

Design prompts with fine-grained control over prompt type, audience, output
format, and response length — then get an automatic quality score and
improvement suggestions for every prompt you send.

---

## ✨ Features

- **ChatGPT-style UI** — dark theme, chat bubbles, avatar icons, fixed bottom
  input box, and a live typing animation while the model responds.
- **Groq API integration** — streaming responses with retry/backoff and
  clear error handling.
- **Prompt engineering controls**
  - Custom System Prompt
  - Prompt Type: Zero-shot / One-shot / Few-shot (with an example editor)
  - Audience selector
  - Output Format selector (Markdown, JSON, Table, Code, etc.)
  - Response Length selector (Concise / Balanced / Detailed)
- **Prompt Evaluation** — heuristic scoring (0–100) across clarity,
  specificity, and constraints, plus an optional LLM-assisted deep review.
- **Prompt Improvement Suggestions** — actionable tips shown alongside every
  evaluated prompt.
- **Prompt History** — multiple named chats, session-based (no database
  required), switch or delete chats from the sidebar.
- **Export** — download your full history as JSON or CSV.
- **Copy Response** and **Regenerate Response** buttons on every AI reply.
- **Clear Conversation** button.
- Fully responsive layout.

---

## 📁 Project Structure

```
.
├── app.py              # Streamlit UI & orchestration
├── llm.py               # Groq API client (streaming + non-streaming)
├── prompt_builder.py    # Builds final LLM messages from options
├── evaluator.py          # Prompt quality scoring & suggestions
├── history.py             # Session-based chat history
├── export.py               # JSON / CSV export
├── config.py                # Constants & default settings
├── styles.py                  # Custom CSS (ChatGPT-inspired dark theme)
├── requirements.txt
└── README.md
```

---

## 🚀 Getting Started

### 1. Clone & install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure your Groq API key

The app **never** hard-codes your API key. Choose one of the following:

**Option A — Environment variable**

```bash
export GROQ_API_KEY="your-xai-api-key"
```

**Option B — Streamlit secrets**

Create `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "your-xai-api-key"
```

> Get an API key from the [xAI console](https://console.x.ai).

### 3. Run the app

```bash
streamlit run app.py
```

The app will open at `http://localhost:8501`.

---

## 🧭 Using the Playground

1. Open **Settings → Model & API** in the sidebar to pick a Groq model and
   confirm your API key is detected.
2. Open **Prompt Engineering** to set a system prompt, choose a prompt type
   (add few-shot examples if desired), pick an audience, output format, and
   response length.
3. Type your message in the input box at the bottom and hit Enter.
4. Watch the typing animation while Groq streams its reply.
5. Expand the **Prompt evaluation** card under your message to see a score
   and improvement suggestions.
6. Use **Copy** to grab a response, **Regenerate** to try again with the
   same options, or **New Chat** to start fresh.
7. Export your entire history as JSON or CSV any time from the sidebar.

---

## 🔧 Configuration

All tunable defaults (models, audiences, formats, response lengths, retry
counts, etc.) live in `config.py` — edit that file to customize the app
without touching UI or business logic.

---

## 🛡️ Notes on Production Use

- API keys are read from environment/secrets only — never logged or stored
  in chat history.
- Network calls include timeouts and retry-with-backoff for transient
  failures (429 / 5xx).
- All chat state is session-scoped (`st.session_state`); for persistence
  across restarts or multiple users, plug `history.py` into a database of
  your choice.
- HTML is escaped before being injected into chat bubbles to prevent markup
  injection from model output or user input.

---

## 📄 License

This project is provided as-is for educational and internal tooling use.
