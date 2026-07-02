import os
import json
import threading
import urllib.parse
import subprocess
import customtkinter as ctk
import requests
import pygame

# Try to import optional packages with graceful degradation
try:
    import speech_recognition as sr
    HAS_SR = True
except ImportError:
    HAS_SR = False

try:
    import pyperclip
    HAS_CLIPBOARD = True
except ImportError:
    HAS_CLIPBOARD = False

from gtts import gTTS

# Configure application themes and appearance
ctk.set_appearance_mode("Dark")  # Modes: "System", "Light", "Dark"
ctk.set_default_color_theme("blue")  # Themes: "blue", "green", "dark-blue"

LANGUAGES = {
    "Auto Detect": "autodetect",
    "English": "en",
    "Urdu (اردو)": "ur",
    "Spanish (Español)": "es",
    "French (Français)": "fr",
    "Arabic (العربية)": "ar",
    "Hindi (हिन्दी)": "hi",
    "Chinese (中文)": "zh",
    "German (Deutsch)": "de",
    "Italian (Italiano)": "it",
    "Japanese (日本語)": "ja",
    "Russian (Русский)": "ru",
    "Turkish (Türkçe)": "tr",
    "Portuguese (Português)": "pt"
}

# Target language list (excludes Auto Detect)
TARGET_LANGUAGES = {k: v for k, v in LANGUAGES.items() if k != "Auto Detect"}

class TranslatorApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window settings
        self.title("AeroTranslate - Premium Desktop GUI")
        self.geometry("1000x700")
        self.minsize(850, 600)
        
        # Application state
        self.history_file = "translation_history.json"
        self.history = self.load_history()
        self.is_recording = False
        
        # Set Grid Layout for main window
        self.grid_rowconfigure(0, weight=0)  # Header
        self.grid_rowconfigure(1, weight=3)  # Translator main workspace
        self.grid_rowconfigure(2, weight=0)  # Toast notification bar
        self.grid_rowconfigure(3, weight=2)  # History panel
        self.grid_columnconfigure(0, weight=1)

        # Style colors
        self.color_primary = "#8b5cf6"       # Violet accent
        self.color_primary_hover = "#7c3aed" # Dark violet
        self.color_secondary = "#3b82f6"     # Blue accent
        self.color_secondary_hover = "#2563eb" # Dark blue
        self.color_dark_bg = "#110e2e"       # Frame background
        
        self.setup_header()
        self.setup_workspace()
        self.setup_toast_bar()
        self.setup_history_panel()
        
        # Load theme preference
        self.load_theme_preference()
        
        # Trigger initial history render
        self.render_history()

    # --- UI Setup Methods ---
    
    def setup_header(self):
        # Header Frame
        header_frame = ctk.CTkFrame(self, fg_color="transparent", height=70)
        header_frame.grid(row=0, column=0, sticky="ew", padx=25, pady=(15, 5))
        header_frame.grid_columnconfigure(0, weight=1)
        header_frame.grid_columnconfigure(1, weight=0)

        # Logo and Title Layout
        logo_title_frame = ctk.CTkFrame(header_frame, fg_color="transparent")
        logo_title_frame.grid(row=0, column=0, sticky="w")
        
        title_label = ctk.CTkLabel(
            logo_title_frame, 
            text="AeroTranslate", 
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=26, weight="bold"),
            text_color=self.color_primary
        )
        title_label.grid(row=0, column=0, sticky="w")
        
        tagline_label = ctk.CTkLabel(
            logo_title_frame, 
            text="Premium Desktop Translation Tool", 
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12),
            text_color="gray"
        )
        tagline_label.grid(row=1, column=0, sticky="w")

        # Theme Switch Button
        self.theme_switch = ctk.CTkSwitch(
            header_frame, 
            text="Dark Mode", 
            command=self.toggle_theme,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12, weight="bold")
        )
        self.theme_switch.select() # Default selected for Dark mode
        self.theme_switch.grid(row=0, column=1, sticky="e", padx=10)

    def setup_workspace(self):
        # Workspace Frame (Holding Left Panel, Center Controls, Right Panel)
        workspace = ctk.CTkFrame(self, fg_color="transparent")
        workspace.grid(row=1, column=0, sticky="nsew", padx=20, pady=10)
        
        workspace.grid_columnconfigure(0, weight=5)   # Left
        workspace.grid_columnconfigure(1, weight=0)   # Center Controls
        workspace.grid_columnconfigure(2, weight=5)   # Right
        workspace.grid_rowconfigure(0, weight=1)

        # 1. Source Panel (Left)
        source_panel = ctk.CTkFrame(workspace, corner_radius=18, border_width=1, border_color="#3e3b5e")
        source_panel.grid(row=0, column=0, sticky="nsew", padx=5, pady=5)
        source_panel.grid_rowconfigure(0, weight=0) # Selector
        source_panel.grid_rowconfigure(1, weight=1) # Input field
        source_panel.grid_rowconfigure(2, weight=0) # Tools footer
        source_panel.grid_columnconfigure(0, weight=1)

        # Header controls of Left Panel
        src_header = ctk.CTkFrame(source_panel, fg_color="transparent")
        src_header.grid(row=0, column=0, sticky="ew", padx=15, pady=12)
        
        self.source_lang_combo = ctk.CTkComboBox(
            src_header, 
            values=list(LANGUAGES.keys()),
            width=180,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=13, weight="bold"),
            dropdown_font=ctk.CTkFont(family="Plus Jakarta Sans", size=12)
        )
        self.source_lang_combo.set("English")
        self.source_lang_combo.pack(side="left")

        clear_btn = ctk.CTkButton(
            src_header, 
            text="✕ Clear", 
            width=70, 
            fg_color="transparent", 
            text_color="gray", 
            hover_color="#2b2940",
            command=self.clear_input,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12)
        )
        clear_btn.pack(side="right")

        # Text input area
        self.source_text = ctk.CTkTextbox(
            source_panel, 
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=14),
            fg_color="black" if ctk.get_appearance_mode() == "Dark" else "white",
            wrap="word",
            corner_radius=10
        )
        self.source_text.grid(row=1, column=0, sticky="nsew", padx=15, pady=5)
        self.source_text.bind("<KeyRelease>", self.on_text_change)

        # Footer controls of Left Panel
        src_footer = ctk.CTkFrame(source_panel, fg_color="transparent")
        src_footer.grid(row=2, column=0, sticky="ew", padx=15, pady=12)

        self.voice_btn = ctk.CTkButton(
            src_footer, 
            text="🎤 Voice Dictation", 
            width=130, 
            fg_color=self.color_secondary, 
            hover_color=self.color_secondary_hover,
            command=self.toggle_voice_input,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12, weight="bold")
        )
        self.voice_btn.pack(side="left", padx=(0, 10))

        self.speak_src_btn = ctk.CTkButton(
            src_footer, 
            text="🔊 Listen", 
            width=80, 
            fg_color="transparent", 
            text_color=self.color_primary,
            border_color=self.color_primary,
            border_width=1,
            hover_color="#231e36",
            command=lambda: self.speak_textbox(self.source_text, self.source_lang_combo.get(), is_source=True),
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12)
        )
        self.speak_src_btn.pack(side="left")

        self.char_count_label = ctk.CTkLabel(
            src_footer, 
            text="0 / 5000", 
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=11),
            text_color="gray"
        )
        self.char_count_label.pack(side="right")

        # 2. Central Action Buttons
        center_controls = ctk.CTkFrame(workspace, fg_color="transparent")
        center_controls.grid(row=0, column=1, sticky="ns", padx=10)
        center_controls.grid_rowconfigure(0, weight=1)
        center_controls.grid_rowconfigure(1, weight=0) # Swap Button
        center_controls.grid_rowconfigure(2, weight=0) # Translate Button
        center_controls.grid_rowconfigure(3, weight=1)

        self.swap_btn = ctk.CTkButton(
            center_controls,
            text="⇆",
            width=42,
            height=42,
            corner_radius=21,
            fg_color="#2b2940",
            hover_color="#3b3759",
            text_color=self.color_primary,
            font=ctk.CTkFont(size=20, weight="bold"),
            command=self.swap_languages
        )
        self.swap_btn.grid(row=1, column=0, pady=10)

        self.translate_btn = ctk.CTkButton(
            center_controls, 
            text="Translate\n➔", 
            width=90, 
            height=70, 
            corner_radius=14,
            fg_color=self.color_primary, 
            hover_color=self.color_primary_hover,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=13, weight="bold"),
            command=self.translate_action
        )
        self.translate_btn.grid(row=2, column=0, pady=10)

        # 3. Target Panel (Right)
        target_panel = ctk.CTkFrame(workspace, corner_radius=18, border_width=1, border_color="#3e3b5e")
        target_panel.grid(row=0, column=2, sticky="nsew", padx=5, pady=5)
        target_panel.grid_rowconfigure(0, weight=0) # Selector
        target_panel.grid_rowconfigure(1, weight=1) # Output field
        target_panel.grid_rowconfigure(2, weight=0) # Tools footer
        target_panel.grid_columnconfigure(0, weight=1)

        # Header controls of Right Panel
        tgt_header = ctk.CTkFrame(target_panel, fg_color="transparent")
        tgt_header.grid(row=0, column=0, sticky="ew", padx=15, pady=12)
        
        self.target_lang_combo = ctk.CTkComboBox(
            tgt_header, 
            values=list(TARGET_LANGUAGES.keys()),
            width=180,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=13, weight="bold"),
            dropdown_font=ctk.CTkFont(family="Plus Jakarta Sans", size=12)
        )
        self.target_lang_combo.set("Urdu (اردو)")
        self.target_lang_combo.pack(side="left")

        # Text output area
        self.target_text = ctk.CTkTextbox(
            target_panel, 
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=14),
            fg_color="black" if ctk.get_appearance_mode() == "Dark" else "white",
            wrap="word",
            corner_radius=10
        )
        self.target_text.grid(row=1, column=0, sticky="nsew", padx=15, pady=5)
        self.target_text.configure(state="disabled") # Read-only initially

        # Footer controls of Right Panel
        tgt_footer = ctk.CTkFrame(target_panel, fg_color="transparent")
        tgt_footer.grid(row=2, column=0, sticky="ew", padx=15, pady=12)

        self.copy_btn = ctk.CTkButton(
            tgt_footer, 
            text="📋 Copy Translation", 
            width=140, 
            fg_color="transparent", 
            text_color=self.color_secondary,
            border_color=self.color_secondary,
            border_width=1,
            hover_color="#18263d",
            command=self.copy_translation,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12, weight="bold")
        )
        self.copy_btn.pack(side="left", padx=(0, 10))

        self.speak_tgt_btn = ctk.CTkButton(
            tgt_footer, 
            text="🔊 Listen", 
            width=80, 
            fg_color="transparent", 
            text_color=self.color_primary,
            border_color=self.color_primary,
            border_width=1,
            hover_color="#231e36",
            command=lambda: self.speak_textbox(self.target_text, self.target_lang_combo.get(), is_source=False),
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12)
        )
        self.speak_tgt_btn.pack(side="left")

    def setup_toast_bar(self):
        # Hidden-by-default status notification label
        self.toast_label = ctk.CTkLabel(
            self, 
            text="", 
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12, weight="bold"),
            text_color="white",
            fg_color="#1e1b4b",
            height=30,
            corner_radius=8
        )
        # We don't grid it initially. We'll show/hide dynamically

    def setup_history_panel(self):
        # History Container Frame
        self.history_container = ctk.CTkFrame(self, corner_radius=18, border_width=1, border_color="#2b2940")
        self.history_container.grid(row=3, column=0, sticky="nsew", padx=25, pady=(5, 20))
        
        self.history_container.grid_rowconfigure(0, weight=0) # Title header
        self.history_container.grid_rowconfigure(1, weight=1) # Scrollable area
        self.history_container.grid_columnconfigure(0, weight=1)

        # Header Title
        hist_header = ctk.CTkFrame(self.history_container, fg_color="transparent")
        hist_header.grid(row=0, column=0, sticky="ew", padx=15, pady=8)
        
        hist_title = ctk.CTkLabel(
            hist_header, 
            text="📝 Translation History", 
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=14, weight="bold")
        )
        hist_title.pack(side="left")

        clear_hist_btn = ctk.CTkButton(
            hist_header, 
            text="Clear History", 
            width=90, 
            fg_color="transparent", 
            text_color="#ef4444",
            hover_color="#3d141b",
            command=self.clear_history,
            font=ctk.CTkFont(family="Plus Jakarta Sans", size=12, weight="bold")
        )
        clear_hist_btn.pack(side="right")

        # Scrollable area
        self.history_scroll = ctk.CTkScrollableFrame(
            self.history_container, 
            fg_color="transparent"
        )
        self.history_scroll.grid(row=1, column=0, sticky="nsew", padx=10, pady=5)
        self.history_scroll.grid_columnconfigure(0, weight=1)

    # --- Core Mechanics & Events ---
    
    def show_toast(self, message, duration=2500):
        # Update text, display toast, and set timer to hide
        self.toast_label.configure(text=f"  {message}  ")
        self.toast_label.grid(row=2, column=0, pady=5)
        
        # Reset any active timer to clear toast
        if hasattr(self, "toast_timer"):
            self.after_cancel(self.toast_timer)
            
        self.toast_timer = self.after(duration, self.hide_toast)

    def hide_toast(self):
        self.toast_label.grid_forget()

    def on_text_change(self, event=None):
        text = self.source_text.get("1.0", "end-1c")
        length = len(text)
        self.char_count_label.configure(text=f"{length} / 5000")
        
        if length > 4800:
            self.char_count_label.configure(text_color="#ef4444")
        else:
            self.char_count_label.configure(text_color="gray")

    def clear_input(self):
        self.source_text.delete("1.0", "end")
        self.target_text.configure(state="normal")
        self.target_text.delete("1.0", "end")
        self.target_text.configure(state="disabled")
        self.on_text_change()
        self.show_toast("Cleared")

    def swap_languages(self):
        src_lang = self.source_lang_combo.get()
        tgt_lang = self.target_lang_combo.get()
        
        # Auto detect can't be set as target. Fall back if needed.
        if src_lang == "Auto Detect":
            self.source_lang_combo.set(tgt_lang)
            self.target_lang_combo.set("English")
        else:
            self.source_lang_combo.set(tgt_lang)
            self.target_lang_combo.set(src_lang)

        # Swap texts
        src_val = self.source_text.get("1.0", "end-1c")
        tgt_val = self.target_text.get("1.0", "end-1c")
        
        self.source_text.delete("1.0", "end")
        self.source_text.insert("1.0", tgt_val)
        
        self.target_text.configure(state="normal")
        self.target_text.delete("1.0", "end")
        self.target_text.insert("1.0", src_val)
        self.target_text.configure(state="disabled")
        
        self.on_text_change()
        self.show_toast("Languages swapped")

    def copy_translation(self):
        text = self.target_text.get("1.0", "end-1c").strip()
        if not text:
            self.show_toast("Nothing to copy")
            return
            
        if HAS_CLIPBOARD:
            pyperclip.copy(text)
            self.show_toast("Copied to clipboard!")
        else:
            # Fallback if pyperclip is missing
            self.clipboard_clear()
            self.clipboard_append(text)
            self.show_toast("Copied (system fallback)")

    # --- API Translation Integration ---
    
    def translate_action(self):
        text = self.source_text.get("1.0", "end-1c").strip()
        if not text:
            self.show_toast("Please enter text to translate")
            return
            
        src_name = self.source_lang_combo.get()
        tgt_name = self.target_lang_combo.get()
        
        src_code = LANGUAGES[src_name]
        tgt_code = TARGET_LANGUAGES[tgt_name]
        
        self.translate_btn.configure(state="disabled", text="Translating...")
        
        # Fetch in background thread to prevent GUI lockup
        def _run():
            try:
                # Map codes to Google Translate codes
                google_codes = {
                    "autodetect": "auto",
                    "zh": "zh-CN"
                }
                src_google = google_codes.get(src_code, src_code)
                tgt_google = google_codes.get(tgt_code, tgt_code)
                
                encoded_text = urllib.parse.quote(text)
                url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl={src_google}&tl={tgt_google}&dt=t&q={encoded_text}"
                
                response = requests.get(url, timeout=10)
                if response.status_code == 200:
                    data = response.json()
                    translated = ""
                    for sentence in data[0]:
                        if sentence[0]:
                            translated += sentence[0]
                    
                    # Update target text
                    self.set_target_text(translated)
                    
                    # Log translation to history database
                    self.add_history_item(text, translated, src_name, tgt_name)
                    self.show_toast("Translation successful!")
                else:
                    self.set_target_text("Error: Translation server returned an error.")
                    self.show_toast("Server Error")
            except requests.exceptions.RequestException:
                self.set_target_text("Network Error: Please check your internet connection and try again.")
                self.show_toast("Connection Failed")
            except Exception as e:
                self.set_target_text(f"Error: {str(e)}")
                self.show_toast("Error Occurred")
            finally:
                self.translate_btn.configure(state="normal", text="Translate\n➔")
                
        threading.Thread(target=_run, daemon=True).start()

    def set_target_text(self, text):
        self.target_text.configure(state="normal")
        self.target_text.delete("1.0", "end")
        self.target_text.insert("1.0", text)
        self.target_text.configure(state="disabled")

    # --- Speech Recognition (Voice Typing) ---
    
    def toggle_voice_input(self):
        if not HAS_SR:
            self.show_toast("Voice recognition packages missing (run: pip install SpeechRecognition PyAudio)")
            return
            
        if self.is_recording:
            # Signal listener to stop
            self.is_recording = False
        else:
            self.is_recording = True
            self.voice_btn.configure(text="🔴 Stop Dictation", fg_color="#ef4444", hover_color="#dc2626")
            self.show_toast("Microphone listening... Speak now.")
            
            src_lang = self.source_lang_combo.get()
            lang_code = LANGUAGES[src_lang]
            
            # Map selected language to Google speech recognition codes
            locales = {
                'en': 'en-US',
                'ur': 'ur-PK',
                'es': 'es-ES',
                'fr': 'fr-FR',
                'ar': 'ar-AE',
                'hi': 'hi-IN',
                'de': 'de-DE',
                'it': 'it-IT',
                'ja': 'ja-JP',
                'ru': 'ru-RU',
                'tr': 'tr-TR',
                'pt': 'pt-PT',
                'autodetect': 'en-US'
            }
            locale = locales.get(lang_code, 'en-US')
            
            # Start background capture
            threading.Thread(target=self.voice_capture_thread, args=(locale,), daemon=True).start()

    def voice_capture_thread(self, locale):
        try:
            r = sr.Recognizer()
            with sr.Microphone() as source:
                r.adjust_for_ambient_noise(source, duration=0.8)
                # Listen while voice state is active
                audio = r.listen(source, timeout=6, phrase_time_limit=10)
                
            if not self.is_recording:
                return # Aborted
                
            self.voice_btn.configure(text="Processing...", fg_color="orange")
            text = r.recognize_google(audio, language=locale)
            
            # Update GUI securely in main thread
            self.after(0, lambda: self.insert_voice_text(text))
        except sr.UnknownValueError:
            self.after(0, lambda: self.show_toast("Speech not recognized"))
        except sr.RequestError as e:
            self.after(0, lambda: self.show_toast("Speech API request failed"))
        except Exception as e:
            self.after(0, lambda: self.show_toast("Speech hardware error"))
        finally:
            self.after(0, self.reset_voice_button)

    def insert_voice_text(self, text):
        existing_val = self.source_text.get("1.0", "end-1c").strip()
        spacing = " " if existing_val else ""
        self.source_text.insert("insert", spacing + text)
        self.on_text_change()
        self.translate_action()

    def reset_voice_button(self):
        self.is_recording = False
        self.voice_btn.configure(text="🎤 Voice Dictation", fg_color=self.color_secondary, hover_color=self.color_secondary_hover)

    # --- Speech Synthesis (Text-to-Speech) ---
    
    def speak_textbox(self, textbox, lang_name, is_source):
        text = textbox.get("1.0", "end-1c").strip()
        if not text:
            self.show_toast("Nothing to speak")
            return
            
        lang_code = LANGUAGES[lang_name] if is_source else TARGET_LANGUAGES[lang_name]
        if lang_code == "autodetect":
            lang_code = "en" # Fallback detection to English
            
        self.show_toast("Loading speech...")
        
        # Audio generation in background thread to avoid freezing UI
        def _speak():
            import time
            temp_path = None
            try:
                temp_dir = "temp"
                if not os.path.exists(temp_dir):
                    os.makedirs(temp_dir)
                temp_path = os.path.join(temp_dir, "tts_play.mp3")

                # Generate TTS
                tts = gTTS(text=text, lang=lang_code, slow=False)
                tts.save(temp_path)
                
                # Attempt to play with Pygame
                try:
                    # Stop existing music playing
                    try:
                        pygame.mixer.music.stop()
                        pygame.mixer.music.unload()
                    except:
                        pass
                    
                    pygame.mixer.init()
                    pygame.mixer.music.load(temp_path)
                    pygame.mixer.music.play()
                    
                    # Wait until audio finishes playing
                    while pygame.mixer.music.get_busy():
                        pygame.time.Clock().tick(10)
                    
                    pygame.mixer.music.unload()
                    pygame.mixer.quit()
                    
                except Exception as pygame_err:
                    print("Pygame mixer audio failed. Trying fallback native player...")
                    # Fallback method: Windows PowerShell MediaPlayer (works on all Windows machines)
                    abs_path = os.path.abspath(temp_path).replace("'", "''")
                    ps_cmd = f"""
                    Add-Type -AssemblyName PresentationCore
                    $player = New-Object System.Windows.Media.MediaPlayer
                    $player.Open('{abs_path}')
                    $player.Play()
                    Start-Sleep -Milliseconds 250
                    $elapsed = 0
                    while ($player.Position -lt $player.NaturalDuration.TimeSpan -and $elapsed -lt 15000) {{
                        Start-Sleep -Milliseconds 100
                        $elapsed += 100
                    }}
                    $player.Close()
                    """
                    
                    startupinfo = None
                    if os.name == 'nt':
                        startupinfo = subprocess.STARTUPINFO()
                        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                        startupinfo.wShowWindow = 0 # SW_HIDE
                        
                    subprocess.run(
                        ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps_cmd], 
                        startupinfo=startupinfo,
                        capture_output=True
                    )
                    
            except Exception as e:
                print("TTS Playback Error:", e)
                self.after(0, lambda: self.show_toast("Audio playback failed"))
            finally:
                # Remove file safely
                if temp_path and os.path.exists(temp_path):
                    time.sleep(0.3)
                    try:
                        os.remove(temp_path)
                    except:
                        pass
                
        threading.Thread(target=_speak, daemon=True).start()

    # --- History Storing (JSON) ---
    
    def load_history(self):
        if os.path.exists(self.history_file):
            try:
                with open(self.history_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                return []
        return []

    def save_history(self):
        try:
            with open(self.history_file, 'w', encoding='utf-8') as f:
                json.dump(self.history, f, ensure_ascii=False, indent=4)
        except Exception as e:
            print("Failed to save history:", e)

    def add_history_item(self, source, target, src_lang, tgt_lang):
        # Prevent consecutive duplication of identical translations
        if self.history and self.history[0]["source"] == source and self.history[0]["src_lang"] == src_lang and self.history[0]["tgt_lang"] == tgt_lang:
            return
            
        item = {
            "id": len(self.history),
            "source": source,
            "target": target,
            "src_lang": src_lang,
            "tgt_lang": tgt_lang
        }
        
        self.history.insert(0, item)
        # Keep maximum 15 items
        if len(self.history) > 15:
            self.history.pop()
            
        self.save_history()
        self.after(0, self.render_history)

    def delete_history_item(self, item_id):
        self.history = [item for item in self.history if item["id"] != item_id]
        self.save_history()
        self.render_history()
        self.show_toast("Item deleted")

    def clear_history(self):
        self.history = []
        self.save_history()
        self.render_history()
        self.show_toast("History cleared")

    def render_history(self):
        # Clear current scroll frame children
        for widget in self.history_scroll.winfo_children():
            widget.destroy()

        if not self.history:
            no_hist_lbl = ctk.CTkLabel(
                self.history_scroll, 
                text="No recent translations yet", 
                font=ctk.CTkFont(family="Plus Jakarta Sans", size=12),
                text_color="gray"
            )
            no_hist_lbl.pack(pady=30)
            return

        for index, item in enumerate(self.history):
            item_frame = ctk.CTkFrame(
                self.history_scroll, 
                corner_radius=10, 
                border_width=1, 
                border_color="#2b2940",
                fg_color="#181530" if ctk.get_appearance_mode() == "Dark" else "#f3f4f6"
            )
            item_frame.pack(fill="x", pady=5, padx=5)
            
            # Make the entire row clickable to reload
            item_frame.bind("<Button-1>", lambda event, i=item: self.load_history_item(i))

            # Header inside history row showing language conversion
            lang_label = ctk.CTkLabel(
                item_frame, 
                text=f"{item['src_lang']} ➔ {item['tgt_lang']}",
                font=ctk.CTkFont(family="Plus Jakarta Sans", size=10, weight="bold"),
                text_color=self.color_primary
            )
            lang_label.pack(anchor="w", padx=12, pady=(8, 2))
            lang_label.bind("<Button-1>", lambda event, i=item: self.load_history_item(i))

            # Text content inside history row (Source & Target text summary)
            text_container = ctk.CTkFrame(item_frame, fg_color="transparent")
            text_container.pack(fill="x", padx=12, pady=(0, 8))
            text_container.bind("<Button-1>", lambda event, i=item: self.load_history_item(i))
            
            text_container.columnconfigure(0, weight=1)
            text_container.columnconfigure(1, weight=1)

            src_txt_short = item["source"][:60] + ("..." if len(item["source"]) > 60 else "")
            tgt_txt_short = item["target"][:60] + ("..." if len(item["target"]) > 60 else "")

            src_lbl = ctk.CTkLabel(
                text_container, 
                text=src_txt_short, 
                anchor="w", 
                font=ctk.CTkFont(family="Plus Jakarta Sans", size=12),
                text_color="white" if ctk.get_appearance_mode() == "Dark" else "black"
            )
            src_lbl.grid(row=0, column=0, sticky="ew")
            src_lbl.bind("<Button-1>", lambda event, i=item: self.load_history_item(i))

            tgt_lbl = ctk.CTkLabel(
                text_container, 
                text=tgt_txt_short, 
                anchor="w", 
                font=ctk.CTkFont(family="Plus Jakarta Sans", size=12),
                text_color="gray"
            )
            tgt_lbl.grid(row=0, column=1, sticky="ew", padx=(15, 0))
            tgt_lbl.bind("<Button-1>", lambda event, i=item: self.load_history_item(i))

            # Delete button on the right
            del_btn = ctk.CTkButton(
                item_frame, 
                text="✕", 
                width=24, 
                height=24, 
                corner_radius=6,
                fg_color="transparent", 
                text_color="#ef4444", 
                hover_color="#3d141b",
                command=lambda id=item["id"]: self.delete_history_item(id),
                font=ctk.CTkFont(size=10, weight="bold")
            )
            del_btn.place(relx=1.0, rely=0.5, anchor="e", x=-15, y=0)

    def load_history_item(self, item):
        self.source_lang_combo.set(item["src_lang"])
        self.target_lang_combo.set(item["tgt_lang"])
        
        self.source_text.delete("1.0", "end")
        self.source_text.insert("1.0", item["source"])
        
        self.set_target_text(item["target"])
        self.on_text_change()
        self.show_toast("Translation loaded")

    # --- Theme Control ---
    
    def toggle_theme(self):
        if self.theme_switch.get() == 1:
            ctk.set_appearance_mode("Dark")
            self.save_theme_preference("Dark")
            # Recolor boxes
            self.source_text.configure(fg_color="black")
            self.target_text.configure(fg_color="black")
        else:
            ctk.set_appearance_mode("Light")
            self.save_theme_preference("Light")
            # Recolor boxes
            self.source_text.configure(fg_color="white")
            self.target_text.configure(fg_color="white")
            
        self.render_history()

    def save_theme_preference(self, theme):
        try:
            with open("theme_preference.txt", "w") as f:
                f.write(theme)
        except:
            pass

    def load_theme_preference(self):
        if os.path.exists("theme_preference.txt"):
            try:
                with open("theme_preference.txt", "r") as f:
                    theme = f.read().strip()
                if theme in ["Dark", "Light"]:
                    ctk.set_appearance_mode(theme)
                    if theme == "Dark":
                        self.theme_switch.select()
                    else:
                        self.theme_switch.deselect()
            except:
                pass

if __name__ == "__main__":
    app = TranslatorApp()
    app.mainloop()
