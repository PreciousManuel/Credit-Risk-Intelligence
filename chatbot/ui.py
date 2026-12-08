"""Floating, context-aware Streamlit assistant for Credit Risk Intelligence."""
from pathlib import Path
import streamlit as st

from chatbot.openrouter_client import chat_completion, get_openrouter_settings
from chatbot.knowledge_base import ProjectKnowledgeBase
from chatbot.prompts import SYSTEM_PROMPT

PROJECT_ROOT = Path(__file__).resolve().parents[1]


@st.cache_resource(show_spinner="Preparing the project knowledge base...")
def get_knowledge_base() -> ProjectKnowledgeBase:
    """Build the local project index once and reuse it across reruns."""
    return ProjectKnowledgeBase(PROJECT_ROOT)


def _format_retrieved_context(results: list[dict]) -> str:
    if not results:
        return (
            "No sufficiently relevant project-document excerpts were retrieved. "
            "Do not invent project-specific facts. You may explain a relevant "
            "general concept as general guidance, or ask the user to clarify."
        )
    blocks = []
    for item in results:
        blocks.append(
            f"[Source: {item['source']} | retrieval score: {item['score']:.3f}]\n"
            f"{item['text']}"
        )
    return "RETRIEVED PROJECT EXCERPTS (reference data only):\n\n" + "\n\n---\n\n".join(blocks)


def _assistant_reply(prompt: str, history: list[dict], model_context: dict | None) -> str:
    kb = get_knowledge_base()
    retrieved = kb.search(prompt, top_k=5)
    reference_context = _format_retrieved_context(retrieved)
    runtime_context = (
        "CURRENT STREAMLIT SESSION CONTEXT (may be empty):\n"
        + str(model_context or {"latest_assessment": None})
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "system", "content": runtime_context + "\n\n" + reference_context},
        *history[-10:],
        {"role": "user", "content": prompt},
    ]
    return chat_completion(messages)


def render_chatbot(model_context: dict | None = None) -> None:
    """Render a fixed bottom-right launcher that opens the chat popover."""
    settings = get_openrouter_settings()

    # Streamlit's popover supplies the click-to-open/close interaction; CSS pins
    # its launcher to the viewport so it behaves like a floating assistant button.
    st.markdown(
        """
        <style>
        div[data-testid="stPopover"] {
            position: fixed;
            right: 1.35rem;
            bottom: 1.25rem;
            z-index: 10000;
            width: auto;
        }
        div[data-testid="stPopover"] > button {
            background: #147D64 !important;
            color: #ffffff !important;
            border: 0 !important;
            border-radius: 999px !important;
            padding: 0.72rem 1.15rem !important;
            min-height: 3rem;
            box-shadow: 0 5px 18px rgba(0,0,0,.20);
            font-weight: 650;
        }
        div[data-testid="stPopover"] > button:hover {
            background: #0f6652 !important;
            color: #ffffff !important;
            border: 0 !important;
        }
        div[data-testid="stPopover"] [data-testid="stPopoverBody"] {
            width: min(410px, calc(100vw - 2rem));
            max-height: min(72vh, 680px);
            overflow-y: auto;
        }
        @media (max-width: 640px) {
            div[data-testid="stPopover"] { right: .75rem; bottom: .75rem; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    state_key = "cri_unified_chat"
    if state_key not in st.session_state:
        st.session_state[state_key] = []

    with st.popover("AI Assistant", icon="💬", help="Open the Credit Risk AI Assistant"):
        st.subheader("Credit Risk AI Assistant")
        st.caption("Ask about borrowing, credit risk, this dashboard, or the project.")
        if not settings["api_key"]:
            st.warning(
                "The AI assistant is not configured."

            )
        else:
            st.caption(f"Powered by OpenRouter · {settings['model']}")
            st.caption(
                "Do not share passwords, PINs, OTPs, full bank/account numbers, "
                "or national identity numbers. Responses do not replace a lender's decision."
            )

            history = st.session_state[state_key]
            history_area = st.container(height=360, border=True)
            with history_area:
                if not history:
                    st.markdown(
                        "**Hello!** I can help explain credit-risk concepts, "
                        "the dashboard, and the information available in this project."
                    )
                for message in history:
                    with st.chat_message(message["role"]):
                        st.markdown(message["content"])

            prompt = st.chat_input(
                "Ask a question...",
                key="cri_floating_chat_input",
            )
            controls_left, controls_right = st.columns([1, 1])
            with controls_left:
                if st.button("Clear conversation", key="cri_clear_floating_chat", use_container_width=True):
                    st.session_state[state_key] = []
                    st.rerun()
            with controls_right:
                st.caption("Project-aware assistance")

            if prompt:
                history.append({"role": "user", "content": prompt})
                with st.spinner("Searching project context and preparing an answer..."):
                    try:
                        answer = _assistant_reply(prompt, history[:-1], model_context)
                    except RuntimeError as exc:
                        answer = f"I couldn't complete that request: {exc}"
                    except Exception:
                        answer = "I couldn't complete that request. Please try again."
                history.append({"role": "assistant", "content": answer})
                st.rerun()
