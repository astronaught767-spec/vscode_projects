import pyttsx3

print("Starting JARWA voice test...")

try:
    speaker = pyttsx3.init('sapi5')

    voices = speaker.getProperty('voices')

    print("Available voices:")

    for voice in voices:
        print(voice.id)

    speaker.setProperty('rate', 170)
    speaker.setProperty('volume', 1.0)

    print("Attempting to speak...")

    speaker.say("Hello! I am Jarva AI. Can you hear me?")
    speaker.runAndWait()

    print("Voice test finished.")

except Exception as error:
    print("VOICE ERROR:", error)