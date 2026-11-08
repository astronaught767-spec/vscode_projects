from pathlib import Path
from collections import deque, Counter
from datetime import datetime
import cv2
import mediapipe as mp
import time
import pyttsx3
import speech_recognition as sr
import sounddevice as sd
import numpy as np
import webbrowser
import threading
import platform
import logging
import urllib.parse
import mediapipe as mp

from mediapipe.tasks import python
from mediapipe.tasks.python import vision

# ==========================================================
# 1. INITIALIZE JARWA AI
# ==========================================================

print("=" * 55)
print("              JARWA AI INITIALIZING")
print("=" * 55)

start_time = time.time()

running = threading.Event()
running.set()

listening = threading.Event()

speech_lock = threading.Lock()

command_history = deque(maxlen=20)

gesture_history = deque(maxlen=5)

logging.basicConfig(
    filename="jarwa_errors.log",
    level=logging.ERROR,
    format="%(asctime)s - %(levelname)s - %(message)s"
)


# ==========================================================
# 2. LOAD HAND TRACKING MODEL
# ==========================================================

model_path = str(
    Path(__file__).resolve().parent
    / "assests"
    / "hand_landmarker.task"
)

if not Path(model_path).exists():
    raise FileNotFoundError(
        f"Hand tracking model not found: {model_path}"
    )

base_options = python.BaseOptions(
    model_asset_path=model_path
)

options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2
)

detector = vision.HandLandmarker.create_from_options(
    options
)


# ==========================================================
# 3. INITIALIZE VOICE ENGINE
# ==========================================================

speaker = pyttsx3.init('sapi5')



def speak(text):

    with speech_lock:

        print("JARWA:", text)

        try:
            speaker.say(text)
            speaker.runAndWait()

        except Exception as error:
            logging.exception("Speech error: %s", error)


# ==========================================================
# 4. SYSTEM INFORMATION
# ==========================================================

def get_time():

    return datetime.now().strftime("%I:%M %p")


def get_date():

    return datetime.now().strftime("%A, %B %d, %Y")


def get_uptime():

    seconds = int(time.time() - start_time)

    hours = seconds // 3600
    minutes = (seconds % 3600) // 60
    seconds = seconds % 60

    return f"{hours} hours, {minutes} minutes, {seconds} seconds"


def get_system_info():

    return (
        f"Operating system: {platform.system()}. "
        f"Version: {platform.release()}. "
        f"Processor: {platform.processor()}."
    )


# ==========================================================
# 5. FINGER COUNTER
# ==========================================================

def get_finger_states(hand):

    tips = [8, 12, 16, 20]
    joints = [6, 10, 14, 18]

    states = []

    for tip, joint in zip(tips, joints):

        if hand[tip].y < hand[joint].y:
            states.append(1)

        else:
            states.append(0)

    return states


def count_fingers(hand):

    states = get_finger_states(hand)

    return sum(states)


# ==========================================================
# 6. GESTURE RECOGNITION
# ==========================================================

def recognize_gesture(hand):

    states = get_finger_states(hand)

    fingers = sum(states)

    if states == [1, 1, 1, 1]:
        return "HELLO"

    elif states == [0, 0, 0, 0]:
        return "STOP"

    elif states == [1, 1, 0, 0]:
        return "PEACE"

    elif states == [1, 0, 0, 0]:
        return "ONE FINGER"

    elif states == [1, 1, 1, 0]:
        return "THREE FINGERS"

    elif fingers == 2:
        return "TWO FINGERS"

    elif fingers == 3:
        return "THREE FINGERS"

    else:
        return "NO GESTURE"


# ==========================================================
# 7. DESCRIBE HAND
# ==========================================================

def describe_hand(fingers):

    descriptions = {
        0: "ZERO FINGERS",
        1: "ONE FINGER",
        2: "TWO FINGERS",
        3: "THREE FINGERS",
        4: "FOUR FINGERS"
    }

    return descriptions.get(fingers, "UNKNOWN")


# ==========================================================
# 8. GESTURE RESPONSES
# ==========================================================

