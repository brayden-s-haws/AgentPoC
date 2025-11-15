import anthropic
import asyncio
from dotenv import load_dotenv
from tools import TOOLS, TOOL_FUNCTIONS
from mcps import get_mcp_manager, start_mcp_servers

load_dotenv()


client = anthropic.Anthropic()
context = []
mcp_manager = None


def call():

    all_tools = TOOLS.copy()
    if mcp_manager:
        all_tools.extend(mcp_manager.get_all_tools())

    return client.messages.create(
        model="claude-sonnet-4-5",
        max_tokens=1024,
        tools=all_tools,
        messages=context
    )

def process_tool_call(tool_name, tool_input):
    if tool_name in TOOL_FUNCTIONS:
        return TOOL_FUNCTIONS[tool_name](**tool_input)

    if mcp_manager:
        return asyncio.run(mcp_manager.call_tool(tool_name, tool_input))

    return f"Unknown tool: {tool_name}"

def process(message):
    context.append({"role": "user", "content": message})
    response = call()

    while response.stop_reason == "tool_use":
        context.append({"role": "assistant", "content": response.content})

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                tool_name = block.name
                tool_input = block.input
                tool_result = process_tool_call(tool_name, tool_input)

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": str(tool_result)
                })
        context.append({"role": "user", "content": tool_results})
        response = call()
    context.append({"role": "assistant", "content": response.content})

    assistant_text = ""
    for block in response.content:
        if hasattr(block, 'text'):
            assistant_text += block.text

    return assistant_text

def agent_chat():
    global mcp_manager
    print("Starting MCP servers...")
    try:
        mcp_manager = asyncio.run(start_mcp_servers())
        print("MCP servers started")
    except Exception as e:
        print(f"Error starting MCP servers: {str(e)}")
        print("Continuing without MCP servers")

    try:
        while True:
            message = input("You: ")
            if message.lower() == ["exit", "quit"]:
                break
            result = process(message)
            print("Assistant:", result)
    finally:
        if mcp_manager:
            asyncio.run(mcp_manager.cleanup())

agent_chat()