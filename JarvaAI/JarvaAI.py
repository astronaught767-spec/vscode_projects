# =========================================================
# JARVA AI - COMPLETE PERSONAL ASSISTANT
# PART 1 OF 3
# =========================================================

from pathlib import Path
from collections import deque
from datetime import datetime
from urllib.parse import quote_plus

import logging
import platform
import queue
import threading
import time
import webbrowser

import cv2
import mediapipe as mp
import numpy as np
import pyttsx3
import sounddevice as sd
import speech_recognition as sr

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# =========================================================
# 1. SETTINGS
# =========================================================

APP_NAME = "JARVA AI"

BASE_DIR = Path(__file__).resolve().parent

MODEL_PATH = BASE_DIR / "assests" / "hand_landmarker.task"

LOG_PATH = BASE_DIR / "jarwa_errors.log"

CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

VOICE_RECORD_SECONDS = 3.5
VOICE_SAMPLE_RATE = 16000


# =========================================================
# 2. LOGGING
# =========================================================

logging.basicConfig(
    filename=LOG_PATH,
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# =========================================================
# 3. GLOBAL VARIABLES
# =========================================================

running = threading.Event()
running.set()

listening = threading.Event()

speech_queue = queue.Queue()

command_history = deque(maxlen=15)

start_time = time.time()

face_detection_enabled = True
landmarks_enabled = True
help_visible = False

last_gesture = "NONE"
last_gesture_time = 0

last_voice_command = "None"

camera = None
detector = None

status_message = "SYSTEM READY"


# =========================================================
# 4. SPEECH ENGINE
# =========================================================

import queue
import threading
import ctypes
import pyttsx3
import logging

# Create the speech queue
speech_queue = queue.Queue()


# Speech engine runs in its own thread
def speech_worker():

    speaker = None

    # Initialize Windows COM
    try:
        ctypes.windll.ole32.CoInitialize(None)
    except Exception as error:
        print("[JARVA] COM WARNING:", error)

    # Start speech engine
    try:
        print("[JARVA] Starting speech engine...")

        speaker = pyttsx3.init("sapi5")

        speaker.setProperty("rate", 165)
        speaker.setProperty("volume", 1.0)

        voices = speaker.getProperty("voices")

        if voices:
            speaker.setProperty("voice", voices[0].id)

        print("[JARVA] SPEECH ENGINE READY!")

    except Exception as error:
        print("[JARVA] SPEECH ENGINE FAILED:", error)
        logging.exception("Speech engine initialization failed")

        try:
            ctypes.windll.ole32.CoUninitialize()
        except Exception:
            pass

        return

    # Process speech requests
    while True:

        message = speech_queue.get()

        if message is None:
            speech_queue.task_done()
            break

        try:
            print("[JARVA SPEAKING]:", message)

            speaker.say(str(message))
            speaker.runAndWait()

        except Exception as error:
            print("[JARVA SPEECH ERROR]:", error)
            logging.exception("Speech playback failed")

        finally:
            speech_queue.task_done()

    # Shut down speech engine
    try:
        speaker.stop()
    except Exception:
        pass

    try:
        ctypes.windll.ole32.CoUninitialize()
    except Exception:
        pass


# Create and start speech thread
speech_thread = threading.Thread(
    target=speech_worker,
    daemon=True
)

speech_thread.start()


# Function used by the rest of JARVA
def speak(message):

    print(f"JARVA: {message}")

    if speech_thread.is_alive():
        speech_queue.put(str(message))
    else:
        print("[ERROR] JARVA speech thread is not running.")


print("[JARVA] Speech system loaded.")
# =========================================================
# 5. SYSTEM INFORMATION
# =========================================================

def get_system_info():

    return (
        f"Operating system: {platform.system()}. "
        f"Python version: {platform.python_version()}."
    )


def get_uptime():

    elapsed = int(time.time() - start_time)

    minutes = elapsed // 60
    seconds = elapsed % 60

    return f"{minutes} minutes and {seconds} seconds"


# =========================================================
# 6. INITIALIZE HAND TRACKING
# =========================================================

def initialize_hand_tracking():

    global detector

    if not MODEL_PATH.exists():

        raise FileNotFoundError(
            f"Hand tracking model not found: {MODEL_PATH}"
        )

    options = vision.HandLandmarkerOptions(

        base_options=python.BaseOptions(
            model_asset_path=str(MODEL_PATH)
        ),

        running_mode=vision.RunningMode.IMAGE,

        num_hands=2,

        min_hand_detection_confidence=0.5,

        min_hand_presence_confidence=0.5,

        min_tracking_confidence=0.5
    )

    detector = vision.HandLandmarker.create_from_options(
        options
    )


# =========================================================
# 7. COUNT FINGERS
# =========================================================

def count_fingers(hand_landmarks, handedness):

    fingers = 0

    finger_tips = [8, 12, 16, 20]
    finger_pips = [6, 10, 14, 18]

    for tip, pip in zip(finger_tips, finger_pips):

        if hand_landmarks[tip].y < hand_landmarks[pip].y:

            fingers += 1

    thumb_tip = hand_landmarks[4]
    thumb_joint = hand_landmarks[3]

    if handedness == "Right":

        if thumb_tip.x < thumb_joint.x:
            fingers += 1

    else:

        if thumb_tip.x > thumb_joint.x:
            fingers += 1

    return fingers


# =========================================================
# 8. IDENTIFY GESTURES
# =========================================================

def identify_gesture(fingers):

    gestures = {

        0: "FIST",
        1: "ONE",
        2: "TWO",
        3: "THREE",
        4: "FOUR",
        5: "OPEN HAND"

    }

    return gestures.get(fingers, "UNKNOWN")


# =========================================================
# 9. DRAW HAND LANDMARKS
# =========================================================

HAND_CONNECTIONS = [

    (0, 1), (1, 2), (2, 3), (3, 4),

    (0, 5), (5, 6), (6, 7), (7, 8),

    (5, 9), (9, 10), (10, 11), (11, 12),

    (9, 13), (13, 14), (14, 15), (15, 16),

    (13, 17), (17, 18), (18, 19), (19, 20),

    (0, 17)
]


def draw_hand_landmarks(frame, hand_landmarks):

    height, width, _ = frame.shape

    for start, end in HAND_CONNECTIONS:

        point1 = hand_landmarks[start]
        point2 = hand_landmarks[end]

        x1 = int(point1.x * width)
        y1 = int(point1.y * height)

        x2 = int(point2.x * width)
        y2 = int(point2.y * height)

        cv2.line(
            frame,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            2
        )

    for landmark in hand_landmarks:

        x = int(landmark.x * width)
        y = int(landmark.y * height)

        cv2.circle(
            frame,
            (x, y),
            5,
            (0, 0, 255),
            -1
        )


# =========================================================
# 10. PROCESS HANDS
# =========================================================

def process_hands(frame):

    global last_gesture
    global last_gesture_time

    rgb_frame = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2RGB
    )

    rgb_frame = np.ascontiguousarray(rgb_frame)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb_frame
    )

    results = detector.detect(mp_image)

    hand_count = 0
    displayed_fingers = 0
    displayed_gesture = "NONE"

    if results.hand_landmarks:

        hand_count = len(results.hand_landmarks)

        for index, hand_landmarks in enumerate(
            results.hand_landmarks
        ):

            if landmarks_enabled:

                draw_hand_landmarks(
                    frame,
                    hand_landmarks
                )

            handedness = "Right"

            if results.handedness:

                handedness = (
                    results.handedness[index][0].category_name
                )

            fingers = count_fingers(
                hand_landmarks,
                handedness
            )

            gesture = identify_gesture(fingers)

            displayed_fingers = fingers
            displayed_gesture = gesture

            current_time = time.time()

            if (
                gesture != last_gesture
                and current_time - last_gesture_time > 2
            ):

                last_gesture = gesture
                last_gesture_time = current_time

    return (
        frame,
        hand_count,
        displayed_fingers,
        displayed_gesture
    )