def respond_to_gesture(gesture):

    responses = {

        "HELLO": "Hello! How can I help?",

        "STOP": "I recognize your closed hand.",

        "PEACE": "Peace! Nice gesture.",

        "ONE FINGER": "One finger detected.",

        "THREE FINGERS": "Three fingers detected.",

        "TWO FINGERS": "Two fingers detected."

    }

    return responses.get(
        gesture,
        "Waiting for command..."
    )


# ==========================================================
# 9. GESTURE STABILITY
# ==========================================================

def stabilize_gesture(gesture):

    gesture_history.append(gesture)

    if len(gesture_history) < 3:
        return "NO GESTURE"

    counts = Counter(gesture_history)

    most_common = counts.most_common(1)[0]

    if most_common[1] >= 3:
        return most_common[0]

    return "NO GESTURE"


# ==========================================================
# 10. VOICE RECOGNITION
# ==========================================================

recognizer = sr.Recognizer()

recognizer.pause_threshold = 0.8


def listen_for_command():

    print("Listening for your command...")

    try:

        audio_data = sd.rec(
            int(5 * 16000),
            samplerate=16000,
            channels=1,
            dtype="int16"
        )

        sd.wait()

        audio = sr.AudioData(
            audio_data.tobytes(),
            16000,
            2
        )

        command = recognizer.recognize_google(audio)

        print("YOU:", command)

        return command.lower().strip()

    except sr.UnknownValueError:

        print("Could not understand.")

        return ""

    except sr.RequestError:

        print("Speech recognition service unavailable.")

        return ""

    except Exception as error:

        logging.exception("Microphone error: %s", error)

        print("Microphone error:", error)

        return ""


# ==========================================================
# 11. HELP SYSTEM
# ==========================================================

def show_help():

    commands = [

        "hello",
        "what is your name",
        "how are you",
        "what time is it",
        "what is today's date",
        "system information",
        "how long have you been running",
        "open youtube",
        "open google",
        "open wikipedia",
        "search google for something",
        "search youtube for something",
        "repeat",
        "show history",
        "help",
        "shutdown jarwa"

    ]

    print("\n========== JARWA AI COMMANDS ==========")

    for command in commands:
        print("-", command)

    print("=======================================\n")


# ==========================================================
# 12. VOICE COMMAND PROCESSING
# ==========================================================

def process_command(command):

    if not command:
        return True

    command_history.append(command)

    print("\nCOMMAND RECEIVED:", command)

    # GREETINGS

    if "hello" in command or "hey jarwa" in command:

        speak("Hello! I am JARWA AI.")

    elif "your name" in command:

        speak("My name is JARWA AI.")

    elif "how are you" in command:

        speak("I am functioning properly.")

    # TIME AND DATE

    elif "what time" in command:

        speak("The time is " + get_time())

    elif "what date" in command or "today's date" in command:

        speak("Today is " + get_date())

    # SYSTEM INFORMATION

    elif "system information" in command:

        speak(get_system_info())

    elif "uptime" in command or "how long have you" in command:

        speak("I have been running for " + get_uptime())

    # WEBSITE OPENING

    elif "open youtube" in command:

        speak("Opening YouTube.")

        webbrowser.open("https://www.youtube.com")

    elif "open google" in command:

        speak("Opening Google.")

        webbrowser.open("https://www.google.com")

    elif "open wikipedia" in command:

        speak("Opening Wikipedia.")

        webbrowser.open("https://www.wikipedia.org")

    # GOOGLE SEARCH

    elif "search google for" in command:

        query = command.split(
            "search google for", 1
        )[1].strip()

        if query:

            speak("Searching Google.")

            url = (
                "https://www.google.com/search?q="
                + urllib.parse.quote_plus(query)
            )

            webbrowser.open(url)

    # YOUTUBE SEARCH

    elif "search youtube for" in command:

        query = command.split(
            "search youtube for", 1
        )[1].strip()

        if query:

            speak("Searching YouTube.")

            url = (
                "https://www.youtube.com/results?search_query="
                + urllib.parse.quote_plus(query)
            )

            webbrowser.open(url)

    # COMMAND HISTORY

    elif "show history" in command:

        print("\n========== COMMAND HISTORY ==========")

        for item in command_history:
            print("-", item)

        print("=====================================\n")

        speak("I have displayed your command history.")

    # REPEAT

    elif "repeat" in command:

        speak("I am JARWA AI. Ready for your next command.")

    # HELP

    elif "help" in command:

        show_help()

        speak("I have displayed my available commands.")

    # SHUTDOWN

    elif "shutdown jarwa" in command:

        speak("Shutting down JARWA.")

        return False

    else:

        speak("I do not recognize that command yet.")

    return True


