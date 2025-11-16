import anthropic # Import Anthropic client for using Claude API
import asyncio # Import asyncio for managing async tasks
from dotenv import load_dotenv # Import load_dotenv to load environment variables from .env file
from tools import TOOLS, TOOL_FUNCTIONS # Import TOOLS so they can be used by the agent
from mcps import get_mcp_manager, start_mcp_servers # Import MCPs so they can be used by the agent

load_dotenv() # Load environment variables from .env file

client = anthropic.Anthropic() # Create an Anthropic client
context = [] # Create an empty list to store the conversation context. All messages will be appended to this list.
mcp_manager = None # Initialize mcp_manager as None to avoid errors

def call(): # Defines functions to call Claude API to generate a response
    all_tools = TOOLS.copy() # Copy all tools so the agent is aware of what tools are available
    if mcp_manager: # Check if MCP manager exists
        all_tools.extend(mcp_manager.get_all_tools()) # Copy all MCP tools so the agent is aware of them

    return client.messages.create( # Call Claude API to generate a response
        model="claude-sonnet-4-5", # Define which Claude model to use
        max_tokens=1024, # Define the maximum number of tokens to generate
        tools=all_tools, # Passes the list of tools to the Claude API. Also enables tool usage for Claude API which has special handling on the CLaude side
        messages=context # Passes the conversation context (the list created above) to the Claude API
    )

def process_tool_call(tool_name, tool_input): # Defines functions to call MCPs or built-in tools
    if tool_name in TOOL_FUNCTIONS: # Checks if the tool is a built-in tool
        return TOOL_FUNCTIONS[tool_name](**tool_input) # Executes the built-in tool and returns result

    if mcp_manager: # Checks if MCP manager exists
        return asyncio.run(mcp_manager.call_tool(tool_name, tool_input)) # Executes the MCP tool asynchronously and returns result

    return f"Unknown tool: {tool_name}" # Returns an error message if neither MCP nor built-in tool is found

def process(message): # Processes user input and generates a response
    context.append({"role": "user", "content": message}) # Adds the user message to the conversation context
    response = call() # Calls Claude API to generate a response

    while response.stop_reason == "tool_use": # Loop logic for when Claude wants to use a tool
        context.append({"role": "assistant", "content": response.content}) # Adds tool use response to the conversation context

        tool_results = [] # Creates an empty list to store tool results
        for block in response.content: # Iterates through the response content to find tool use blocks
            if block.type == "tool_use": # Checks if the block is a tool use block
                tool_name = block.name # Extracts the tool name from the block
                tool_input = block.input # Extracts the tool input from the block
                tool_result = process_tool_call(tool_name, tool_input) # Calls the tool function and stores the result

                tool_results.append({ # Appends the tool result to the tool results list
                    "type": "tool_result", # Defines the tool result block type
                    "tool_use_id": block.id, # Defines the tool use ID
                    "content": str(tool_result) # Converts the tool result to a string
                })
        context.append({"role": "user", "content": tool_results}) # Adds the tool results to the conversation context. Claude expects tool results to be labeled as "user"
        response = call() # Calls Claude API again to generate a response
    context.append({"role": "assistant", "content": response.content}) # Adds the assistant response to the conversation context

    assistant_text = "" # Creates an empty string to store the assistant response
    for block in response.content: # Iterates through the response content to extract assistant text
        if hasattr(block, 'text'): # Checks if the block has a text attribute
            assistant_text += block.text # Appends the text to the assistant response

    return assistant_text # Returns the assistant response

def agent_chat(): # Main function to start the agent chat
    global mcp_manager # Make mcp_manager global so it can be used in the process function
    try:
        mcp_manager = asyncio.run(start_mcp_servers()) # Starts MCP servers asynchronously
    except Exception as e: # Catch any errors during MCP server startup
        print(f"Error starting MCP servers: {str(e)}") # Notify the user that there was a problem starting MCP servers but continue chat without them

    try:
        while True: # Main chat loop
            message = input("You: ") # Prompt for user input
            if message.lower() == ["exit", "quit"]: # Check if the user wants to exit the chat
                break # Exit the chat loop
            result = process(message) # Process user input and generate a response
            print("Assistant:", result) # Print the assistant response
    finally:
        if mcp_manager: # Check if MCP manager exists
            asyncio.run(mcp_manager.cleanup()) # Cleanup MCP servers

agent_chat() # Start the agent chat