# Presentation video (3 minutes)

Builds the narrated 1920x1080 video from the project's own figures, results and AI analyst app.
Narration is a synthetic voice from Kokoro v1.0, an open-source text-to-speech model.

Needs ffmpeg, Chromium for Playwright, and:

    pip install kokoro-onnx soundfile playwright numpy
    pip install -r ../requirements.txt -r ../requirements-analyst.txt
    playwright install chromium

`shots.py` captures the analyst app in offline mode, so the screens involve no AI model. It stops
if a `.env` file exists in the project folder; move that file aside while you capture.

Download `kokoro-v1.0.onnx` and `voices-v1.0.bin` from the `model-files-v1.0` release at
https://github.com/thewh1teagle/kokoro-onnx/releases

Run from this folder:

    python voice.py <model dir> <work dir>
    python shots.py <work dir>
    python render.py <work dir> ScaffoldWatch_video_v2.mp4

`script.py` holds the narration and captions; `slides.py` holds the scene designs.
The slide text states numbers directly, so update it if `results/evaluation.json` changes.
