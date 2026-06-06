import customtkinter as ctk
import sounddevice as sd
import librosa
import numpy as np
import os
import pyttsx3
import threading
import tempfile
import edge_tts
import asyncio
import tempfile
import os
import sounddevice as sd
import soundfile as sf
from obsws_python import ReqClient

SOUND_FOLDER = "sounds"
reverse_audio = False
tts_busy = False
volume = 0.8
speed = 1.0
pitch = 1.0
selected_voice = 0
engine_init = pyttsx3.init()
voices_cache = engine_init.getProperty("voices")

obs = ReqClient(
    host='localhost',
    port=4455,
    password='password'
)


def toggle_reverse():
    global reverse_audio
    reverse_audio = reverse_var.get()
    print("Reverse:", reverse_audio)

def send_video_to_obs():
    video_path = "C:/path/to/video.mp4"
    play_video_in_obs("VideoFeed", video_path)

def stop_tts():
    sd.stop()

def stop_audio():
    sd.stop()

def play_video_in_obs(source_name, video_path):
    obs.set_input_settings(
        name=source_name,
        settings={
            "local_file": video_path
        },
        overlay=True
    )

    obs.trigger_media_input_action(
        name=source_name,
        action="OBS_WEBSOCKET_MEDIA_INPUT_ACTION_RESTART"
    )

def send_video_to_obs():
    video_path = "C:/path/to/video.mp4"
    play_video_in_obs("VideoFeed", video_path)

def play_sound(file):
    path = os.path.join(SOUND_FOLDER, file)

    try:
        y, sr = librosa.load(path, sr=None)

        # Pitch
        y = librosa.effects.pitch_shift(
            y,
            sr=sr,
            n_steps=(pitch - 1) * 12
        )

        # Speed
        y = librosa.effects.time_stretch(
            y,
            rate=speed
        )

        # Volume
        y = y * volume

        # Clamp
        y = np.clip(y, -1.0, 1.0)

        # Reverse
        if reverse_audio:
            y = y[::-1]

        sd.stop()
        sd.play(y, sr)

    except Exception as e:
        print("Audio error:", e)

def speak_text():
    print("Speak button clicked")

    text = tts_entry.get().strip()

    if not text:
        print("No text entered")
        return

    threading.Thread(
        target=tts_worker,
        args=(text,),
        daemon=True
    ).start()

def tts_worker(text):
    global tts_busy

    if tts_busy:
        print("TTS already running")
        return

    tts_busy = True

    try:
        temp_path = os.path.join(tempfile.gettempdir(), "tts.wav")

        async def run():
            tts = edge_tts.Communicate(text, "en-US-AriaNeural")
            await tts.save(temp_path)

        asyncio.run(run())

        data, sr = sf.read(temp_path)

        if reverse_audio:
            data = data[::-1]

        sd.stop()
        sd.play(data, sr)
        sd.wait()

        print("TTS done")

    except Exception as e:
        print("TTS ERROR:", e)

    finally:
        tts_busy = False

# ---------------- CONTROL HELPERS ----------------
def sync_volume(val):
    global volume 
    volume = float(val) / 100.0
    vol_entry.delete(0, "end")
    vol_entry.insert(0, str(int(float(val))))

def sync_speed(val):
    global speed
    speed = float(val) / 100.0
    spd_entry.delete(0, "end")
    spd_entry.insert(0, str(int(float(val))))

def sync_pitch(val):
    global pitch
    pitch = float(val) / 100.0
    pit_entry.delete(0, "end")
    pit_entry.insert(0, str(int(float(val))))

def set_volume_from_entry():
    try:
        val = float(vol_entry.get())
        vol_slider.set(val)
        sync_volume(val)
    except:
        pass

def set_speed_from_entry():
    try:
        val = float(spd_entry.get())
        spd_slider.set(val)
        sync_speed(val)
    except:
        pass

def set_pitch_from_entry():
    try:
        val = float(pit_entry.get())
        pit_slider.set(val)
        sync_pitch(val)
    except:
        pass
def next_voice():
    global selected_voice

    if not voices_cache:
        print("No voices found")
        return

    selected_voice = (selected_voice + 1) % len(voices_cache)

    print("Voice:", voices_cache[selected_voice].name)

ctk.set_appearance_mode("dark")

root = ctk.CTk()
root.title("Griddy-OneBoard")
root.geometry("700x650")
left = ctk.CTkFrame(root)
left.pack(side="left", fill="both", expand=True)

right = ctk.CTkFrame(root, width=220)
right.pack(side="right", fill="y")

# ---------------- UI ----------------
# Title
ctk.CTkLabel(
    left,
    text="griddy-oneboard v4.0.16.8",
    font=("Data Control Unifon", 22),
text_color="lime"
).pack(pady=10)

