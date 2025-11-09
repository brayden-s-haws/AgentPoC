import anthropic
from dotenv import load_dotenv

load_dotenv()


client = anthropic.Anthropic()
context = []


def call():
    return client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        messages=context)

def process(line):
    context.append({"role": "user", "content": line})
    response = call()
    assistant_text = response.content[0].text if response.content else ""
    context.append({"role": "assistant", "content": assistant_text})

    return assistant_text

def agent_chat():
    while True:
        line = input("You: ")
        result = process(line)
        print("Assistant:", result)

agent_chat()