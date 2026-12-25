# AI Video Assistant with RAG

An AI-powered video assistant that processes YouTube videos and local audio/video files, converts speech into text, generates summaries, and extracts key information. It also provides an interactive chat feature to ask questions and get relevant answers from the video content.

The project uses Whisper, Google Gemini, Sarvam AI, LangChain, and ChromaDB for transcription, summarization, information extraction, and RAG-based question answering.

## 🚀 Features

- 🎥 YouTube and local audio/video support
- 🎙️ Speech-to-text using Whisper and Sarvam AI
- 🤖 AI-powered summarization using Gemini
- 📌 Extraction of action items and key decisions
- 🔍 RAG-based question answering
- 🗄️ Vector storage using ChromaDB
- 💻 Interactive Streamlit web application

## 📁 Project Structure

```text
VAIrag/
│
├── core/
│   ├── extractor.py
│   ├── rag_engine.py
│   ├── summarize.py
│   ├── transcriber.py
│   └── vector_score.py
│
├── utils/
│   └── audio_processor.py
│
├── app.py
├── main.py
├── requirement.txt
└── README.md
```