# ==========================================================
# 13. VOICE LISTENING THREAD
# ==========================================================

def voice_loop():

    while running.is_set():

        if listening.is_set():

            command = listen_for_command()

            if not running.is_set():
                break

            if command:

                if not process_command(command):

                    running.clear()

                    break

        else:

            time.sleep(0.2)


# ==========================================================
# 14. FACE DETECTION
# ==========================================================

face_cascade_path = (
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)

face_detector = cv2.CascadeClassifier(
    face_cascade_path
)

face_detection_enabled = True

def detect_faces(frame):
    if face_detector.empty():
        return []

    gray = cv2.cvtColor(
        frame,
        cv2.COLOR_BGR2GRAY
    )

    faces = face_detector.detectMultiScale(
        gray,
        scaleFactor=1.2,
        minNeighbors=5,
        minSize=(50, 50)
    )

    return faces
# ==========================================================
# 15. DRAW HAND LANDMARKS
# ==========================================================

HAND_CONNECTIONS = [

    (0, 1), (1, 2), (2, 3), (3, 4),

    (0, 5), (5, 6), (6, 7), (7, 8),

    (5, 9), (9, 10), (10, 11), (11, 12),

    (9, 13), (13, 14), (14, 15), (15, 16),

    (13, 17), (17, 18), (18, 19), (19, 20),

    (0, 17)

]


def draw_hand(frame, hand):

    height, width, _ = frame.shape

    points = []

    for landmark in hand:

        x = int(landmark.x * width)

        y = int(landmark.y * height)

        points.append((x, y))

    for start, end in HAND_CONNECTIONS:

        cv2.line(
            frame,
            points[start],
            points[end],
            (0, 255, 0),
            2
        )

    for point in points:

        cv2.circle(
            frame,
            point,
            5,
            (0, 255, 255),
            -1
        )


# ==========================================================
# 16. START WEBCAM
# ==========================================================

camera = cv2.VideoCapture(0)

if not camera.isOpened():

    detector.close()

    raise RuntimeError("Could not open webcam.")

camera.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)

camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)


# ==========================================================
# 17. START JARWA
# ==========================================================

print("\nJARWA AI ACTIVATED!")

speak("JARWA AI is online.")

voice_thread = threading.Thread(
    target=voice_loop,
    daemon=True
)

voice_thread.start()


# ==========================================================
# 18. CAMERA SETTINGS
# ==========================================================

last_gesture = ""

last_gesture_time = 0

gesture_cooldown = 3

fps = 0

frame_count = 0

fps_start_time = time.time()

face_count = 0

current_gesture = "NO GESTURE"

current_fingers = 0

last_response = "JARWA is ready."

show_landmarks = True


# ==========================================================
# 19. MAIN CAMERA LOOP
# ==========================================================

