
import uuid

from agent import get_agent
from tools import set_current_thread_id
from langchain_core.messages import HumanMessage
from database import init_db

# Initialize database
init_db()

# Load agent
agent = get_agent("gpt-4o-mini")

# Use a new thread ID for this diagnostic test.
# In production, use a persistent ID per user/conversation.
thread_id = str(uuid.uuid4())

config = {
    "configurable": {
        "thread_id": thread_id
    }
}

# Make memory tools use the same thread
set_current_thread_id(thread_id)

print(f"Thread ID: {thread_id}")
print("AleGPT is running...\n")

inputs = {
    "messages": [
        HumanMessage(content="what is my name?")
    ]
}

for message_chunk, metadata in agent.stream(
    inputs,
    config=config,
    stream_mode="messages"
):
    if message_chunk.content:
        print(message_chunk.content, end="", flush=True)

print("\n")