# =========================================================
# 11. VOICE RECOGNITION
# =========================================================

recognizer = sr.Recognizer()

recognizer.energy_threshold = 300
recognizer.dynamic_energy_threshold = True
recognizer.pause_threshold = 0.8


def listen_for_command():

    global last_voice_command

    try:

        print("\nJARVA IS LISTENING...")

        audio_data = sd.rec(
            int(VOICE_RECORD_SECONDS * VOICE_SAMPLE_RATE),
            samplerate=VOICE_SAMPLE_RATE,
            channels=1,
            dtype="int16"
        )

        sd.wait()

        audio = sr.AudioData(
            audio_data.tobytes(),
            VOICE_SAMPLE_RATE,
            2
        )

        command = recognizer.recognize_google(audio)

        command = command.lower().strip()

        last_voice_command = command

        print("YOU:", command)

        return command

    except sr.UnknownValueError:

        print("JARVA: I couldn't understand that.")

        return ""

    except sr.RequestError:

        print("JARVA: Speech service unavailable.")

        return ""

    except Exception:

        logging.exception("Microphone error")

        return ""


# =========================================================
# 12. WEBSITE COMMANDS
# =========================================================

def open_website(site):

    websites = {

        "google": "https://www.google.com",
        "youtube": "https://www.youtube.com",
        "wikipedia": "https://www.wikipedia.org",
        "gmail": "https://mail.google.com",
        "github": "https://github.com",
        "chatgpt": "https://chatgpt.com"

    }

    site = site.lower().strip()

    if site in websites:

        webbrowser.open(websites[site])

        speak(f"Opening {site}.")

    else:

        speak("I don't recognize that website.")


