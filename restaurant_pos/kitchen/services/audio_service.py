import os
from PyQt5.QtMultimedia import QSound

class AudioService:
    def __init__(self):
        # We assume test_audio.wav is in the root directory for now
        self.sound_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "test_audio.wav"))
        
    def play_notification(self):
        if os.path.exists(self.sound_path):
            QSound.play(self.sound_path)
