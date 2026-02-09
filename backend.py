 # ============================
# backend.py
# ============================


import os
import uuid
import sqlite3
from typing import TypedDict, Annotated

from dotenv import load_dotenv
from google import genai

from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.checkpoint.sqlite import SqliteSaver

from langchain_core.messages import BaseMessage, HumanMessage, AIMessage





# ============================
# ENV / GEMINI
# ============================
load_dotenv()

client = genai.Client(
    api_key=os.getenv("GOOGLE_API_KEY")
)

MODEL = "models/gemini-flash-lite-latest"






# ============================
# DATABASE
# ============================
DB_PATH = "chatbot.db"
conn = sqlite3.connect(DB_PATH, check_same_thread=False)
cursor = conn.cursor()

# USERS TABLE 
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id TEXT PRIMARY KEY,
    email TEXT UNIQUE,
    password_hash TEXT,
    is_verified INTEGER
)
""")

# THREADS TABLE
cursor.execute("""
CREATE TABLE IF NOT EXISTS threads (
    thread_id TEXT PRIMARY KEY,
    user_id TEXT,
    title TEXT
)
""")
conn.commit()






# ============================
# THREAD HELPERS (USER SCOPED)
# ============================

def new_thread() -> str:
    return str(uuid.uuid4())[:8]

def save_thread(thread_id: str, user_id: str, title: str):
    cursor.execute(
        "INSERT OR IGNORE INTO threads (thread_id, user_id, title) VALUES (?, ?, ?)",
        (thread_id, user_id, title)
    )
    conn.commit()

def load_threads(user_id: str):
    cursor.execute(
        "SELECT thread_id, title FROM threads WHERE user_id=? ORDER BY rowid DESC",
        (user_id,)
    )
    return cursor.fetchall()

def search_threads(user_id: str, query: str):
    cursor.execute(
        """
        SELECT thread_id, title
        FROM threads
        WHERE user_id=? AND title LIKE ?
        ORDER BY rowid DESC
        """,
        (user_id, f"%{query}%")
    )
    return cursor.fetchall()

def rename_thread(thread_id: str, new_title: str):
    cursor.execute(
        "UPDATE threads SET title=? WHERE thread_id=?",
        (new_title, thread_id)
    )
    conn.commit()

def delete_thread(thread_id: str):
    cursor.execute("DELETE FROM threads WHERE thread_id=?", (thread_id,))
    cursor.execute("DELETE FROM checkpoints WHERE thread_id=?", (thread_id,))
    conn.commit()





# ============================
# LANGGRAPH
# ============================

class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]

def chat_node(state: ChatState):
    user_msg = state["messages"][-1].content

    response = client.models.generate_content(
        model=MODEL,
        contents=user_msg
    )

    return {"messages": [AIMessage(content=response.text)]}

checkpointer = SqliteSaver(conn)

graph = StateGraph(ChatState)
graph.add_node("chat", chat_node)
graph.add_edge(START, "chat")
graph.add_edge("chat", END)

chatbot = graph.compile(checkpointer=checkpointer)





# ============================
# LOAD OLD MESSAGES
# ============================

def load_messages_for_thread(thread_id: str):
    checkpoint = checkpointer.get(
        {"configurable": {"thread_id": thread_id}}
    )

    if not checkpoint:
        return []

    state = checkpoint["channel_values"]
    messages = state.get("messages", [])

    ui_messages = []
    for m in messages:
        if isinstance(m, HumanMessage):
            ui_messages.append({"role": "user", "content": m.content})
        elif isinstance(m, AIMessage):
            ui_messages.append({"role": "assistant", "content": m.content})

    return ui_messages
