#!/usr/bin/env python3
"""Render a 3D-illustrated fact video with camera motion, fades, subtitles, and audio."""
import os, subprocess, math, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

try:
    import imageio_ffmpeg
    FF = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    FF = shutil.which("ffmpeg")
if not FF:
    raise RuntimeError("Install imageio-ffmpeg or make ffmpeg available on PATH")
W, H, FPS = 1280, 720, 30
ASSETS = "video_assets"
OUT = "octopus_facts_hindi_3d_cartoon.mp4"

SCENES = [
    ("scene1_hook.jpg",        10.0, "Did you know? An octopus has THREE hearts!", "5 AMAZING OCTOPUS FACTS"),
    ("scene2_hearts.jpg",      18.0, "FACT 1: Three hearts - two for gills, one for the body!", "FACT 1"),
    ("scene3_blueblood.jpg",   16.2, "FACT 2: Octopus blood is BLUE! Copper makes it blue!", "FACT 2"),
    ("scene4_brains.jpg",      13.0, "FACT 3: Nine brains - one in the head, eight in the arms!", "FACT 3"),
    ("scene5_camouflage.jpg",  14.0, "FACT 4: Master of disguise - changes color in 1 second!", "FACT 4"),
    ("scene6_escape.jpg",      11.0, "FACT 5: No bones - squeezes through a coin-sized hole!", "FACT 5"),
    ("scene7_outro.jpg",        7.3, "Which fact surprised YOU the most? Subscribe!", "SUBSCRIBE!"),
]

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
font_sub = ImageFont.truetype(BOLD, 34)
font_title = ImageFont.truetype(BOLD, 52)
font_badge = ImageFont.truetype(BOLD, 30)

def get_duration(path):
    r = subprocess.run([FF, "-i", path], capture_output=True, text=True)
    for line in r.stderr.splitlines():
        if "Duration:" in line:
            t = line.split("Duration:")[1].split(",")[0].strip()
            h, m, s = t.split(":")
            return int(h)*3600 + int(m)*60 + float(s)
    raise RuntimeError(path)

def make_music(dur, sr=44100):
    """Simple cheerful pentatonic loop, low volume."""
    t = np.arange(int(dur*sr)) / sr
    music = np.zeros_like(t)
    # chord roots: C, A minor, F, G (Hz)
    chords = [130.81, 110.0, 87.31, 98.0]
    scale = [0, 2, 4, 7, 9, 12, 14, 16]  # pentatonic-ish semitones
    rng = np.random.default_rng(7)
    bar = 2.0  # seconds per chord
    for i in range(int(dur/bar)+1):
        root = chords[i % 4]
        start = int(i*bar*sr)
        # bass
        seg = t[start:start+int(bar*sr)] if start < len(t) else np.array([])
        if len(seg)==0: continue
        bass = 0.35*np.sin(2*np.pi*root*seg) * np.exp(-seg*0.8)
        music[start:start+len(seg)] += bass
        # melody notes
        for n in range(4):
            note_t = n*0.5
            freq = root*2 * (2**(scale[rng.integers(0,len(scale))]/12))
            ns = int((i*bar+note_t)*sr)
            nt = np.arange(int(0.45*sr))/sr
            tone = 0.18*np.sin(2*np.pi*freq*nt)*np.exp(-nt*6)
            end = min(ns+len(tone), len(music))
            music[ns:end] += tone[:end-ns]
    music = music / (np.max(np.abs(music))+1e-9) * 0.25
    return music.astype(np.float32), sr