# =========================================================
# 13. GOOGLE SEARCH
# =========================================================

def google_search(query):

    if not query.strip():

        speak("Please tell me what to search for.")

        return

    search_url = (
        "https://www.google.com/search?q="
        + quote_plus(query)
    )

    webbrowser.open(search_url)

    speak(f"Searching Google for {query}.")


# =========================================================
# 14. YOUTUBE SEARCH
# =========================================================

def youtube_search(query):

    if not query.strip():

        speak("Please tell me what video to search for.")

        return

    search_url = (
        "https://www.youtube.com/results?search_query="
        + quote_plus(query)
    )

    webbrowser.open(search_url)

    speak(f"Searching YouTube for {query}.")


# =========================================================
# 15. COMMAND HISTORY
# =========================================================

def show_history():

    print("\n========== COMMAND HISTORY ==========")

    if not command_history:

        print("No commands recorded.")

    else:

        for number, command in enumerate(
            command_history,
            start=1
        ):

            print(f"{number}. {command}")

    print("====================================\n")


# =========================================================
# 16. HELP SYSTEM
# =========================================================

def show_help():

    commands = [

        "HELLO - Greet JARVA",

        "WHAT IS YOUR NAME - Introduce JARVA",

        "HOW ARE YOU - Check system response",

        "WHAT TIME IS IT - Tell the time",

        "WHAT IS THE DATE - Tell the date",

        "SYSTEM INFORMATION - Computer information",

        "UPTIME - Show running time",

        "OPEN GOOGLE - Open Google",

        "OPEN YOUTUBE - Open YouTube",

        "GOOGLE SEARCH followed by a topic",

        "YOUTUBE SEARCH followed by a topic",

        "COMMAND HISTORY - Show previous commands",

        "STOP LISTENING - Pause microphone",

        "SHUTDOWN JARVA - Close the assistant"

    ]

    print("\n========== JARVA HELP ==========")

    for command in commands:

        print("•", command)

    print("================================\n")


# =========================================================
# 17. COMMAND PROCESSOR
# =========================================================

def process_command(command):

    global running

    command = command.lower().strip()

    if not command:
        return

    command_history.append(command)

    if command in ["hello", "hi", "hey", "hi jarva", "hey jarva"]:

        speak("Hello! How can I help you?")

    elif "your name" in command:

        speak("My name is JARVA AI, your personal assistant.")

    elif "who are you" in command:

        speak(
            "I am JARVA AI. I can recognize hand gestures, "
            "understand voice commands, and perform computer tasks."
        )

    elif "how are you" in command:

        speak("I am functioning properly. All systems are ready.")

    elif "time" in command:

        current_time = datetime.now().strftime("%I:%M %p")

        speak(f"The current time is {current_time}.")

    elif "date" in command or "today" in command:

        current_date = datetime.now().strftime(
            "%A, %B %d, %Y"
        )

        speak(f"Today is {current_date}.")

    elif "system information" in command:

        speak(get_system_info())

    elif "uptime" in command:

        speak(f"I have been running for {get_uptime()}.")

    elif command.startswith("google search"):

        query = command.replace(
            "google search",
            "",
            1
        ).strip()

        google_search(query)

    elif command.startswith("youtube search"):

        query = command.replace(
            "youtube search",
            "",
            1
        ).strip()

        youtube_search(query)

    elif command.startswith("open "):

        site = command.replace(
            "open ",
            "",
            1
        ).strip()

        open_website(site)

    elif "command history" in command:

        show_history()

        speak("Here is your command history.")

    elif "help" in command:

        show_help()

        speak("I have displayed my available commands.")

    elif "stop listening" in command:

        listening.clear()

        speak("Voice recognition paused.")

    elif "shutdown jarva" in command:

        speak("Shutting down JARVA.")

        running.clear()

    else:

        speak(
            "I don't know that command yet. "
            "Say help to see my available commands."
        )


