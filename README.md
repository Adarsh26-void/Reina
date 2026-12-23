# Reina
Offline AI companion on Android (Termux) using Flask + Ollama (qwen2.5:3b).

## Features
- Local LLM (no API keys)
- Dark-mode PWA with animated moods
- Mute/Unmute reactions & toasts

## Tested On
- Dimensity 6100+, 8 GB RAM
- Model: qwen2.5:3b

## Quick Start
pip install flask
ollama pull qwen2.5:3b
ollama serve > /dev/null 2>&1 &
python app.py
