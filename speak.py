import requests
import os
from dotenv import load_dotenv
from playsound import playsound
import uuid
import time

load_dotenv()

DEEPGRAM_API_KEY = os.getenv("DEEPGRAM_API_KEY")


def speak(text):

    url = "https://api.deepgram.com/v1/speak?model=aura-asteria-en"

    headers = {
        "Authorization": f"Token {DEEPGRAM_API_KEY}",
        "Content-Type": "application/json"
    }

    payload = {
        "text": text
    }

    response = requests.post(url, headers=headers, json=payload)

    if response.status_code != 200:

        print("Voice generation error:", response.text)

        return

    filename = f"friday_{uuid.uuid4().hex}.mp3"

    with open(filename, "wb") as f:

        f.write(response.content)

    time.sleep(0.35)

    playsound(filename)

    try:
        os.remove(filename)
    except:
        pass