def main():
    part1 = f"{ASSETS}/narration_voice02_part1.mp3"
    part2 = f"{ASSETS}/narration_voice02_part2.mp3"
    d1, d2 = get_duration(part1), get_duration(part2)
    gap = 0.3
    # The selected Hindi AI narrator reads at a natural pace; a modest 1.11x
    # tempo fit keeps the finished video inside the requested 80–90 second range.
    tempo = 1.11
    narration = f"{ASSETS}/narration_full.mp3"
    subprocess.run([FF, "-y", "-i", part1, "-i", part2,
                    "-filter_complex",
                    f"anullsrc=r=24000:cl=mono:d={gap}[sil];[0:a][sil][1:a]concat=n=3:v=0:a=1,atempo={tempo},apad=pad_dur=1[a]",
                    "-map", "[a]", "-c:a", "libmp3lame", "-q:a", "4", narration],
                   check=True, capture_output=True)
    total = get_duration(narration)
    print(f"Hindi narration: {d1:.1f}s + {gap}s + {d2:.1f}s, paced at {tempo}x; final track {total:.1f}s")

    # scale scene durations to the final narration length
    raw = sum(s[1] for s in SCENES)
    scenes = [(f, d*total/raw, sub, badge) for f, d, sub, badge in SCENES]

    # music bed
    music, sr = make_music(total)
    import wave, struct
    with wave.open(f"{ASSETS}/music.wav", "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((music*32767).astype(np.int16).tobytes())

    # render video frames -> pipe to ffmpeg (silent), then mux audio+music
    proc = subprocess.Popen([FF, "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                             "-crf", "20", "-preset", "medium", f"{ASSETS}/video_silent.mp4"],
                            stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    frame_no = 0
    for si, (fname, dur, subtitle, badge) in enumerate(scenes):
        img = Image.open(f"{ASSETS}/{fname}").convert("RGB")
        iw, ih = img.size
        n = int(dur*FPS)
        zoom_in = (si % 2 == 0)
        for f in range(n):
            p = f / max(n-1, 1)
            zoom = 1.0 + (0.14*p if zoom_in else 0.14*(1-p))
            cw, ch = int(iw/zoom), int(ih/zoom)
            x = int((iw-cw) * (0.5 + 0.3*math.sin(p*math.pi)))  # gentle pan
            y = int((ih-ch) * 0.5)
            frame = img.crop((x, y, x+cw, y+ch)).resize((W, H), Image.LANCZOS)
            # fade in/out at scene edges (except very first/last fade-in)
            fade = min(1.0, f/12, (n-1-f)/12) if si not in (0,) or f > 12 else min(1.0, f/12)
            if si == len(scenes)-1:
                fade = min(1.0, f/12, (n-1-f)/20)
            if fade < 1.0:
                black = Image.new("RGB", (W, H), (0, 0, 0))
                frame = Image.blend(black, frame, max(0.0, fade))
            draw = ImageDraw.Draw(frame, "RGBA")
            # badge top-left
            if badge:
                tw = draw.textlength(badge, font=font_badge)
                draw.rounded_rectangle([24, 24, 24+tw+36, 24+52], radius=14, fill=(255, 140, 0, 230))
                draw.text((42, 34), badge, font=font_badge, fill=(255, 255, 255))
            # title on scene 1
            if si == 0 and f < 4*FPS:
                title = "5 AMAZING OCTOPUS FACTS"
                tw = draw.textlength(title, font=font_title)
                draw.rounded_rectangle([(W-tw)/2-24, 70, (W+tw)/2+24, 70+76], radius=18, fill=(0, 90, 160, 200))
                draw.text(((W-tw)/2, 82), title, font=font_title, fill=(255, 255, 255))
            # subtitle bottom
            tw = draw.textlength(subtitle, font=font_sub)
            sx = (W-tw)/2
            draw.rounded_rectangle([sx-20, H-92, sx+tw+20, H-24], radius=12, fill=(0, 0, 0, 170))
            draw.text((sx, H-80), subtitle, font=font_sub, fill=(255, 255, 255))
            proc.stdin.write(frame.tobytes())
            frame_no += 1
        print(f"scene {si+1}/{len(scenes)} done ({fname}, {dur:.1f}s)")
    proc.stdin.close(); proc.wait()
    print(f"frames: {frame_no}, video duration: {frame_no/FPS:.1f}s")

    # mux narration (loud) + music (quiet)
    subprocess.run([FF, "-y", "-i", f"{ASSETS}/video_silent.mp4", "-i", f"{ASSETS}/narration_full.mp3",
                    "-i", f"{ASSETS}/music.wav",
                    "-filter_complex", "[1:a]volume=1.0[n];[2:a]volume=0.35[m];[n][m]amix=inputs=2:duration=first:dropout_transition=0[a]",
                    "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-b:a", "128k",
                    "-shortest", OUT], check=True, capture_output=True)
    print("FINAL:", OUT, f"{get_duration(OUT):.1f}s")

if __name__ == "__main__":
    main()