try:

    while running.is_set():

        success, frame = camera.read()

        if not success:

            print("Camera not detected!")

            break

        frame = cv2.flip(frame, 1)

        frame_count += 1

        # FPS CALCULATION

        current_time = time.time()

        elapsed = current_time - fps_start_time

        if elapsed >= 1:

            fps = frame_count / elapsed

            frame_count = 0

            fps_start_time = current_time

        # COLOR CONVERSION

        rgb_frame = cv2.cvtColor(
            frame,
            cv2.COLOR_BGR2RGB
        )

        rgb_frame = np.ascontiguousarray(rgb_frame)

        mp_image = mp.Image(
            image_format=mp.ImageFormat.SRGB,
            data=rgb_frame
        )

        result = detector.detect(mp_image)

        # DASHBOARD BACKGROUND

        cv2.rectangle(
            frame,
            (10, 10),
            (660, 270),
            (0, 0, 0),
            -1
        )

        # HAND DETECTION

        hands_detected = 0

        if result.hand_landmarks:

            hands_detected = len(result.hand_landmarks)

            for index, hand in enumerate(result.hand_landmarks):

                if show_landmarks:

                    draw_hand(frame, hand)

                fingers = count_fingers(hand)

                gesture = recognize_gesture(hand)

                if index == 0:

                    current_fingers = fingers

                    current_gesture = stabilize_gesture(
                        gesture
                    )

                    response = respond_to_gesture(
                        current_gesture
                    )

                    last_response = response

                    # GESTURE SPEECH COOLDOWN

                    if (
                        current_gesture != "NO GESTURE"
                        and current_gesture != last_gesture
                        and current_time - last_gesture_time
                        > gesture_cooldown
                    ):

                        speak(response)

                        last_gesture = current_gesture

                        last_gesture_time = current_time

        else:

            current_fingers = 0

            current_gesture = "NO GESTURE"

            gesture_history.clear()

            last_gesture = ""

        # FACE DETECTION

        if face_detection_enabled:

            faces = detect_faces(frame)

            face_count = len(faces)

            for (x, y, w, h) in faces:

                cv2.rectangle(
                    frame,
                    (x, y),
                    (x + w, y + h),
                    (255, 0, 0),
                    2
                )

                cv2.putText(
                    frame,
                    "FACE",
                    (x, y - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6,
                    (255, 0, 0),
                    2
                )

        else:

            face_count = 0

        # ==================================================
        # DASHBOARD TEXT
        # ==================================================

        cv2.putText(
            frame,
            "JARWA AI DASHBOARD",
            (25, 45),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.9,
            (0, 255, 255),
            2
        )

        cv2.putText(
            frame,
            f"HANDS DETECTED: {hands_detected}",
            (25, 85),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"FINGERS: {current_fingers}",
            (25, 120),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"GESTURE: {current_gesture}",
            (25, 155),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"JARWA: {last_response[:35]}",
            (25, 190),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 0),
            2
        )

        # VOICE STATUS

        voice_status = (
            "LISTENING"
            if listening.is_set()
            else "MUTED"
        )

        cv2.putText(
            frame,
            f"VOICE: {voice_status}",
            (25, 225),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.65,
            (0, 255, 255),
            2
        )

        # SYSTEM INFORMATION

        cv2.putText(
            frame,
            f"FPS: {fps:.1f}",
            (frame.shape[1] - 160, 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (0, 255, 0),
            2
        )

        cv2.putText(
            frame,
            f"FACES: {face_count}",
            (frame.shape[1] - 160, 75),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 0, 0),
            2
        )

        cv2.putText(
            frame,
            datetime.now().strftime("%I:%M:%S %p"),
            (frame.shape[1] - 200, 110),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            2
        )

        # KEYBOARD INSTRUCTIONS

        cv2.putText(
            frame,
            "Q: QUIT | V: VOICE | F: FACE | H: HELP | L: LANDMARKS",
            (20, frame.shape[0] - 20),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.55,
            (255, 255, 255),
            2
        )

        # DISPLAY CAMERA

        cv2.imshow(
            "JARWA AI - PERSONAL ASSISTANT",
            frame
        )

        # ==================================================
        # KEYBOARD CONTROLS
        # ==================================================

        key = cv2.waitKey(1) & 0xFF

        if key == ord("q"):

            print("Closing JARWA...")

            break

        elif key == ord("v"):

            if listening.is_set():

                listening.clear()

                speak("Voice listening disabled.")

            else:

                listening.set()

                speak("Voice listening enabled.")

        elif key == ord("f"):

            face_detection_enabled = not face_detection_enabled

            print(
                "Face detection:",
                face_detection_enabled
            )

        elif key == ord("h"):

            show_help()

        elif key == ord("l"):

            show_landmarks = not show_landmarks

            print(
                "Hand landmarks:",
                show_landmarks
            )

finally:

    # ======================================================
    # 20. SAFE SHUTDOWN
    # ======================================================

    print("\nSHUTTING DOWN JARWA AI...")

    running.clear()

    listening.clear()

    camera.release()

    detector.close()

    cv2.destroyAllWindows()

    voice_thread.join(timeout=6)

    with speech_lock:

        try:
            speaker.stop()

        except Exception:
            pass

    print("JARWA AI SUCCESSFULLY CLOSED.")

    print("=" * 55)