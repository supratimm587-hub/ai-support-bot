import os
import requests
from bs4 import BeautifulSoup
import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="Custom AI Support Demo", page_icon="🤖")
st.title("🤖 Custom AI Customer Support Assistant")

# Sidebar for your API key and Prospect's URL
with st.sidebar:
    st.header("Demo Setup")
    api_key = st.text_input("Gemini API Key", type="password")
    target_url = st.text_input("Prospect Website URL", placeholder="https://example.com")
    train_btn = st.button("Train Bot on Website")

def scrape_website(url: str) -> str:
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url, headers=headers, timeout=10)
    soup = BeautifulSoup(response.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer"]):
        tag.decompose()
    text = " ".join(soup.stripped_strings)
    return text[:25000]  # Keeps within fast free-tier limits

if "site_context" not in st.session_state:
    st.session_state.site_context = ""
if "messages" not in st.session_state:
    st.session_state.messages = []

if train_btn and target_url:
    with st.spinner("Reading website data..."):
        try:
            st.session_state.site_context = scrape_website(target_url)
            st.session_state.messages = [
                {"role": "assistant", "content": f"Hi! I'm trained on {target_url}. How can I help you today?"}
            ]
            st.success("Bot ready for demo!")
        except Exception as e:
            st.error(f"Could not read site: {e}")

# Display chat history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Handle customer question
if prompt := st.chat_input("Ask a question about the business..."):
    if not api_key or not st.session_state.site_context:
        st.warning("Enter your API key and train the bot on a URL first.")
    else:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.write(prompt)

        system_rules = f"""
        You are a polite, helpful customer support agent for the business described below.
        Answer customer questions ONLY using the provided Website Content.
        If the answer is not in the content, say: "I don't have that exact detail right now, but if you share your email, our team will get back to you within an hour!"
        Keep answers short (2-3 sentences max).

        Website Content:
        {st.session_state.site_context}
        """

        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_rules,
                temperature=0.2,
            ),
        )

        reply = response.text
        st.session_state.messages.append({"role": "assistant", "content": reply})
        with st.chat_message("assistant"):
            st.write(reply)
