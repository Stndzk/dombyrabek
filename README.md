# 🎵 Dombyra Tablature Generator

A full-stack web application that converts music (MP3, MIDI, YouTube) into playable dombyra tablature using AI-powered source separation and pitch transcription.

---

## Architecture

```
dombyra-tab/
├── backend/                    # Python + FastAPI
│   ├── main.py                 # FastAPI entry point
│   ├── config.py               # Global config & constants
│   ├── requirements.txt
│   ├── api/
│   │   └── routes.py           # All API route handlers
│   ├── transcription/
│   │   └── transcriber.py      # Basic Pitch transcription
│   ├── separation/
│   │   └── separator.py        # Demucs source separation
│   ├── mapping/
│   │   └── mapper.py           # Note → dombyra string/fret mapping
│   ├── optimization/
│   │   └── optimizer.py        # DP fingering optimization
│   ├── rendering/
│   │   └── renderer.py         # Tab text + PDF rendering
│   └── storage/
│       └── library.py          # Song library management
└── frontend/                   # React
    ├── index.html
    ├── package.json
    └── src/
        ├── App.jsx
        ├── components/
        │   ├── InputPanel.jsx
        │   ├── FretboardVisualizer.jsx
        │   ├── TabDisplay.jsx
        │   ├── PlaybackControls.jsx
        │   ├── TransposeControl.jsx
        │   ├── ModeSelector.jsx
        │   ├── SongLibrary.jsx
        │   └── WarningBanner.jsx
        ├── hooks/
        │   ├── useWebAudio.js
        │   └── useProcessing.js
        └── utils/
            ├── tabParser.js
            └── audioEngine.js
```

---

## System Requirements

- Python 3.9+
- Node.js 18+
- ffmpeg (for audio processing)
- 8GB+ RAM (Demucs needs ~4GB)
- GPU optional but recommended for Demucs

---

## Installation

### 1. Clone & enter project

```bash
git clone <repo>
cd dombyra-tab
```

### 2. Backend setup

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# Install Python dependencies
pip install -r requirements.txt

# Install ffmpeg (required for audio)
# macOS:
brew install ffmpeg
# Ubuntu/Debian:
sudo apt install ffmpeg
# Windows: https://ffmpeg.org/download.html

# Demucs will auto-download its model (~1.5GB) on first use
# Basic Pitch model also auto-downloads on first use

# Create storage directories
mkdir -p uploads outputs library
```

### 3. Frontend setup

```bash
cd ../frontend
npm install
```

---

## Running the Application

### Start backend (from `/backend`):

```bash
source venv/bin/activate
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### Start frontend (from `/frontend`):

```bash
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/upload` | Upload MP3/MIDI file |
| POST | `/youtube` | Process YouTube URL |
| POST | `/process` | Run full pipeline |
| GET | `/library` | List saved songs |
| GET | `/library/{id}` | Get song tablature |
| DELETE | `/library/{id}` | Delete song |
| GET | `/export/pdf/{id}` | Download PDF |
| GET | `/export/txt/{id}` | Download plain text tab |
| GET | `/status/{job_id}` | Check processing status |

---

## Dombyra Tuning Reference

| String | Standard | Min | Max |
|--------|----------|-----|-----|
| Upper (string 1) | D3 | A2 | B3 |
| Lower (string 2) | G3 | D3 | E4 |

---

## Processing Modes

| Mode | Description |
|------|-------------|
| **Solo Melody** | Single string only, highest fidelity to melody |
| **Beginner** | Minimize shifts, prefer open strings |
| **Traditional** | Bias toward lower string melody |
| **Full Transcription** | Allow chords on both strings |

---

## Notes on Performance

- First run downloads Demucs models (~1.5GB)
- Processing a 3-minute song takes ~2-5 minutes on CPU, ~30s on GPU
- MIDI input skips separation step (much faster)
- YouTube download requires working internet connection
