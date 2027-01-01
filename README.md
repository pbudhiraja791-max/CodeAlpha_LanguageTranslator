# 🌐 LinguaFlow — AI Language Translation Tool

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.38%2B-FF4B4B.svg)](https://streamlit.io/)
[![CodeAlpha](https://img.shields.io/badge/CodeAlpha-AI%20Internship%20Project%201-D8C3AD.svg)](https://www.codealpha.tech/)

A minimalist, dark-themed **AI Language Translation Tool** built with Python, Streamlit, `deep-translator` (Google Translate), and `gTTS` (Google Text-to-Speech) as **Project 1** for the **CodeAlpha Artificial Intelligence Internship** (1 January – 30 January 2027).

---

## ✨ Overview

**LinguaFlow** provides fast, accurate neural translation across **130+ languages** in a clean charcoal-and-champagne SaaS interface. Users can type or paste up to 5,000 characters, auto-detect the source language, swap languages with one click, copy translations, listen to spoken audio via Text-to-Speech, download results as `.txt`, and manage session history and favourites.

---

## 🚀 Features

- **130+ Languages & Auto-Detect:** Translate between 130+ languages with automatic source language detection (`Auto-Detect`).
- **One-Click Language Swap:** Instantly swap Source and Target languages along with active text.
- **Live Word & Character Counters:** Real-time word count and `5,000`-character limit tracking.
- **One-Click Copy:** Client-side clipboard copy button with instant `"Copied"` feedback.
- **Text-to-Speech (TTS):** In-memory MP3 audio playback powered by `gTTS`.
- **Download as TXT:** Export any translated output directly as a `.txt` file.
- **Session History & Favourites:** View recent translations and bookmark favourites in the sidebar (*Note: History and Favourites are session-based in memory via `st.session_state` and reset when the browser session ends*).
- **Robust Error Handling:** Gracefully handles empty input, character limits, network errors, unsupported TTS languages, and rate limits.

---

## 🛠️ Technologies Used

| Component | Technology |
| :--- | :--- |
| **Language** | Python 3.10+ |
| **Web Framework / UI** | Streamlit + Custom CSS & Lucide-style SVG Icons |
| **Translation Engine** | `deep-translator` (`GoogleTranslator`) + `requests` fallback |
| **Text-to-Speech** | `gTTS` (Google Text-to-Speech) |

---

## 📁 Project Structure

```text
CodeAlpha_LanguageTranslator/
│
├── .streamlit/
│   └── config.toml         # Dark charcoal & champagne theme configuration
├── screenshots/            # Application screenshots
├── app.py                  # Main Streamlit application
├── requirements.txt        # Project dependencies
├── .gitignore              # Git ignore rules
└── README.md               # Project documentation
```

---

## ⚙️ Installation & Virtual Environment Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/pbudhiraja791-max/CodeAlpha_LanguageTranslator.git
   cd CodeAlpha_LanguageTranslator
   ```

2. **Create and activate a virtual environment:**
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

---

## ▶️ How to Run the Application

```bash
streamlit run app.py
```

The application will open in your default browser at `http://localhost:8501`.

---

## 📸 Screenshots

> Add your application screenshots to the `screenshots/` folder and link them below:
> - `screenshots/main_ui.png` — Main LinguaFlow dark-mode workspace
> - `screenshots/translation_tts.png` — Translation output with TTS and sidebar history

---

## 👤 Author

**Parth Budhiraja**  
CodeAlpha AI Internship — Project 1 (January 2027)  
GitHub: [pbudhiraja791-max/CodeAlpha_LanguageTranslator](https://github.com/pbudhiraja791-max/CodeAlpha_LanguageTranslator)
