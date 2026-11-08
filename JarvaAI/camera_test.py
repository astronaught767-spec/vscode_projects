import cv2

print("TESTING CAMERA...")

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

if not camera.isOpened():
    print("ERROR: CAMERA COULD NOT OPEN")
    exit()

print("CAMERA OPENED!")

while True:
    success, frame = camera.read()

    if not success:
        print("ERROR: CAMERA FRAME NOT RECEIVED")
        break

    cv2.imshow("JARWA CAMERA TEST", frame)

    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

camera.release()
cv2.destroyAllWindows()

print("CAMERA TEST FINISHED")