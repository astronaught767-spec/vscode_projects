import cv2
import mediapipe as mp

# Initialize MediaPipe
mp_hands = mp.solutions.hands
mp_draw = mp.solutions.drawing_utils

# Configure hand detection
hands = mp_hands.Hands(
    max_num_hands=2,
    min_detection_confidence=0.7,
    min_tracking_confidence=0.7
)

# Open laptop camera
camera = cv2.VideoCapture(0)

print("JARVIS HAND TRACKING ACTIVATED")

while True:

    success, frame = camera.read()

    if not success:
        print("Camera not detected!")
        break

    # Flip camera for mirror effect
    frame = cv2.flip(frame, 1)

    # Convert image to RGB
    rgb_frame = cv2.cvtColor(
        frame, cv2.COLOR_BGR2RGB
    )

    # Detect hands
    results = hands.process(rgb_frame)

    # Draw hand landmarks
    if results.multi_hand_landmarks:

        for hand_landmarks in results.multi_hand_landmarks:

            mp_draw.draw_landmarks(
                frame,
                hand_landmarks,
                mp_hands.HAND_CONNECTIONS
            )

    # Display camera
    cv2.imshow("JARVIS - Hand Tracking", frame)

    # Press Q to exit
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Close everything
camera.release()
cv2.destroyAllWindows()
hands.close()