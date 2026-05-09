from jarvis_brain import ask_assistant, reset_memory
from speak import speak
import speech_recognition as sr


def listen_command():

    recognizer = sr.Recognizer()

    with sr.Microphone() as source:

        print("listening...")

        recognizer.adjust_for_ambient_noise(source)

        audio = recognizer.listen(source)

    try:

        command = recognizer.recognize_google(audio)

        print("You:", command)

        return command.lower()

    except:

        print("Sorry, I did not understand.")

        return ""


def conversation_loop():

    while True:

        command = listen_command()

        if command == "":
            continue

        if "goodbye" in command or "end chat" in command or "stop jarvis" in command:

            speak("Goodbye. Ending conversation now.")
            reset_memory()
            break

        response = ask_assistant(command)

        print("Friday:", response)

        speak(response)


def main():

    conversation_loop()


main()