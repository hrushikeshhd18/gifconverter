"""
MP4 to GIF Converter - Streamlit app (FFmpeg-based, fast).
Converts uploaded MP4 to a 10-second, size-optimized GIF.
"""

import shutil
import subprocess
import tempfile
from pathlib import Path

import streamlit as st

try:
    import imageio_ffmpeg
    _FFMPEG_BUNDLED = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    _FFMPEG_BUNDLED = None

# Target duration in seconds
GIF_DURATION_SEC = 10
MAX_WIDTH = 480
GIF_FPS = 10


def get_ffmpeg_path() -> str | None:
    """Use bundled ffmpeg (Streamlit Cloud) or system ffmpeg (local)."""
    if _FFMPEG_BUNDLED and Path(_FFMPEG_BUNDLED).exists():
        return _FFMPEG_BUNDLED
    return shutil.which("ffmpeg")


def ffmpeg_available() -> bool:
    return get_ffmpeg_path() is not None


def convert_mp4_to_gif_ffmpeg(
    mp4_path: Path,
    gif_path: Path,
    duration_sec: float = GIF_DURATION_SEC,
    max_width: int = MAX_WIDTH,
    fps: int = GIF_FPS,
    fast_mode: bool = True,
    scale_filter: str = "lanczos",
) -> float:
    """
    Convert MP4 to GIF using FFmpeg.
    - fast_mode: one-pass (fastest). If False, two-pass palette (smaller file).
    - scale_filter: 'lanczos' (sharper) or 'bilinear' (faster encode).
    Returns output file size in MB.
    """
    ffmpeg_exe = get_ffmpeg_path()
    if not ffmpeg_exe:
        raise RuntimeError("FFmpeg not found (no bundle and not on PATH).")

    scale = f"scale={max_width}:-1:flags={scale_filter}"
    fps_vf = f"fps={fps}"

    if fast_mode:
        # One-pass: fastest, decent quality/size
        cmd = [
            ffmpeg_exe,
            "-y",
            "-i", str(mp4_path),
            "-t", str(duration_sec),
            "-vf", f"{fps_vf},{scale}",
            "-c:v", "gif",
            str(gif_path),
        ]
        subprocess.run(cmd, check=True, capture_output=True)
    else:
        # Two-pass palette: smaller file, still fast
        palette_path = mp4_path.parent / "palette.png"
        try:
            subprocess.run([
                ffmpeg_exe, "-y",
                "-i", str(mp4_path),
                "-t", str(duration_sec),
                "-vf", f"{fps_vf},{scale},palettegen=stats_mode=diff",
                str(palette_path),
            ], check=True, capture_output=True)
            subprocess.run([
                ffmpeg_exe, "-y",
                "-i", str(mp4_path),
                "-i", str(palette_path),
                "-t", str(duration_sec),
                "-filter_complex", f"{fps_vf},{scale}[x];[x][1:v]paletteuse=dither=bayer",
                "-c:v", "gif",
                str(gif_path),
            ], check=True, capture_output=True)
        finally:
            if palette_path.exists():
                palette_path.unlink(missing_ok=True)

    return gif_path.stat().st_size / (1024 * 1024)


def main():
    st.set_page_config(
        page_title="MP4 → GIF Converter",
        page_icon="🎬",
        layout="wide",
    )
    st.title("🎬 MP4 to GIF Converter")
    st.caption("Upload an MP4 and tweak size, clarity, and more in the sidebar.")

    if not ffmpeg_available():
        st.error(
            "FFmpeg is not available. On Streamlit Cloud we use the imageio-ffmpeg bundle; "
            "if you run locally without FFmpeg installed, run: `pip install imageio-ffmpeg` or install FFmpeg (e.g. `brew install ffmpeg`)."
        )
        return

    # Sidebar: output options
    with st.sidebar:
        st.header("⚙️ Output options")

        duration_sec = st.slider(
            "Duration (seconds)",
            min_value=1,
            max_value=60,
            value=10,
            help="Length of the GIF (first N seconds of the video).",
        )

        st.subheader("Size")
        max_width = st.select_slider(
            "Max width (px)",
            options=[240, 320, 480, 640, 720, 960, 1080],
            value=480,
            format_func=lambda x: f"{x} px",
            help="Larger = clearer but bigger file. Height scales to keep aspect ratio.",
        )

        st.subheader("Clarity & quality")
        fps = st.select_slider(
            "Frame rate (FPS)",
            options=[5, 8, 10, 12, 15, 20, 24],
            value=10,
            format_func=lambda x: f"{x} fps",
            help="Higher = smoother animation, larger file.",
        )

        scale_filter = st.radio(
            "Sharpness",
            options=["lanczos", "bilinear"],
            format_func=lambda x: "Lanczos (sharper)" if x == "lanczos" else "Bilinear (faster)",
            index=0,
            help="Lanczos gives clearer edges; bilinear is quicker to encode.",
        )

        conversion_mode = st.radio(
            "Conversion mode",
            options=["fast", "smaller"],
            format_func=lambda x: "Fast (one-pass)" if x == "fast" else "Smaller file (two-pass palette)",
            index=0,
            help="Fast = one pass. Smaller = two-pass palette, better compression.",
        )
        fast_mode = conversion_mode == "fast"

        st.divider()
        st.caption("Changes apply when you convert after uploading.")

    uploaded = st.file_uploader(
        "Choose an MP4 file",
        type=["mp4", "mov"],
        help="Supported: .mp4, .mov",
    )

    if not uploaded:
        st.info("Upload an MP4 file to start.")
        return

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir = Path(tmpdir)
        mp4_path = tmpdir / "input.mp4"
        gif_path = tmpdir / "output.gif"

        mp4_path.write_bytes(uploaded.getvalue())

        with st.spinner("Converting…" if fast_mode else "Converting (smaller file)…"):
            try:
                size_mb = convert_mp4_to_gif_ffmpeg(
                    mp4_path,
                    gif_path,
                    duration_sec=duration_sec,
                    max_width=max_width,
                    fps=fps,
                    fast_mode=fast_mode,
                    scale_filter=scale_filter,
                )
            except subprocess.CalledProcessError as e:
                st.error(f"Conversion failed. FFmpeg error: {e.stderr.decode() if e.stderr else e}")
                return
            except Exception as e:
                st.error(f"Conversion failed: {e}")
                return

        if not gif_path.exists():
            st.error("GIF was not created.")
            return

        st.success(f"Done. GIF size: **{size_mb:.2f} MB** · {max_width}px · {fps} fps · {duration_sec}s")

        st.subheader("Preview")
        st.caption("Review the GIF below. If it looks good, use the download button.")
        st.image(str(gif_path), use_container_width=True)

        st.divider()
        st.subheader("Download")
        st.download_button(
            label="Download GIF",
            data=gif_path.read_bytes(),
            file_name="converted.gif",
            mime="image/gif",
        )


if __name__ == "__main__":
    main()
