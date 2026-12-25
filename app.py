import os
import tempfile
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

# Load .env BEFORE importing core modules, because they may read keys on import.
load_dotenv()

from utils.audio_processor import process_input
from core.transcriber import transcribe_all
from core.summarize import summarize, generate_title
from core.extractor import extract_action_items, extract_key_decisions, extract_questions
from core.rag_engine import build_rag_chain, ask_question

st.set_page_config(page_title="AI Video Assistant", page_icon="🎬", layout="wide")

st.session_state.setdefault("result", None)
st.session_state.setdefault("chat", [])


def safe_error(error):
    """Return the error message with any API keys or tokens hidden."""
    message = str(error)
    for name, value in os.environ.items():
        if value and any(word in name for word in ("KEY", "TOKEN", "SECRET")):
            message = message.replace(value, "[hidden]")
    return message


def show(content):
    """Display text, or a list as bullet points."""
    if isinstance(content, list):
        content = "\n".join(f"- {item}" for item in content)
    st.markdown(content or "Nothing found.")


def save_upload(uploaded):
    """Save an uploaded file to disk, because process_input needs a file path."""
    folder = Path("downloades") / "uploads"
    folder.mkdir(parents=True, exist_ok=True)
    folder = Path(tempfile.mkdtemp(dir=folder))  # new folder, so names never clash
    path = folder / Path(uploaded.name).name
    path.write_bytes(uploaded.getbuffer())
    return str(path)


def process_video(source, language):
    """Run your pipeline and return the results, showing progress."""
    with st.status("Processing video...", expanded=True) as status:
        bar = st.progress(0)
        try:
            st.write("Extracting audio")
            chunks = process_input(source)
            bar.progress(20)

            st.write("Transcribing (this is usually the slowest step)")
            transcript = transcribe_all(chunks, language)
            if not transcript.strip():
                raise ValueError("The transcript is empty. Check that the video has speech.")
            bar.progress(50)
        except Exception as error:
            status.update(label="Processing failed", state="error")
            st.error(safe_error(error))
            return None

        result = {"transcript": transcript}
        failed = []
        # If one of these steps fails, the others still run.
        steps = [
            ("title", "Writing the title", generate_title),
            ("summary", "Summarizing", summarize),
            ("actions", "Finding action items", extract_action_items),
            ("decisions", "Finding key decisions", extract_key_decisions),
            ("questions", "Finding open questions", extract_questions),
            ("rag", "Preparing the chat", build_rag_chain),
        ]
        for number, (key, label, function) in enumerate(steps, start=1):
            st.write(label)
            try:
                result[key] = function(transcript)
            except Exception as error:
                result[key] = None
                failed.append(label)
                st.warning(f"{label} failed: {safe_error(error)}")
            bar.progress(50 + number * 50 // len(steps))

        status.update(
            label="Finished with some errors" if failed else "Video processed",
            state="error" if failed else "complete",
            expanded=bool(failed),
        )
    return result


with st.sidebar:
    st.header("Your video")
    input_type = st.radio("Input type", ["YouTube URL", "Upload file"])
    url, uploaded = "", None
    if input_type == "YouTube URL":
        url = st.text_input("YouTube URL", placeholder="https://www.youtube.com/watch?v=...").strip()
    else:
        uploaded = st.file_uploader(
            "Audio or video file",
            type=["mp3", "wav", "m4a", "aac", "flac", "ogg", "mp4", "mkv", "mov", "avi", "webm"],
        )
    language = st.selectbox(
        "Language", ["english", "hinglish"], format_func=str.title,
        help="Choose Hinglish for Hindi or mixed Hindi-English speech.",
    )
    run = st.button("Process Video", type="primary", use_container_width=True)

st.title("🎬 AI Video Assistant")
st.caption("Turn a video or meeting into a summary, action items and a chat.")

if run:
    if input_type == "YouTube URL" and not url.startswith(("https://", "http://")):
        st.error("Enter a full YouTube URL that starts with https://")
    elif input_type == "Upload file" and uploaded is None:
        st.error("Upload an audio or video file first.")
    else:
        # Clear the previous video's results and chat.
        st.session_state.result = None
        st.session_state.chat = []
        try:
            source = url if input_type == "YouTube URL" else save_upload(uploaded)
            st.session_state.result = process_video(source, language)
        except OSError as error:
            st.error(f"Could not save the file: {safe_error(error)}")

result = st.session_state.result
if result is None:
    st.info("Add a YouTube URL or upload a file in the sidebar, then click Process Video.")
    st.stop()

st.header(result["title"] or "Untitled video")

tabs = st.tabs(["Summary", "Transcript", "Action Items", "Key Decisions", "Open Questions", "Chat with Video"])

with tabs[0]:
    show(result["summary"])
with tabs[1]:
    st.download_button("Download transcript", result["transcript"], "transcript.txt")
    with st.container(height=400):
        st.text(result["transcript"])
with tabs[2]:
    show(result["actions"])
with tabs[3]:
    show(result["decisions"])
with tabs[4]:
    show(result["questions"])
with tabs[5]:
    if result["rag"] is None:
        st.warning("Chat is unavailable for this video. Try processing it again.")
    else:
        history = st.container(height=400)
        for message in st.session_state.chat:
            history.chat_message(message["role"]).markdown(message["content"])

        question = st.chat_input("Ask a question about this video")
        if question:
            history.chat_message("user").markdown(question)
            with history.chat_message("assistant"):
                try:
                    with st.spinner("Thinking..."):
                        answer = ask_question(result["rag"], question)
                    st.markdown(answer)
                    st.session_state.chat += [
                        {"role": "user", "content": question},
                        {"role": "assistant", "content": answer},
                    ]
                except Exception as error:
                    st.error(f"Could not answer: {safe_error(error)}")
