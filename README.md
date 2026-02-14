# MP4 to GIF Converter

A fast Streamlit app that converts uploaded MP4 (or MOV) videos into a **10-second**, **size-optimized** GIF using **FFmpeg** (no MoviePy — much faster).

## Features

- **Fast:** Uses FFmpeg directly (no Python video decoding)
- Upload MP4/MOV → first 10 seconds → GIF (480px wide, 10 FPS)
- **Fast mode** (default): one-pass, quickest conversion
- **Quality mode** (uncheck fast): two-pass palette for smaller file size
- Preview and download the result

## Setup

```bash
cd gifconverter
python3 -m venv .venv
source .venv/bin/activate   # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**Note:** The app uses [FFmpeg](https://ffmpeg.org/) for conversion. Ensure it is installed and on your PATH.

- **macOS:** `brew install ffmpeg`
- **Ubuntu/Debian:** `sudo apt install ffmpeg`

## Run

```bash
streamlit run app.py
```

Open the URL shown in the terminal (usually http://localhost:8501), upload an MP4, and download your GIF.
