# Interview Copilot

A local-first Windows desktop app for indexing professional documents and answering questions with evidence from them.

## Features

- Electron + React + TypeScript desktop interface with Dashboard, My Knowledge, Projects, AI Assistant, and Settings.
- FastAPI service backed by SQLite and FTS5 full-text search.
- PDF, DOCX, TXT, and Markdown ingestion with overlapping chunks and page metadata when available.
- Duplicate detection, deletion, project assignment, conversation history, retrieved source references, and Gemini answer generation through `GEMINI_API_KEY`.
- Without a Gemini key, upload, search, source inspection, and the desktop app still work; chat returns evidence and explains that generation is unconfigured.

## Requirements

- Windows 10/11, Python 3.12+, Node.js 22.12+, npm.
- Gemini API key is optional, configured only in the backend environment.

## Setup (PowerShell)

```powershell
cd "C:\path\to\interview-copilot"
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip
& .\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
# Optional: edit .env and set GEMINI_API_KEY=your-key
$env:INTERVIEW_COPILOT_PYTHON = (Resolve-Path .\.venv\Scripts\python.exe).Path
npm.cmd install
npm.cmd run install:electron
npm.cmd run dev
```

The direct venv Python commands avoid requiring PowerShell script activation. `npm.cmd` avoids PowerShell's `npm.ps1` execution-policy restriction. The one-time Electron install command downloads the desktop runtime. The desktop app starts the local API at `http://127.0.0.1:8765`; backend can also be started separately with `.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8765`. API docs: `http://127.0.0.1:8765/docs`.

If Windows Application Control blocks the Electron executable, run the same React app in your browser instead: set `INTERVIEW_COPILOT_PYTHON` as above, run `npm.cmd run dev:browser`, then open `http://127.0.0.1:5173`. This starts the local backend and Vite renderer together.

## Gemini configuration

Put `GEMINI_API_KEY=...` in the root `.env` file. The key stays in the backend process and is never sent to the renderer. The provider uses Google's `gemini-2.5-flash` generateContent API. Restart the app after changing the key.

## Data and privacy

Files and the SQLite database live in the user's local application data directory (`%APPDATA%\InterviewCopilot`); the source file is not retained after ingestion. Deleting a document removes its database record, chunks, and FTS index entries. When Gemini is enabled, the question, recent conversation turns, and retrieved passages are sent to Google to generate a response. Do not upload documents you do not have the right to process.

## Development

```powershell
# backend
python -m pip install -r backend\requirements.txt
python -m pytest backend\tests -q

# frontend typecheck/build
npm run build
```

## Current limitations / next priorities

- Retrieval is lexical FTS5; the interface is modular for adding local semantic embeddings and hybrid ranking.
- Chat replies are not token-streamed. The conversation context is persisted and limited to recent turns.
- Project membership can be assigned at upload, and projects can be created; reassigning an existing document is a next UI improvement.
- Electron packaging/signing and installer creation are not configured yet.
- Next: add semantic retrieval, add document reassignment and richer project views, then package and sign Windows releases.

## Verification status

- Backend: `5 passed, 1 skipped`. The PDF extraction test is skipped on this workstation because Windows Application Control blocks the downloaded PyMuPDF native extension. The backend itself imports successfully, and TXT, DOCX, ingestion, FTS search, duplicate detection, deletion, and chat context tests pass.
- TypeScript: `npx tsc --noEmit` passes, and the Electron main-process TypeScript compiles.
- Frontend bundle: `npm.cmd run build` passes using Rollup's official WASM build, avoiding the native add-on blocked by Windows Application Control.
- Secrets: no API key is committed; `GEMINI_API_KEY` is read from the backend environment.
- Dependency audit: the refreshed npm dependency tree reports zero vulnerabilities.
