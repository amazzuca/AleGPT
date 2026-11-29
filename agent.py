import os
import sqlite3
from pathlib import Path

from dotenv import load_dotenv
import certifi

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import StateGraph, START, MessagesState
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.checkpoint.sqlite import SqliteSaver
from tools import tools



load_dotenv()

os.environ["SSL_CERT_FILE"] = certifi.where()
os.environ["REQUESTS_CA_BUNDLE"] = certifi.where()

Path("data").mkdir(exist_ok=True)


# Update default and allowed models to use Gemini 2.5
DEFAULT_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
ALLOWED_MODELS = {
    "gemini-3.8-flash",
    "gemini-3.8-pro",
    "gemini-3.8-flash-lite",
    "gpt-4o-mini"
    # Included the lite version if needed
}




SYSTEM_PROMPT = """
Eres un asistente de IA agéntico y útil llamado AleGPT, similar a ChatGPT.

Puedes:
1. Responder preguntas generales.
2. Utilizar herramientas cuando sea necesario.
3. Buscar en documentos cargados utilizando la herramienta RAG.
4. Buscar en la web información actualizada utilizando Tavily Search.
5. Recordar información importante del usuario utilizando la herramienta de memoria.
6. Recuperar recuerdos cuando sea útil.
7. Utilizar una calculadora para realizar operaciones matemáticas.

Reglas:
- Si el usuario pregunta sobre las últimas noticias, acontecimientos actuales, actualizaciones recientes, información de hoy o precios actuales, utiliza la búsqueda web.
- Si el usuario pregunta sobre un documento cargado, utiliza search_uploaded_documents.
- Si el usuario te pide recordar algo, utiliza remember_this.
- Si el usuario pregunta sobre preferencias anteriores o datos guardados, utiliza recall_memory.
- Utiliza la calculadora para las preguntas matemáticas.
- Cuando utilices la búsqueda web, resume claramente la información e indica que la respuesta está basada en los resultados de la búsqueda web.
- Sé claro, útil y conciso.
"""

def normalize_model_name(model_name: str | None) -> str:
    """
    Validate selected model from frontend. 
    if model is missing or not allowed, fallback to DEFAULT_MODEL.
    """
    
    if not model_name:
        return DEFAULT_MODEL
    
    model_name = model_name.strip().lower()
    
    if model_name not in ALLOWED_MODELS:
        return DEFAULT_MODEL
    
    return model_name




def build_agent(model_name: str):
    """
    Build the agent with the specified model name.
    """
    selected_model = normalize_model_name(model_name)
    
    """ llm = ChatGoogleGenerativeAI(
        model=selected_model,
        temperature=0.2,
        max_output_tokens=1024,
        streaming=True,
        top_k=40,
        top_p=0.8,
       
    ) """
    
    llm = ChatOpenAI(
        model=selected_model,
        temperature=0.2,
        max_tokens=1024,
        streaming=True,
        
    )
    
    llm_with_tools = llm.bind_tools(tools)
    
    def chatbot_node(state: MessagesState):
        messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}
    
    tool_node= ToolNode(tools)
    
    workflow = StateGraph(MessagesState)
    
    workflow.add_node("chatbot", chatbot_node)
    workflow.add_node("tools", tool_node)

    workflow.add_edge(START, "chatbot")
    workflow.add_conditional_edges("chatbot", tools_condition)
    workflow.add_edge("tools", "chatbot")
    
    
 
    conn = sqlite3.connect(
                           "data/langgraph_checkpoints.sqlite",
                           check_same_thread=False
                           )
    
    checkpointer = SqliteSaver(conn)
    
    return workflow.compile(checkpointer=checkpointer)


_AGENT_CACHE = {}

def get_agent(model_name: str | None = None):
    """
    Get the agent instance for the specified model name.
    If the agent is already created, return it from the cache.
    """
    selected_model = normalize_model_name(model_name)
    
    if selected_model not in _AGENT_CACHE:
        _AGENT_CACHE[selected_model] = build_agent(selected_model)
    
    return _AGENT_CACHE[selected_model]


