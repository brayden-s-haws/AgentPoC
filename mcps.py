import asyncio
from typing import List, Dict, Any
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class MCPManager:
    def __init__(self):
        self.sessions: Dict[str, ClientSession] = {}
        self.tools: List[Dict] = []
        self.tool_to_server: Dict[str, str] = {}
        self._contexts: List[Any] = []

    async def start_server(self, server_name: str, command: str, args: List[str]):
        print(f"Starting MCP server: {server_name}")

        server_parameters = StdioServerParameters(
            command=command,
            args=args,
            env=None
        )

        # Keep the context manager alive by using async with properly
        async with stdio_client(server_parameters) as (read, write):
            session = ClientSession(read, write)

            try:
                await asyncio.wait_for(session.initialize(), timeout=15.0)
            except asyncio.TimeoutError:
                raise Exception("Session initialization timed out after 15 seconds")

            tool_results = await session.list_tools()

            for tool in tool_results.tools:
                claude_tool = {
                    "name": tool.name,
                    "description": tool.description or f"Tool from {server_name}",
                    "input_schema": tool.inputSchema
                }
                self.tools.append(claude_tool)
                self.tool_to_server[tool.name] = server_name

            print(f"✓ {server_name} ready with {len(tool_results.tools)} tools")

            # Store session - but this won't work because context will close!
            # This is the fundamental problem
            self.sessions[server_name] = session

            return session

    async def call_tool(self, tool_name: str, tool_input: Dict[str, Any]) -> str:

        server_name = self.tool_to_server.get(tool_name)
        if not server_name:
            return f"Tool {tool_name} not found in any MCP server"

        session = self.sessions.get(server_name)
        if not session:
            return f"MCP server {server_name} not running"

        try:
            response = await session.call_tool(tool_name, tool_input)

            if response.content:
                text_parts = []
                for content in response.content:
                    if hasattr(content, 'text'):
                        text_parts.append(content.text)
                return "\n".join(text_parts)

            return "Tool returned no content"

        except Exception as e:
            return f"Error calling tool {tool_name}: {str(e)}"

    async def cleanup(self):
        try:
            # Close all contexts managed by exit_stack
            await self.exit_stack.aclose()
            print("Closed all MCP server connections")
        except Exception as e:
            print(f"Error during cleanup: {str(e)}")

    def get_all_tools(self) -> List[Dict]:
        return self.tools

_mcp_manager = None

def get_mcp_manager() -> MCPManager:
    global _mcp_manager
    if _mcp_manager is None:
        _mcp_manager = MCPManager()
    return _mcp_manager

async def start_mcp_servers():
    manager = get_mcp_manager()

    # Use uvx to run the Python MCP server
    await manager.start_server(
        server_name="fetch",
        command="uvx",
        args=["mcp-server-fetch"]
    )

    return manager