# ---------------- SCROLLABLE SOUND AREA ----------------
sound_frame = ctk.CTkScrollableFrame(left)
sound_frame.pack(fill="both", expand=True, padx=10, pady=5)

# Make 2 columns
sound_frame.grid_columnconfigure(0, weight=1)
sound_frame.grid_columnconfigure(1, weight=1)

# ---------------- SOUND BUTTONS ----------------
wav_files = sorted(
    [f for f in os.listdir(SOUND_FOLDER) if f.endswith(".wav")]
)

for i, file in enumerate(wav_files):
    name = os.path.splitext(file)[0]

    btn = ctk.CTkButton(
        sound_frame,
        text=name,
        font=("Comic Sans MS", 14),
        corner_radius=18,
        height=40,
        command=lambda f=file: play_sound(f)
    )

    btn.grid(
        row=i // 2,
        column=i % 2,
        padx=5,
        pady=5,
        sticky="ew"
    )

# ---------------- CONTROLS ----------------
def make_control(label, row, slider_cmd, entry_cmd, from_, to, default):
    ctk.CTkLabel(right, text=label).grid(
        row=row,
        column=0,
        sticky="w",
        padx=5
    )

    slider = ctk.CTkSlider(
        right,
        from_=from_,
        to=to,
        command=slider_cmd
    )
    slider.set(default)
    slider.grid(
        row=row + 1,
        column=0,
        padx=5,
        pady=2,
        sticky="we"
    )

    entry = ctk.CTkEntry(right, width=50)
    entry.insert(0, str(default))
    entry.grid(row=row, column=1, padx=5)

    btn = ctk.CTkButton(
        right,
        text="✓",
        width=40,
        command=entry_cmd
    )
    btn.grid(row=row + 1, column=1, padx=5)

    return slider, entry

# Volume
vol_slider, vol_entry = make_control(
    "Volume",
    0,
    sync_volume,
    set_volume_from_entry,
    0,
    100,
    80
)

# Speed
spd_slider, spd_entry = make_control(
    "Speed",
    3,
    sync_speed,
    set_speed_from_entry,
    50,
    200,
    100
)

# Pitch
pit_slider, pit_entry = make_control(
    "Pitch",
    6,
    sync_pitch,
    set_pitch_from_entry,
    50,
    200,
    100
)
reverse_var = ctk.BooleanVar(value=False)

ctk.CTkSwitch(
    right,
    text="Reverse Audio",
    variable=reverse_var,
    command=toggle_reverse
).grid(
    row=14,
    column=0,
    columnspan=2,
    pady=(10, 0)
)

def play_video():
    video_path = video_entry.get().strip()

    if not video_path:
        print("No video path entered")
        return

    if not os.path.exists(video_path):
        print("File not found:", video_path)
        return

    print("Video selected:", video_path)

ctk.CTkLabel(
    right,
    text="---------------------------------------WIP---------------------------------------"
).grid(
    row=15,
    column=0,
    columnspan=2,
    pady=(10, 0)
)

video_entry = ctk.CTkEntry(
    right,
    width=180,
    placeholder_text="Enter Video File Path"
)
video_entry.grid(
    row=17,
    column=0,
    columnspan=2,
    padx=5,
    pady=5,
    sticky="we"
)

ctk.CTkButton(
    right,
    text="Export Video To Webcam",
    command=play_video
).grid(
    row=18,
    column=0,
    columnspan=2,
    padx=5,
    pady=5,
    sticky="we"
)


# ---------------- TTS ----------------

ctk.CTkLabel(
    right,
    text="Text To Speech"
).grid(row=10, column=0, columnspan=2, pady=(10, 0))

tts_entry = ctk.CTkEntry(
    right,
    width=180,
    placeholder_text="Enter text..."
)
tts_entry.grid(
    row=11,
    column=0,
    columnspan=2,
    padx=5,
    pady=5,
    sticky="we"
)

ctk.CTkButton(
    right,
    text="Speak",
    command=speak_text
).grid(
    row=12,
    column=0,
    padx=5,
    pady=5,
    sticky="we"
)

ctk.CTkButton(
    right,
    text="Stop TTS",
    command=stop_tts
).grid(
    row=12,
    column=1,
    padx=5,
    pady=5,
    sticky="we"
)
ctk.CTkButton(
    right,
    text="Change Voice",
    command=next_voice
).grid(
    row=13,
    column=0,
    columnspan=2,
    padx=5,
    pady=5,
    sticky="we"
)
# STOP BUTTON
ctk.CTkButton(
    right,
    text="STOP",
    font=("Comic Sans MS", 14, "bold"),
    corner_radius=18,
    fg_color="red",
    hover_color="darkred",
    command=stop_audio
).grid(
    row=9,
    column=0,
    columnspan=2,
    pady=20,
    sticky="we"
)

root.mainloop()

