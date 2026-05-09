from groq import Groq
from dotenv import load_dotenv
import os
import re

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

ASSISTANT_NAME = "Friday"

user_profile = {
    "name": None
}

conversation_memory = [
    {
        "role": "system",
        "content": f"""
You are {ASSISTANT_NAME}, a professional AI assistant.

Rules:
- Speak clearly and politely
- Use short responses (10–20 words)
- Do NOT add greetings unless user greets first
- Answer directly and precisely
- Remember the user's name if provided
- If user asks your name say: I am {ASSISTANT_NAME}
"""
    }
]


def extract_name(text):

    text = text.lower()

    patterns = [
        r"my name is (\w+)",
        r"i am (\w+)",
        r"i'm (\w+)"
    ]

    for pattern in patterns:

        match = re.search(pattern, text)

        if match:
            return match.group(1).capitalize()

    return None


def is_greeting(text):

    words = text.lower().split()

    greeting_words = ["hello", "hi", "hey"]

    return any(word in greeting_words for word in words)


def ask_assistant(question):

    global user_profile

    question_lower = question.lower()

    detected_name = extract_name(question)

    asking_assistant_name = "your name" in question_lower

    asking_user_name = "my name" in question_lower

    greeting_detected = is_greeting(question)

    # greeting + name + assistant name question
    if greeting_detected and detected_name and asking_assistant_name:

        user_profile["name"] = detected_name

        return f"Hello {detected_name}, I am {ASSISTANT_NAME}. Nice to meet you. How can I help you?"

    # name introduction only
    if detected_name:

        user_profile["name"] = detected_name

        return f"Nice to meet you {detected_name}. How can I help you?"

    # user asks their own name
    if asking_user_name:

        if user_profile["name"]:
            return f"Your name is {user_profile['name']}."

        return "You have not told me your name yet."

    # user asks assistant name
    if asking_assistant_name:

        if user_profile["name"]:
            return f"I am {ASSISTANT_NAME}. How can I help you {user_profile['name']}?"

        return f"I am {ASSISTANT_NAME}. How can I help you?"

    # greeting only
    if greeting_detected:

        if user_profile["name"]:
            return f"Hello {user_profile['name']}. How can I help you?"

        return "Hello. How can I help you?"

    # normal AI response
    conversation_memory.append({
        "role": "user",
        "content": question
    })

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=conversation_memory,
        max_tokens=40,
        temperature=0.3
    )

    reply = response.choices[0].message.content

    conversation_memory.append({
        "role": "assistant",
        "content": reply
    })

    return reply


def reset_memory():

    global conversation_memory
    global user_profile

    user_profile = {"name": None}

    conversation_memory = [
        {
            "role": "system",
            "content": f"""
You are {ASSISTANT_NAME}, a professional assistant.
Speak clearly using short direct responses.
"""
        }
    ]