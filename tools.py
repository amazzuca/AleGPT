import math
from dotenv import load_dotenv
from langchain_core.tools import tool
from langchain_tavily import TavilySearch
from database import save_memory, search_memory
from rag import retrieve_from_rag



load_dotenv()

CURRENT_THREAD_ID = "default"

def set_current_thread_id(thread_id: str):
    global CURRENT_THREAD_ID
    CURRENT_THREAD_ID = thread_id

web_search_tool = TavilySearch(
    max_results=5,
    topic="general",
    search_depth="advanced"
)

@tool
def calculator(expression: str) -> str:
    """
    A simple calculator tool that evaluates mathematical expressions.
    Input should be a valid mathematical expression as a string, e.g., "2 + 2" or "sqrt(16)" or
    10 * 5
    """
    try:
        allowed = {
            "math": math,
            "abs": abs,
            "round": round,
            "pow": pow,
            "sqrt": math.sqrt,
            "min": min,
            "max": max,
            "sum": sum,
        }
        # Evaluate the expression safely
        result = eval(expression, {"__builtins__": {}}, allowed)
        return str(result)
    except Exception as e:
        return f"Calculation error: {str(e)}"
    
@tool
def remember_this(memory: str) -> str:
    """
    Save an important user preference or fact into long-term memory.
    Use this when the user asks you to remember something for future reference.
    """
    return save_memory(thread_id=CURRENT_THREAD_ID, memory=memory)

@tool
def search_uploaded_documents(query: str) -> str:
    """
    Search the uploaded documents for the current thread based on the provided query.
    use this when the user asks about uploaded PDFs, DOCX, TXT, MD, PY, or CSV files.
    """
    return retrieve_from_rag(
        query=query,
        thread_id=CURRENT_THREAD_ID)


    
@tool
def recall_memory(query: str) -> str:
    """
    Search the long-term memory for the current thread based on the provided query.
    """
    return search_memory(thread_id=CURRENT_THREAD_ID, query=query)




tools = [
    calculator,
    remember_this,
    recall_memory,
    search_uploaded_documents,
    web_search_tool
]