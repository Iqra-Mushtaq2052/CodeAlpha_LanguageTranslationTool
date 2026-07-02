# AeroTranslate - Language Translation Tool

A sleek, premium desktop language translation application built with **Python** and **CustomTkinter**. AeroTranslate connects to the Google Translate API to deliver high-quality, real-time translations with native voice dictation, speech synthesis (Text-to-Speech), and local history storage.

Developed as a project for **CodeAlpha Internship**.

## Key Features

- **Modern Glassmorphic UI**: Beautiful dark-theme layout with smooth rounded corners, designed using the CustomTkinter GUI framework.
- **Light & Dark Mode**: A header switch allows users to shift dynamically between Dark and Light color themes.
- **High-Quality Translations**: Powered by the Google Translate API for highly accurate multi-language translation.
- **Voice Dictation (Speech-to-Text)**: Speak directly into your microphone to dictate text in your selected source language.
- **Text-to-Speech (Audio Playback)**: Listen to both the source text and translation read aloud in natural voices. Includes a robust PowerShell fallback to ensure offline device playback is always functional.
- **Persistent Translation History**: Automatically saves translation records locally in a JSON database. Click on any previous history item to instantly load it back into the translator.
- **Interactive Controls**: Features character counter limit alerts, quick text clearing, and a rotate-animation language swapping button.

## Repository Name
Please name your GitHub repository:
`CodeAlpha_LanguageTranslationTool`

## Files Included

- `translator.py`: Main Python application file containing the GUI and translation logic.
- `requirements.txt`: Python package requirements.
- `run_translator.bat`: Double-clickable Windows batch launcher for quick setup and launch.
- `.gitignore`: Configures git to ignore temporary folders, local history, and cache.

## Installation & Setup

### Prerequisites
Make sure you have [Python 3.x](https://www.python.org/downloads/) installed and added to your system's PATH.

### 1. Quick Launch (Windows)
Simply double-click the **`run_translator.bat`** file in the project folder. It will check/install all dependencies automatically and launch the app.

### 2. Manual Command Setup
Open a terminal (Command Prompt/PowerShell) in the project directory:

```bash
# Install dependencies
pip install -r requirements.txt

# Start the application
python translator.py
```

*Note: The microphone dictation feature depends on `PyAudio`. If your system lacks compile tools, the application will degrade gracefully by keeping the dictation button disabled while leaving all translation, text-to-speech, and history features fully operational.*

---
Designed for **CodeAlpha Internship Project - Task 1: Language Translation Tool**.
