"""Draw every scene state, encode one file per scene, join them and add the narration.

Usage: python render.py <work dir> <output.mp4> [--stills-only]
"""
import json, pathlib, subprocess, sys, html
from playwright.sync_api import sync_playwright
from slides import SLIDES, page_html

W, H, FPS, XF = 1920, 1080, 30, 0.35
ENC = ["-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS)]


def stills(work, scenes):
    folder = work / "stills"
    folder.mkdir(exist_ok=True)
    total = sum(b["frames"] for s in scenes for b in s["beats"])
    done = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": W, "height": H})
        for n, scene in enumerate(scenes):
            for i, beat in enumerate(scene["beats"]):
                src = folder / "page.html"
                done += beat["frames"]
                src.write_text(page_html(scene["name"], beat["step"], html.escape(beat["caption"]),
                                         n, len(scenes), done / total, work))
                page.goto(src.as_uri())
                page.evaluate("document.fonts.ready")
                over = page.evaluate("""() => [...document.querySelectorAll('main, main *, footer')]
                    .filter(e => { const r = e.getBoundingClientRect(), m = document.querySelector('main').getBoundingClientRect();
                      return e.closest('main') && e.tagName !== 'MAIN' && r.height && (r.bottom > m.bottom + 2 || r.right > m.right + 2); }).length""")
                if over:
                    print(f"WARNING {scene['name']} beat {i}: {over} elements spill out of the stage")
                page.screenshot(path=folder / f"{n:02d}_{i}.png")
        browser.close()


def encode(work, scenes):
    parts = []
    for n, scene in enumerate(scenes):
        beats = scene["beats"]
        frames = sum(b["frames"] for b in beats)
        args, graph, offset = [], [], 0
        for i, b in enumerate(beats):
            extra = XF if i < len(beats) - 1 else 0
            args += ["-framerate", str(FPS), "-i", str(work / "stills" / f"{n:02d}_{i}.png")]
            graph.append(f"[{i}:v]format=yuv420p,loop=-1:1,trim=duration={b['frames'] / FPS + extra:.4f},"
                         f"setpts=PTS-STARTPTS,settb=AVTB,fps={FPS}[v{i}]")
        last = "v0"
        for i in range(1, len(beats)):
            offset += beats[i - 1]["frames"] / FPS
            graph.append(f"[{last}][v{i}]xfade=transition=fade:duration={XF}:offset={offset:.4f}[x{i}]")
            last = f"x{i}"
        length = frames / FPS
        graph.append(f"[{last}]fade=t=in:d=0.25,fade=t=out:st={length - 0.25:.4f}:d=0.25[out]")
        target = work / f"scene{n:02d}.mp4"
        tmp = work / f"scene{n:02d}.tmp.mp4"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-filter_complex", ";".join(graph),
                        "-map", "[out]", "-frames:v", str(frames), *ENC, str(tmp)], check=True)
        tmp.rename(target)
        parts.append(target)
        print("scene", n, scene["name"], round(length, 2), "s")
    return parts


def stamp(t):
    ms = round(t * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def subtitles(scenes, path):
    t, rows = 0.0, []
    for scene in scenes:
        for b in scene["beats"]:
            start = t + b["speech_start"]
            rows.append(f"{len(rows) + 1}\n{stamp(start)} --> {stamp(start + b['speech_len'])}\n{b['caption']}\n")
            t += b["frames"] / FPS
    path.write_text("\n".join(rows))


def main(work, output, *flags):
    work, output = pathlib.Path(work), pathlib.Path(output)
    scenes = json.loads((work / "timing.json").read_text())
    stills(work, scenes)
    if "--stills-only" in flags:
        return
    parts = encode(work, scenes)
    listing = work / "parts.txt"
    listing.write_text("".join(f"file '{p}'\n" for p in parts))
    silent = work / "silent.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
                    "-c", "copy", str(silent)], check=True)
    tmp = output.with_suffix(".tmp.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(work / "narration.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "48000", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)], check=True)
    tmp.rename(output)
    subtitles(scenes, output.with_suffix(".srt"))
    print("written", output)


if __name__ == "__main__":
    main(*sys.argv[1:])
