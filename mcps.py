import asyncio # Import asyncio for managing async tasks
from typing import List, Dict, Any # Import typing for type hinting
from mcp import ClientSession, StdioServerParameters # Import MCP client session and server parameters
from mcp.client.stdio import stdio_client # Import stdio client for creating MCP server sessions

class MCPManager: # Define a class for managing MCP servers
    def __init__(self): # Initialize the MCPManager with an empty list of sessions and tools
        self.sessions: Dict[str, ClientSession] = {} # Empty dictionary to store sessions by server name
        self.tools: List[Dict] = [] # Empty list to store tool definitions for all MCP servers
        self.tool_to_server: Dict[str, str] = {} # Empty dictionary to store tool names and their corresponding MCP server names so the agent knows which server to call
        self._contexts: List[Any] = [] # Empty list to store context manager for each MCP server

    async def start_server(self, server_name: str, command: str, args: List[str]): # Defines functions to start MCP servers

        server_parameters = StdioServerParameters( # Create a server parameters object for the MCP server
            command=command, # Set the command to execute
            args=args, # Set the arguments to pass to the command
            env=None # Use default environment variables
        )

        async with stdio_client(server_parameters) as (read, write): # Keep the context manager alive by using async
            session = ClientSession(read, write) # Create a client session with the read and write streams

            try:
                await asyncio.wait_for(session.initialize(), timeout=15.0) # Wait for session initialization to complete with timeout handling
            except asyncio.TimeoutError: # Handle timeout exception
                raise Exception("Session initialization timed out after 15 seconds") # Raise an exception if initialization times out

            tool_results = await session.list_tools() # List of tools available for the MCP server

            for tool in tool_results.tools: # Iterate through the list of tools
                claude_tool = { # Create a tool definition for agent
                    "name": tool.name, # Set the tool name
                    "description": tool.description or f"Tool from {server_name}", # Set the tool description or use the server name as the default description
                    "input_schema": tool.inputSchema # Set the tool input schema
                }
                self.tools.append(claude_tool) # Add the tool definition to the list of tools
                self.tool_to_server[tool.name] = server_name # Add the tool name and server name to the tool-to-server mapping

            self.sessions[server_name] = session # Add the session to the sessions dictionary

            return session # Return the session object

    async def call_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str: # Call a tool on an MCP server

        server_name = self.tool_to_server.get(tool_name) # Get the server name for the tool from the tool-to-server mapping
        if not server_name: # Check if the tool name is found in the tool-to-server mapping
            return f"Tool {tool_name} not found in any MCP server" # Return an error message if the tool name is not found

        session = self.sessions.get(server_name) # Get the session for the server name
        if not session: # Check if the session is found
            return f"MCP server {server_name} not running" # Return an error message if the server is not running

        try:
            response = await session.call_tool(tool_name, tool_input) # Call the tool on the server with input parameters

            if response.content: # Check if the response has content
                text_parts = [] # Create an empty list to store text parts
                for content in response.content: # Iterate through the content blocks
                    if hasattr(content, 'text'): # Check if the block has a text attribute
                        text_parts.append(content.text) # Append the text to the list
                return "\n".join(text_parts) # Join the text parts into a single string

            return "Tool returned no content" # Return a message if the tool returned no content

        except Exception as e: # Handle any exceptions that occur during the tool call
            return f"Error calling tool {tool_name}: {str(e)}" # Return an error message if the tool call fails in a format that can be easily understood by the agent

    async def cleanup(self): # Define a cleanup function to close all MCP server connections
        try:
            await self.exit_stack.aclose() # Close all MCP server connections
        except Exception as e: # Handle any exceptions that occur during cleanup
            print(f"Error during cleanup: {str(e)}") # Print an error message if cleanup fails in a format that can be easily understood by the agent

    def get_all_tools(self) -> List[Dict]: # Define a function to get all the available tools
        return self.tools # Return the list of tools

_mcp_manager = None # Initialize the global _mcp_manager variable

def get_mcp_manager() -> MCPManager: # Define a function to get or create the MCPManager instance
    global _mcp_manager # Declare that agent is using the global _mcp_manager variable
    if _mcp_manager is None: # Check if the global _mcp_manager variable is None
        _mcp_manager = MCPManager() # Create a new MCPManager instance if it doesn't exist
    return _mcp_manager # Return the global _mcp_manager variable

async def start_mcp_servers(): # Define a function to start MCP servers asynchronously
    manager = get_mcp_manager() # Get the MCPManager instance


    await manager.start_server( # Start the fetch MCP server
        server_name="fetch", # Name the server
        command="uvx",  # Use uvx to run the Python MCP server
        args=["mcp-server-fetch"] # Pass the MCP server command as arguments
    )

    return manager # Return the MCPManager instance