# =========================================================
# 18. VOICE LOOP
# =========================================================

def voice_loop():

    while running.is_set():

        if not listening.is_set():

            time.sleep(0.2)

            continue

        command = listen_for_command()

        if command and running.is_set():

            process_command(command)


# =========================================================
# 19. TOGGLE VOICE
# =========================================================

def start_voice_recognition():

    if listening.is_set():

        listening.clear()

        speak("Voice recognition disabled.")

    else:

        listening.set()

        speak("Voice recognition enabled. I am listening.")


# =========================================================
# 20. FACE DETECTION SETUP
# =========================================================

face_cascade = cv2.CascadeClassifier(
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)

if face_cascade.empty():

    logging.error("Face detection classifier could not load.")


# =========================================================
# 21. DETECT FACES
# =========================================================

def detect_faces(frame):

    if face_cascade.empty():

        return []

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    faces = face_cascade.detectMultiScale(
        gray,
        scaleFactor=1.2,
        minNeighbors=5,
        minSize=(40, 40)
    )

    return faces


# =========================================================
# 22. DRAW FACE BOXES
# =========================================================

def draw_faces(frame, faces):

    for (x, y, width, height) in faces:

        cv2.rectangle(
            frame,
            (x, y),
            (x + width, y + height),
            (255, 0, 0),
            2
        )

        cv2.putText(
            frame,
            "FACE DETECTED",
            (x, y - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 0, 0),
            2
        )


# =========================================================
# 23. HELP PANEL
# =========================================================

def draw_help_panel(frame):

    overlay = frame.copy()

    cv2.rectangle(
        overlay,
        (20, 70),
        (620, 440),
        (25, 25, 25),
        -1
    )

    cv2.addWeighted(
        overlay,
        0.85,
        frame,
        0.15,
        0,
        frame
    )

    help_lines = [

        "JARVA AI - HELP",

        "Q  : Quit",

        "V  : Toggle voice recognition",

        "H  : Toggle this help panel",

        "F  : Toggle face detection",

        "L  : Toggle hand landmarks",

        "",

        "VOICE COMMANDS:",

        "Hello",

        "What time is it",

        "Open Google",

        "Open YouTube",

        "Google search [topic]",

        "YouTube search [topic]",

        "System information",

        "Command history",

        "Stop listening",

        "Shutdown JARVA"

    ]

    y = 100

    for line in help_lines:

        cv2.putText(
            frame,
            line,
            (40, y),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            1
        )

        y += 19
        # =========================================================
# 24. DRAW DASHBOARD
# =========================================================

def draw_dashboard(
    frame,
    hand_count,
    fingers,
    gesture,
    faces
):

    height, width, _ = frame.shape

    cv2.rectangle(
        frame,
        (0, 0),
        (width, 45),
        (30, 30, 30),
        -1
    )

    cv2.putText(
        frame,
        "JARVA AI",
        (15, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.8,
        (0, 255, 0),
        2
    )

    cv2.putText(
        frame,
        datetime.now().strftime("%I:%M:%S %p"),
        (width - 160, 30),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        (255, 255, 255),
        1
    )

    cv2.putText(
        frame,
        f"HANDS: {hand_count}",
        (15, 75),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 0),
        2
    )

    cv2.putText(
        frame,
        f"FINGERS: {fingers}",
        (15, 105),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 0),
        2
    )

    cv2.putText(
        frame,
        f"GESTURE: {gesture}",
        (15, 135),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 0),
        2
    )

    cv2.putText(
        frame,
        f"FACES: {len(faces)}",
        (15, 165),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (255, 150, 0),
        2
    )

    voice_status = (
        "ON" if listening.is_set() else "OFF"
    )

    cv2.putText(
        frame,
        f"VOICE: {voice_status}",
        (15, 195),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.6,
        (0, 255, 255),
        2
    )

    cv2.rectangle(
        frame,
        (0, height - 35),
        (width, height),
        (30, 30, 30),
        -1
    )

    cv2.putText(
        frame,
        "Q: QUIT | V: VOICE | H: HELP | F: FACE | L: LANDMARKS",
        (10, height - 12),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.42,
        (255, 255, 255),
        1
    )


