
# ==========================================
# streamlit_frontend.py  
# ==========================================



import streamlit as st
from langchain_core.messages import HumanMessage

from auth import signup_user, login_user
from backend import (
    chatbot,
    new_thread,
    save_thread,
    load_threads,
    search_threads,
    load_messages_for_thread,
    rename_thread,
    delete_thread,
)




# ==========================================

# PAGE CONFIG
# ==========================================

st.set_page_config(
    page_title="AI Chat with veer ",
    layout="wide",
)


# ==========================================
# SESSION DEFAULTS 
# ==========================================


if "user_id" not in st.session_state:
    # ✅ FIX: stable guest id
    st.session_state.user_id = "guest"

if "thread_id" not in st.session_state:
    # ❌ don't create thread immediately
    st.session_state.thread_id = None

if "messages" not in st.session_state:
    st.session_state.messages = []
    
    
    

# ==========================================
# TOP BAR
# ==========================================

l, c, r = st.columns([1, 6, 1])

with c:
    st.markdown(
        "<h2 style='text-align:center;'>💀🤬 LangGraph AI Chatbot 🤬💀</h2>",
        unsafe_allow_html=True
    )

with r:
    if st.session_state.user_id != "guest":
        if st.button("💀 Logout 💀"):
            st.session_state.clear()
            st.rerun()
    else:
        if st.button("☠ Login ☠"):
            st.session_state.show_login = True

st.divider()



# ==========================================
# LOGIN MODAL
#  ==========================================

if st.session_state.get("show_login"):
    st.subheader("☠ Login / Signup ☠")

    email = st.text_input("Email")
    password = st.text_input("Password", type="password")

    a, b, c = st.columns(3)

    with a:
        if st.button("Login"):
            ok, res = login_user(email, password)
            if ok:
                st.session_state.user_id = res
                st.session_state.show_login = False
                st.rerun()
            else:
                st.error(res)

    with b:
        if st.button("Signup"):
            ok, msg = signup_user(email, password)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    with c:
        if st.button("Continue as Guest"):
            st.session_state.user_id = "guest"
            st.session_state.show_login = False
            st.rerun()

    st.stop()



# ==========================================

# SIDEBAR 
# =========================================



with st.sidebar:
    st.subheader("💬 Chats")

    if st.button("➕ New Chat"):
        st.session_state.thread_id = new_thread()
        st.session_state.messages = []

    search_query = st.text_input("🔍 Search")

    user_id = st.session_state.user_id

    threads = (
        search_threads(user_id, search_query)
        if search_query else
        load_threads(user_id)
    )

    for tid, title in threads:
        row_l, row_r = st.columns([5, 1])




        # -------- OPEN CHAT --------
        with row_l:
            if st.button(title, key=f"open_{tid}"):
                st.session_state.thread_id = tid
                st.session_state.messages = load_messages_for_thread(tid)
                
                

        # -------- THREE DOT MENU --------
        with row_r:
            with st.popover(" ⋮"):
                # SHARE
                st.markdown(" 🚀 **Share** 🚀")
                st.code(tid)

                st.divider()

                # RENAME
                if st.button("🖋 Rename", key=f"rename_{tid}"):
                    st.session_state.rename_tid = tid
                    st.session_state.rename_val = title
                    st.rerun()

                # DELETE
                if st.button("🗑 Delete ❌", key=f"delete_{tid}"):
                    delete_thread(tid)

                    if st.session_state.thread_id == tid:
                        st.session_state.thread_id = new_thread()
                        st.session_state.messages = []

                    st.rerun()
                    
                    


# ==========================================
# RENAME MODAL
# ==========================================


if "rename_tid" in st.session_state:
    st.subheader(" 🖋 ")

    new_name = st.text_input(
        "New name",
        value=st.session_state.rename_val
    )

    x, y = st.columns(2)

    with x:
        if st.button("Save"):
            rename_thread(st.session_state.rename_tid, new_name)
            del st.session_state.rename_tid
            del st.session_state.rename_val
            st.rerun()

    with y:
        if st.button("Cancel"):
            del st.session_state.rename_tid
            del st.session_state.rename_val
            st.rerun()
            
            
            
            

# ==========================================
# CHAT MESSAGES
# ==========================================

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        
        
        
        

#  ==========================================
# INPUT
#  ==========================================

user_input = st.chat_input("Ask anything....")

if user_input:

    # create thread only when first message comes
    if st.session_state.thread_id is None:
        st.session_state.thread_id = new_thread()

    st.session_state.messages.append(
        {"role": "user", "content": user_input}
    )

    with st.chat_message("user"):
        st.markdown(user_input)

    # save title only once
    if len(st.session_state.messages) == 1:
        save_thread(
            st.session_state.thread_id,
            st.session_state.user_id,
            " ".join(user_input.split()[:5])
        )

    with st.chat_message("assistant"):
        placeholder = st.empty()
        reply = ""

        for chunk, _ in chatbot.stream(
            {"messages": [HumanMessage(content=user_input)]},
            config={"configurable": {"thread_id": st.session_state.thread_id}},
            stream_mode="messages",
        ):
            if hasattr(chunk, "content"):
                reply += chunk.content
                placeholder.markdown(reply + "▌")

        placeholder.markdown(reply)

    st.session_state.messages.append(
        {"role": "assistant", "content": reply}
    )
