import speech_recognition as sr


def detect_wake_word():

    recognizer = sr.Recognizer()

    mic = sr.Microphone()

    print("Waiting for 'Jarvis'...")

    while True:

        with mic as source:

            recognizer.adjust_for_ambient_noise(source)

            audio = recognizer.listen(source)

        try:

            text = recognizer.recognize_google(audio).lower()

            print("Heard:", text)

            if "jarvis" in text:

                print("Jarvis Activated!")

                return

        except:

            pass