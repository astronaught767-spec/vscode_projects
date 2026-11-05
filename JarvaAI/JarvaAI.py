from pathlib import Path

import cv2
import mediapipe as mp
import time

from mediapipe.tasks import python
from mediapipe.tasks.python import vision


# FIND THE AI MODEL
model_path = str(
    Path(__file__).resolve().parent / "assests" / "hand_landmarker.task"
)


# CONFIGURE THE HAND DETECTOR
base_options = python.BaseOptions(model_asset_path=model_path)

options = vision.HandLandmarkerOptions(
    base_options=base_options,
    num_hands=2
)

detector = vision.HandLandmarker.create_from_options(options)


# COUNT FINGERS
def count_fingers(hand):
    count = 0

    tips = [8, 12, 16, 20]
    joints = [6, 10, 14, 18]

    for tip, joint in zip(tips, joints):
        if hand[tip].y < hand[joint].y:
            count += 1

    return count


# RECOGNIZE GESTURES
def recognize_gesture(fingers):
    if fingers == 4:
        return "HELLO"
    elif fingers == 0:
        return "STOP"
    elif fingers == 2:
        return "PEACE"
    else:
        return "NO GESTURE"


# DESCRIBE HAND
def describe_hand(fingers):
    if fingers == 0:
        return "ZERO FINGERS"
    elif fingers == 1:
        return "ONE FINGER"
    elif fingers == 2:
        return "TWO FINGERS"
    elif fingers == 3:
        return "THREE FINGERS"
    elif fingers == 4:
        return "FOUR FINGERS"
    elif fingers == 5:
        return "FIVE FINGERS"
    else:
        return "UNKNOWN"


# JARWA RESPONSE SYSTEM
def respond_to_gesture(gesture):
    if gesture == "HELLO":
        return "Hello! How can I help?"

    elif gesture == "STOP":
        return "Okay, stopping."

    elif gesture == "PEACE":
        return "Peace!"

    else:
        return "Waiting for command..."


# START WEBCAM
camera = cv2.VideoCapture(0)

print("JARWA AI ACTIVATED")
print("Press Q to close JARWA AI")

while True:

    success, frame = camera.read()

    if not success:
        print("Camera not detected!")
        break

    frame = cv2.flip(frame, 1)

    rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

    mp_image = mp.Image(
        image_format=mp.ImageFormat.SRGB,
        data=rgb_frame
    )

    result = detector.detect(mp_image)


    # DISPLAY BACKGROUND
    cv2.rectangle(frame, (10, 10), (650, 190), (0, 0, 0), -1)


    # FINGER AND GESTURE DETECTION
    if result.hand_landmarks:

        for hand in result.hand_landmarks:

            fingers = count_fingers(hand)

            finger_label = describe_hand(fingers)

            gesture = recognize_gesture(fingers)

            response = respond_to_gesture(gesture)


            # DISPLAY FINGER COUNT
            cv2.putText(
                frame,
                f"FINGERS: {fingers} - {finger_label}",
                (20, 50),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.65,
                (0, 255, 0),
                2
            )


            # DISPLAY GESTURE
            cv2.putText(
                frame,
                f"GESTURE: {gesture}",
                (20, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.75,
                (0, 255, 0),
                2
            )


            # DISPLAY JARWA RESPONSE
            cv2.putText(
                frame,
                f"JARWA: {response}",
                (20, 145),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 0),
                2
            )


    else:

        cv2.putText(
            frame,
            "NO HAND DETECTED",
            (20, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 0, 255),
            2
        )


    # DRAW HAND LANDMARKS
    if result.hand_landmarks:

        for hand in result.hand_landmarks:

            for point in hand:

                x = int(point.x * frame.shape[1])

                y = int(point.y * frame.shape[0])

                cv2.circle(
                    frame,
                    (x, y),
                    5,
                    (0, 255, 0),
                    -1
                )


    # SHOW CAMERA
    cv2.imshow("JARWA AI - Hand Tracking", frame)


    # EXIT
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break


# CLOSE CAMERA AND DETECTOR
camera.release()

detector.close()

cv2.destroyAllWindows()