# Ollie: 5 Octopus Facts (Hindi)

A small Python/FFmpeg project that renders a 3D-illustrated Hindi facts video about octopuses.

## Included

- `make_video.py` — renders seven scenes with gentle pan/zoom, fades, English on-screen subtitles, a synthesized Hindi narration track, and a quiet music bed.
- `video_assets/scene*.jpg` — scene illustrations used by the renderer.
- `video_assets/narration_voice02_part*.mp3` and `narration_hindi_voice02.txt` — the selected AI-generated Hindi narration and its script.
- `octopus_facts_hindi_3d_cartoon.mp4` — rendered 1280×720 H.264/AAC video, about 89.5 seconds.
- `youtube_assets/octopus_facts_thumbnail.png` — 16:9 thumbnail.
- `youtube_upload_package.md` — suggested title, description, chapters, hashtags, and tags.

## Build

Install Python dependencies and run:

```bash
python3 -m pip install -r requirements.txt
python3 make_video.py
```

The renderer uses `imageio-ffmpeg` when available, otherwise `ffmpeg` on `PATH`. It writes the final MP4 at the repository root and recreates intermediate files under `video_assets/`.

## Production notes

The visuals are AI-generated still illustrations with camera pan/zoom and fades; they are not frame-by-frame or rigged character animation. The narration is AI-generated Hindi, not a human recording. English subtitles are used because a Devanagari font was unavailable in the render environment.
