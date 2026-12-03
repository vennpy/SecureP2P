
import streamlit as st
from storage import initialize_database, get_all_messages
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="SecureP2P",
    page_icon="🔐",
    layout="wide"
)

# Initialize database
initialize_database()

# Custom styling
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
    }

    .main-title {
        font-size: 32px;
        font-weight: 700;
        color: #ffffff;
        margin-bottom: 0;
    }

    .subtitle {
        color: #9ca3af;
        font-size: 14px;
    }

    .security-warning {
        background-color: #3b2615;
        border: 1px solid #a16207;
        border-radius: 10px;
        padding: 12px;
        color: #fbbf24;
        margin-top: 15px;
        margin-bottom: 20px;
    }

    .status-card {
        background-color: #191f2a;
        border: 1px solid #303846;
        border-radius: 12px;
        padding: 15px;
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown("## 🔐 SecureP2P")
    st.caption("Decentralized messaging")

    st.divider()

    st.markdown("### Connection")
    st.markdown("🔴 **Disconnected**")
    st.caption("Streamlit networking integration pending")

    st.divider()

    st.markdown("### Security")
    st.markdown("🟠 **NOT SECURE**")
    st.caption("Plaintext TCP. No encryption or authentication.")

    st.divider()

    st.markdown("### About")
    st.caption(
        "SecureP2P is a peer-to-peer messaging "
        "prototype designed around direct communication "
        "and local message storage."
    )

# Main heading
st.markdown(
    '<p class="main-title">SecureP2P</p>',
    unsafe_allow_html=True
)

st.markdown(
    '<p class="subtitle">Private communication, directly between peers.</p>',
    unsafe_allow_html=True
)

# Security warning
st.markdown("""
<div class="security-warning">
    ⚠️ <b>Development mode:</b> Encryption and authentication
    are not implemented yet. Do not send sensitive information.
</div>
""", unsafe_allow_html=True)

# Main layout
chat_column, info_column = st.columns([2.5, 1])

with chat_column:
    st.markdown("### 💬 Conversation")
    st.caption("Locally stored message history")

    messages = get_all_messages()

    if not messages:
        st.info("No messages saved yet. Your conversation will appear here.")
    else:
        for message in messages:
            message_id, direction, peer, content, timestamp = message

            try:
                formatted_time = datetime.fromisoformat(
                    timestamp
                ).astimezone().strftime("%d %b %Y, %I:%M %p")
            except ValueError:
                formatted_time = timestamp

            role = "user" if direction == "sent" else "assistant"

            with st.chat_message(role):
                if direction == "sent":
                    st.markdown(f"**You**")
                else:
                    st.markdown(f"**{peer}**")

                st.write(content)
                st.caption(formatted_time)

    st.divider()

    st.chat_input(
        "Messaging will be enabled after network integration...",
        disabled=True
    )

with info_column:
    st.markdown("### 📡 Peer information")

    st.markdown("""
    <div class="status-card">
        <p style="color:#9ca3af; margin:0;">Connection status</p>
        <h3 style="color:#f87171; margin:5px 0;">Disconnected</h3>
        <p style="color:#9ca3af; font-size:13px; margin:0;">
            Waiting for network integration
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="status-card">
        <p style="color:#9ca3af; margin:0;">Storage</p>
        <h3 style="color:#4ade80; margin:5px 0;">SQLite</h3>
        <p style="color:#9ca3af; font-size:13px; margin:0;">
            Local message history enabled
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="status-card">
        <p style="color:#9ca3af; margin:0;">Encryption</p>
        <h3 style="color:#fbbf24; margin:5px 0;">Pending</h3>
        <p style="color:#9ca3af; font-size:13px; margin:0;">
            SSH integration not implemented
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("### 📊 Statistics")
    st.metric("Stored messages", len(messages))

    sent_count = sum(1 for m in messages if m[1] == "sent")
    received_count = sum(1 for m in messages if m[1] == "received")

    st.metric("Sent", sent_count)
    st.metric("Received", received_count)