# =========================================================
# 25. CAMERA INITIALIZATION
# =========================================================

def initialize_camera():

    global camera

    camera = cv2.VideoCapture(
        0,
        cv2.CAP_DSHOW
    )

    if not camera.isOpened():

        camera.release()

        camera = cv2.VideoCapture(0)

    if not camera.isOpened():

        raise RuntimeError(
            "Could not open webcam."
        )

    camera.set(
        cv2.CAP_PROP_FRAME_WIDTH,
        CAMERA_WIDTH
    )

    camera.set(
        cv2.CAP_PROP_FRAME_HEIGHT,
        CAMERA_HEIGHT
    )

    camera.set(
        cv2.CAP_PROP_BUFFERSIZE,
        1
    )


# =========================================================
# 26. MAIN CAMERA LOOP
# =========================================================

def main():

    global help_visible
    global face_detection_enabled
    global landmarks_enabled

    global status_message

    try:

        print("\n================================")
        print("       JARVA AI STARTING")
        print("================================\n")

        initialize_hand_tracking()

        print("[OK] Hand tracking initialized.")

        initialize_camera()

        print("[OK] Camera initialized.")

        if face_cascade.empty():

            print("[WARNING] Face detection unavailable.")

        else:

            print("[OK] Face detection initialized.")

        speak("Hello! JARVA AI is now online.")

        voice_thread = threading.Thread(
            target=voice_loop,
            daemon=True
        )

        voice_thread.start()

        while running.is_set():

            success, frame = camera.read()

            if not success:

                print("Camera frame unavailable.")

                break

            frame = cv2.flip(frame, 1)

            # HAND TRACKING

            (
                frame,
                hand_count,
                fingers,
                gesture
            ) = process_hands(frame)

            # FACE DETECTION

            faces = []

            if face_detection_enabled:

                faces = detect_faces(frame)

                draw_faces(frame, faces)

            # DASHBOARD

            draw_dashboard(
                frame,
                hand_count,
                fingers,
                gesture,
                faces
            )

            # HELP PANEL

            if help_visible:

                draw_help_panel(frame)

            # SHOW CAMERA

            cv2.imshow(
                "JARVA AI - Personal Assistant",
                frame
            )

            # KEYBOARD CONTROLS

            key = cv2.waitKey(1) & 0xFF

            if key == ord("q"):

                speak("Shutting down JARVA.")

                break

            elif key == ord("v"):

                start_voice_recognition()

            elif key == ord("h"):

                help_visible = not help_visible

            elif key == ord("f"):

                face_detection_enabled = (
                    not face_detection_enabled
                )

                speak(
                    "Face detection enabled."
                    if face_detection_enabled
                    else "Face detection disabled."
                )

            elif key == ord("l"):

                landmarks_enabled = not landmarks_enabled

                speak(
                    "Hand landmarks enabled."
                    if landmarks_enabled
                    else "Hand landmarks disabled."
                )

    except Exception as error:

        logging.exception("Main program error")

        print("\nJARVA ERROR:", error)

        speak("An error occurred. Check the error log.")

    finally:

        shutdown()


# =========================================================
# 27. SHUTDOWN
# =========================================================

def shutdown():

    global camera
    global detector

    print("\nJARVA AI SHUTTING DOWN...")

    running.clear()
    listening.clear()

    try:

        sd.stop()

    except Exception:

        pass

    if camera is not None:

        camera.release()

        camera = None

    cv2.destroyAllWindows()

    if detector is not None:

        try:

            detector.close()

        except Exception:

            logging.exception("Could not close hand detector")

        detector = None

    # Allow the voice thread to finish.

    try:

        speech_queue.put(None)

        speech_thread.join(timeout=10)

    except Exception:

        logging.exception("Speech shutdown error")

    print("JARVA AI OFFLINE.")


# =========================================================
# 28. START PROGRAM
# =========================================================

if __name__ == "__main__":

    main()