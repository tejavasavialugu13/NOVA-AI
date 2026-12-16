# NOVA AI — Updated Local Personal Assistant

NOVA (New Open Versatile Assistant) is a local-first personal AI assistant using Flask, SQLite, Ollama and an optional ElevenLabs voice.

## Included features

- Ollama chat using `gemma3:4b`
- Conversation history, new chats, restore and delete
- SQLite persistence for chats, messages, memories and uploaded document text
- Memory manager with categories and duplicate detection
- Automatic language detection and manual English, Telugu, Hindi, Tamil, Kannada and Malayalam selection
- PDF and DOCX upload, text extraction and selected-document context
- ElevenLabs speech generation using the configured Anant voice
- Browser microphone input (browser support and permissions required)
- TXT export and browser print-to-PDF export
- Responsive dark interface

## Project layout

```text
NOVA-AI/
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── requirements.txt
│   ├── .env
│   └── venv/
├── frontend/
│   └── index.html
├── database/
│   └── nova.db
├── .gitignore
└── README.md