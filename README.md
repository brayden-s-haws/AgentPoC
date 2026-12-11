# AgentPoC: Understanding AI Agents from First Principles

#### Current status: Complete

___

### Personal Progress
* **What I learned**: How AI agents actually work under the hood, focusing on the core loop, context management, tool integration, and MCP servers
* **What I wish I had done differently**: Implemented a gateway like LiteLLM to support multiple LLM APIs instead of being Claude-specific
* **What I am most proud of**: Getting a deep understanding of how agents work and the basic components that make them up
* **What I want to learn next**: Building more sophisticated tools now that I understand the basic structure (tools are very easy to build once you have the framework in place)

## Description
This project was inspired by the Fly.io blog post ["Everyone Should Write an Agent"](https://fly.io/blog/everyone-write-an-agent/), which argues that agents are simpler than people think and 
encourages developers to build their own to get a better understanding of how they work.

The goal of this project was to understand AI agents from first principles by building one myself. To make sure I had a deep understanding of how agents work, I took the time to comment every line of code.

I implemented a multi-turn conversational agent with:
- **Context management**: Maintaining conversation history across turns
- **Tool integration**: Custom tools (weather API, URL fetching) that the agent can invoke
- **MCP support**: Model Context Protocol server integration for additional capabilities (in this case fetching web content)
- **Claude API**: I modified the blog's OpenAI examples to work with Claude

I built both a `fetch_url` tool and used the `mcp-server-fetch` MCP to compare implementations, I documented my findings later in the README.

## How It Works
The agent architecture is surprisingly simple, it's essentially a loop that manages context and makes LLM API calls:

```mermaid
graph TD
    A[User Input] --> B[Append to Context]
    B --> C[Call Claude API with Context]
    C --> D{Response Type?}
    D -->|Text| E[Return Response]
    D -->|Tool Use| F[Execute Tool]
    F --> G[Append Tool Result to Context]
    G --> C
    E --> H[Append Response to Context]
    H --> I[Ready for Next Input]
```

The "conversation" is an illusion created by maintaining a list of all previous interactions. Each API call includes the full conversation history, allowing the model to respond with awareness of the prior interactions.

### How Tool Use Actually Works

Understanding tool use is crucial to understanding agents. Here's what actually happens behind the scenes:

1. **User sends a message**: "What's the weather in San Francisco?"

2. **Message appended to context**: Your message gets added to the conversation history array

3. **Claude API called with context + tools**: When we call the API, we pass:
   - The entire conversation context
   - Tool definitions (JSON schemas describing available tools)

   Behind the scenes, [Claude constructs a special system prompt](https://docs.claude.com/en/docs/agents-and-tools/tool-use/implement-tool-use#tool-use-system-prompt) that includes:
   ```
   In this environment you have access to a set of tools you can use to answer the user's question.

   [Formatting instructions for tool calls]

   Here are the functions available in JSONSchema format:
   [Your tool definitions]

   [Your system prompt, if any]
   ```

4. **Claude decides to use a tool**: Claude analyzes the request and realizes "I need weather data to answer this." It returns a response saying "I want to use the get_weather tool with these 
   parameters" (it doesn't actually execute anything, it just says it wants to).

5. **Our code catches the tool request**: The response has `stop_reason == "tool_use"`, so we enter the tool use loop. The response looks like:
   ```python
   {
     "role": "assistant",
     "content": [{"type": "tool_use", "name": "get_weather", "input": {"location": "San Francisco"}}]
   }
   ```

6. **We append Claude's tool request to context**: This makes it look like Claude asked to use the tool

7. **We programmatically execute the tool**: Our code actually runs the `get_weather()` function (not Claude, it just requested to use the tool). We get back: "Temperature: 58°F, Conditions: Clear"

8. **We append the tool result to context as a "user" message**: This is a quirk of the Claude API, tool results must be labeled as coming from the "user" role, even though the user didn't actually 
   run the tool. To Claude, it looks like:
   - Claude: "I want to use get_weather with location=San Francisco"
   - User: "Here's the result: 58°F, Clear"

9. **Loop back to step 3**: We call Claude again with the updated context (now including the tool result)

10. **Claude generates final response**: Now Claude has the weather data in context, so it can respond naturally: "The weather in San Francisco is currently 58°F with clear conditions."

11. **Response returned to user**: The loop breaks (no more tool use), and the user sees only the final answer. They never see steps 4-9.

**Why This Architecture Is Clever:**

- **Claude never executes code**: it only requests tool use. Your code maintains full control over what actually runs.
- **It's all just context manipulation**: Tools aren't magic, they're just structured requests/responses in the conversation.
- **The user experience is seamless**: All the tool use happens "backstage" in the loop.
- **Multi-turn tool use is natural**: Claude can chain multiple tools together, and the loop handles it automatically.

**Example context flow for "What's the weather in SF?":**

```python
# After step 2
context = [
    {"role": "user", "content": "What's the weather in SF?"}
]

# After step 6 (Claude requested tool)
context = [
    {"role": "user", "content": "What's the weather in SF?"},
    {"role": "assistant", "content": [{"type": "tool_use", "name": "get_weather", ...}]}
]

# After step 8 (We executed the tool and added the result)
context = [
    {"role": "user", "content": "What's the weather in SF?"},
    {"role": "assistant", "content": [{"type": "tool_use", "name": "get_weather", ...}]},
    {"role": "user", "content": [{"type": "tool_result", "content": "58°F, Clear"}]}
]

# After step 10 (Claude's final response)
context = [
    {"role": "user", "content": "What's the weather in SF?"},
    {"role": "assistant", "content": [{"type": "tool_use", "name": "get_weather", ...}]},
    {"role": "user", "content": [{"type": "tool_result", "content": "58°F, Clear"}]},
    {"role": "assistant", "content": [{"type": "text", "text": "It's 58°F and clear!"}]}
]
```

## Key Components

1. **agent.py**: Core agent loop
   - `context[]`: List storing entire conversation history
   - `call()`: Makes API request to Claude with current context and available tools
   - `process_tool_call()`: Routes tool requests to native functions or MCP servers
   - `process()`: Main processing loop that handles tool use cycles
   - `agent_chat()`: Entry point that starts MCP servers and runs interactive chat

2. **tools.py**: Native tool definitions
   - `TOOLS[]`: JSON schema definitions for each tool (name, description, input schema)
   - `get_weather()`: Example tool calling OpenWeatherMap API
   - `fetch_url()`: Example tool fetching and parsing web content
   - `TOOL_FUNCTIONS{}`: Dictionary mapping tool names to Python functions

3. **mcps.py**: MCP server support
   - `MCPManager`: Class managing multiple MCP server connections
   - `start_server()`: Spawns MCP server processes and initializes session
   - `call_tool()`: Routes tool calls to the appropriate MCP server
   - `get_all_tools()`: Returns combined list of all MCP tools

**Line-by-Line Comments**: Every line has a comment explaining:
- What the code does
- Why it's needed
- How it fits into the larger system

This isn't something I would do in production code, or even in my learning projects. But I did it here because I wanted to ensure I clearly understood how the agent worked under the hood.

## Setup

1. **Clone Repository**:
   ```bash
   git clone https://github.com/brayden-s-haws/AgentPoC
   cd AgentPoC
   ```

2. **Create Virtual Environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install anthropic python-dotenv requests beautifulsoup4 mcp
   ```

4. **Environment Variables**:
   Create a `.env` file:
   ```bash
   ANTHROPIC_API_KEY=your_claude_api_key_here
   OPENWEATHERMAP_API_KEY=your_openweather_api_key_here  # Optional for weather tool
   ```

5. **Run the Agent**:
   ```bash
   python agent.py
   ```

## What I Learned About MCPs

The Fly.io article mentions that MCPs aren't as useful as they seem, and after this experience I agree, at least when it comes to building your own agent. This is mainly because tools follow a 
pattern that I use everyday, writing functions. When you want to use MCP and you're not using a client that already supports it, you're forced to write all the code to run and support the server. From my simple test 
of implementing the `fetch_url` tool in comparison with implementing the `mcp-server-fetch`, I found the former much easier to write and understand. Truthfully I got over my skis with the MCP and 
had to have Claude Code help me get it working. Where as with the function-based approach, I was able to write it on my own in a few minutes. This is not to say that MCPs don't have a place, there 
are 
some things about them that are really useful.

**MCP Advantages**:
- They provide a standardized protocol for tool integration, which makes it easy to add tools once you have the framework in place. And this shared protocol means you can benefit from using an 
  ecosystem of tools developed by others
- If you are using a client that already supports them (Claude Code, VS Code extensions), you add the config and it "just" works
- In the case of the url fetch, they handle lots of the complexity for you. For example, they automatically handle things like robots.txt compliance and errors, where as if you write a function-based tool 
  you 
  have to handle that yourself
- They offer support for multiple languages, so you can use tools written in other languages, while you develop your agent in the language of your choice

One other interesting thing I [read about MCPs](https://mariozechner.at/posts/2025-11-02-what-if-you-dont-need-mcp/) during this project was their impact on context length. When you use MCPs you 
pull a list of all the tools available for that server. Some of these servers can have a lot of tools (many that you don't need), and this can increase the context length significantly. Compare 
this to native tools where you only need to provide the agent with a name, description, and input schema, and only for the tools you actually need.

**Comparison of Native Tools and MCP Tools**:

| Aspect | Native Tools | MCP Tools                                 |
|--------|--------------|-------------------------------------------|
| Implementation | Direct Python functions | External server process                   |
| Setup | Define function + schema | Start server, manage session              |
| Performance | Instant execution | Overhead from managing multiple processes |
| Capabilities | Limited to Python | Any language, sandboxed                   |
| Error handling | Simple try/catch | Network/process errors                    |
| Best for | Simple operations | Complex/isolated operations               |

## Key Insights

1. Agents are simpler than expected, just a loop with context management
2. Context engineering is a form of programming, how you structure conversation history matters
3. Tools are easy to add, once you have the framework, new tools take minutes
4. MCPs add complexity, they provide a lot of tools with ease, but only after you build out the server support

## License

This project is open source and available under the [MIT License](LICENSE).
