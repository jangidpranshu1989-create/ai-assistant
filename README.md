# NOVA AI Assistant

A personal AI assistant that runs on an Android phone through Termux. NOVA has a web chat UI with accounts and history, and a lightweight Android launcher app that opens it. It answers questions, opens apps and websites, and runs quick utilities like weather, crypto prices and maths.

## Features

- **Chat assistant** with conversations, message history and favourite commands
- **Device actions through Termux:** open apps and websites and run system commands
- **Built-in tools:** weather, crypto prices, a maths evaluator, facts and translations
- **Accounts:** register, log in and log out with session tokens, a profile and settings (appearance, notifications, privacy)
- **File browser** for the assistant's working folder
- **Android launcher app** (`MainActivity.java`) built without Gradle using `build_apk.sh`

## Tech stack

Python 3, Flask, flask-cors, SQLite and python-dotenv. The Android launcher is written in Java and built with `aapt`, `dx` and `apksigner` on device.

## Project structure

| File | Purpose |
| --- | --- |
| `app.py` | Main Flask app: auth, chat, conversations, favourites, settings and files API |
| `assistant_web.py`, `agent_web.py`, `web_agent.py` | Earlier and alternative assistant and agent UIs |
| `upgrade_to_cloud.py` | Helper that moves the assistant to a cloud LLM backend |
| `MainActivity.java`, `AndroidManifest.xml`, `build_apk.sh` | Android launcher app |

## API

`POST /api/auth/register`, `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/user`, `PUT /api/profile/update`, `GET|PUT /api/settings`, `POST /api/chat/send`, `GET /api/conversations`, `GET /api/conversations/<id>/messages`, `GET /api/favorites`, `POST /api/favorites/add`, `GET /api/files`

## Run in Termux

```bash
pkg install python git
git clone https://github.com/jangidpranshu1989-create/ai-assistant.git
cd ai-assistant
pip install flask flask-cors python-dotenv
python app.py          # open the printed localhost URL in your browser
```

Optional: run `bash build_apk.sh` to build the launcher APK on the device.
