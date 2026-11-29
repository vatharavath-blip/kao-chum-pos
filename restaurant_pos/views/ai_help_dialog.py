from PyQt5.QtWidgets import QDialog, QVBoxLayout, QInputDialog, QLineEdit, QMessageBox
from PyQt5.QtWebEngineWidgets import QWebEngineView
from PyQt5.QtWebChannel import QWebChannel
from PyQt5.QtCore import Qt, QUrl, QObject, pyqtSlot, QThread, pyqtSignal
import sounddevice as sd
import numpy as np
import scipy.io.wavfile as wav
import speech_recognition as sr
import pyttsx3
import os
import sys
import tempfile
import json
from google import genai

from restaurant_pos.models.setting import Setting

class TTSThread(QThread):
    finished_speaking = pyqtSignal()
    
    def __init__(self, text, parent=None):
        super().__init__(parent)
        self.text = text
        
    def run(self):
        try:
            engine = pyttsx3.init()
            engine.setProperty('rate', 150)
            engine.say(self.text)
            engine.runAndWait()
        except Exception as e:
            print("TTS Error:", e)
        finally:
            self.finished_speaking.emit()

class VoiceRecordThread(QThread):
    recording_finished = pyqtSignal(str)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self._is_recording = True
        self.fs = 44100
        self.recorded_data = []

    def run(self):
        try:
            with sd.InputStream(samplerate=self.fs, channels=1, dtype='int16') as stream:
                while self._is_recording:
                    data, overflowed = stream.read(self.fs)
                    self.recorded_data.append(data)
            
            if not self.recorded_data:
                self.error_occurred.emit("No audio recorded.")
                return

            recording = np.concatenate(self.recorded_data, axis=0)
            wav_path = os.path.join(tempfile.gettempdir(), "temp_voice.wav")
            wav.write(wav_path, self.fs, recording)

            r = sr.Recognizer()
            with sr.AudioFile(wav_path) as source:
                audio = r.record(source)
            
            text = r.recognize_google(audio)
            self.recording_finished.emit(text)

        except sr.UnknownValueError:
            self.error_occurred.emit("Could not understand audio")
        except sr.RequestError as e:
            self.error_occurred.emit(f"Could not request results; {e}")
        except Exception as e:
            self.error_occurred.emit(str(e))
        finally:
            temp_wav = os.path.join(tempfile.gettempdir(), "temp_voice.wav")
            if os.path.exists(temp_wav):
                try:
                    os.remove(temp_wav)
                except:
                    pass

    def stop_recording(self):
        self._is_recording = False

class GeminiThread(QThread):
    response_ready = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, api_key, prompt, parent=None):
        super().__init__(parent)
        self.api_key = api_key
        self.prompt = prompt

    def run(self):
        try:
            client = genai.Client(api_key=self.api_key)
            system_prompt = "You are a helpful assistant for the ផ្ទះគោជុំ BBQ restaurant POS system. Answer concisely in Khmer or English based on the user prompt."
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=[system_prompt, self.prompt],
            )
            self.response_ready.emit(response.text)
        except Exception as e:
            self.error_occurred.emit(str(e))

class WebBridge(QObject):
    def __init__(self, dialog):
        super().__init__()
        self.dialog = dialog
        
    @pyqtSlot(str)
    def send_message(self, text):
        self.dialog.handle_message(text)
        
    @pyqtSlot()
    def start_recording(self):
        self.dialog.start_recording()
        
    @pyqtSlot()
    def stop_recording(self):
        self.dialog.stop_recording()
        
    @pyqtSlot()
    def stop_generation(self):
        self.dialog.stop_generation()

class AIHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ra AI Assistant")
        self.setMinimumSize(850, 750)
        
        # Layout
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        
        # Web View
        self.web_view = QWebEngineView(self)
        self.channel = QWebChannel()
        
        # Bridge
        self.bridge = WebBridge(self)
        self.channel.registerObject('pyBridge', self.bridge)
        self.web_view.page().setWebChannel(self.channel)
        
        # Load HTML
        if getattr(sys, 'frozen', False):
            ui_path = os.path.join(sys._MEIPASS, 'ai_assistant_web_ui', 'index.html')
        else:
            ui_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'ai_assistant_web_ui', 'index.html'))
        self.web_view.setUrl(QUrl.fromLocalFile(ui_path))
        
        self.layout.addWidget(self.web_view)

    def run_js(self, script):
        self.web_view.page().runJavaScript(script)

    def handle_message(self, text):
        api_key = Setting.get("gemini_api_key", "").strip()
        if not api_key:
            api_key, ok = QInputDialog.getText(
                self, "Gemini API Key Required", 
                "សូមបញ្ចូល Gemini API Key របស់អ្នក (Please enter your Gemini API Key):",
                QLineEdit.Normal, ""
            )
            if ok and api_key.strip():
                Setting.set("gemini_api_key", api_key.strip())
            else:
                self.run_js("window.addSystemMessage('API Key is required to chat.', true);")
                return
            
        self.run_js("window.setAiThinking();")
        
        self.thread = GeminiThread(api_key, text, self)
        self.thread.response_ready.connect(self.on_response)
        self.thread.error_occurred.connect(self.on_error)
        self.thread.start()

    def on_response(self, text):
        js_text = json.dumps(text)
        self.run_js(f"window.startTypingResponse({js_text}, true);")
        
        self.tts_thread = TTSThread(text, self)
        self.tts_thread.start()

    def on_error(self, error):
        js_err = json.dumps(str(error))
        self.run_js(f"window.addSystemMessage({js_err}, true);")

    def start_recording(self):
        self.record_thread = VoiceRecordThread(self)
        self.record_thread.recording_finished.connect(self.on_recording_finished)
        self.record_thread.error_occurred.connect(self.on_recording_error)
        self.record_thread.start()

    def stop_recording(self):
        if hasattr(self, 'record_thread') and self.record_thread:
            self.record_thread.stop_recording()

    def on_recording_finished(self, text):
        js_text = json.dumps(text)
        self.run_js(f"window.setVoiceInputText({js_text});")
        self.run_js("window.stopRecordingUI();")

    def on_recording_error(self, error):
        js_err = json.dumps(str(error))
        self.run_js(f"window.addSystemMessage({js_err}, true);")
        self.run_js("window.stopRecordingUI();")

    def stop_generation(self):
        if hasattr(self, 'tts_thread') and self.tts_thread.isRunning():
            self.tts_thread.terminate()
            
        if hasattr(self, 'thread') and self.thread.isRunning():
            self.thread.terminate()
