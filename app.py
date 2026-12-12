"""Gyaan Studio - website.   python app.py   ->  http://127.0.0.1:7862

Write or load a story (YAML), choose English / Hindi, render animated explainer videos.
"""
import glob
import json
import os
import re
import subprocess
import sys
import time

import gradio as gr
import yaml

ROOT = os.path.dirname(os.path.abspath(__file__))
STORIES = os.path.join(ROOT, "stories")
OUT = os.path.join(ROOT, "output")
os.makedirs(OUT, exist_ok=True)
CUR = {"proc": None}


def examples():
    return sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(STORIES, "*.yaml")))


def load(name):
    if not name:
        return gr.update()
    with open(os.path.join(STORIES, name + ".yaml"), encoding="utf-8") as fh:
        return fh.read()


def check(text):
    try:
        st = yaml.safe_load(text or "")
    except yaml.YAMLError as e:
        return "YAML error - check the indentation near:\n%s" % e
    if not isinstance(st, dict) or not st.get("shots"):
        return "The story needs a 'shots:' list."
    sys.path.insert(0, ROOT)
    from gyaan.scenes import SCENES
    out, words = [], {"en": 0, "hi": 0}
    for i, sh in enumerate(st["shots"], 1):
        sc = sh.get("scene")
        ok = "ok" if sc in SCENES else "UNKNOWN SCENE (use: %s)" % ", ".join(SCENES)
        lines = sh.get("lines", [])
        for ln in lines:
            for k in words:
                words[k] += len(str(ln.get(k, "")).split())
        missing = [k for k in ("en", "hi") if any(not ln.get(k) for ln in lines)]
        out.append("Shot %d: %-16s %d line(s)  %s%s" % (i, sc, len(lines), ok,
                                                       ("  - missing " + "/".join(missing)) if missing else ""))
    est = {k: v * 0.42 + 2.2 * len(st["shots"]) for k, v in words.items()}
    return ("Title: %s\nEstimated length: English ~%.0f s, Hindi ~%.0f s\n\n" % (
        (st.get("title") or {}).get("en", "-"), est["en"], est["hi"])) + "\n".join(out)


def render(text, langs):
    if not langs:
        yield "Pick at least one language.", None, None
        return
    try:
        st = yaml.safe_load(text)
    except yaml.YAMLError as e:
        yield "YAML error: %s" % e, None, None
        return
    slug = re.sub(r"[^a-z0-9]+", "_", (st.get("title") or {}).get("en", "story").lower()).strip("_")[:40]
    job = os.path.join(OUT, time.strftime("%Y%m%d_%H%M%S_") + slug)
    os.makedirs(job, exist_ok=True)
    path = os.path.join(job, "story.yaml")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    codes = [l.split()[0] for l in langs]
    p = subprocess.Popen([sys.executable, "-u", "-m", "gyaan.render", path, "--lang", *codes, "--out", job], cwd=ROOT,
                         stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    CUR["proc"] = p
    status, log, last = "Starting...", [], 0
    for raw in p.stdout:
        raw = raw.rstrip()
        if raw.startswith("PROGRESS "):
            ev = json.loads(raw[9:])
            if ev["kind"] == "stage":
                log.append(ev["msg"])
            elif ev["kind"] == "frame":
                status = "Rendering %d / %d frames  (~%d s left)" % (ev["done"], ev["total"], ev["eta"])
            elif ev["kind"] == "done":
                log.append("Saved " + os.path.basename(ev["path"]))
        elif "Error" in raw or "Traceback" in raw:
            log.append(raw)
        if time.time() - last > 1:
            last = time.time()
            yield status + "\n" + "\n".join(log[-8:]), None, None
    p.wait()
    vids = {c: os.path.join(job, "story_%s.mp4" % c) for c in codes}
    ok = {c: v for c, v in vids.items() if os.path.exists(v)}
    msg = ("Done! Saved in " + job) if p.returncode == 0 else "Render failed:\n" + "\n".join(log[-12:])
    yield msg, ok.get("en"), ok.get("hi")


def cancel():
    p = CUR.get("proc")
    if p and p.poll() is None:
        p.kill()
        return "Cancelled."
    return "Nothing running."


with gr.Blocks(title="Gyaan Studio") as demo:
    gr.HTML("<div style='background:linear-gradient(120deg,#ff9f1c,#f3722c 50%,#6c5ce7);border-radius:18px;"
            "padding:20px 26px;color:white'><h1 style='margin:0;color:white'>Gyaan Studio</h1><p style='margin:4px 0 0;"
            "color:white'>Story in, animated explainer out &mdash; English &amp; Hindi, free and offline.</p></div>")
    with gr.Row():
        with gr.Column(scale=6):
            with gr.Row():
                ex = gr.Dropdown(examples(), label="Load a story", value=None)
                chk = gr.Button("Check story")
            txt = gr.Code(label="Story (YAML)", language="yaml", lines=34)
            langs = gr.CheckboxGroup(["en English", "hi Hindi"], value=["en English", "hi Hindi"], label="Languages")
            with gr.Row():
                go = gr.Button("Render video", variant="primary")
                stop = gr.Button("Cancel")
        with gr.Column(scale=5):
            status = gr.Textbox(label="Status", lines=10)
            v_en = gr.Video(label="English")
            v_hi = gr.Video(label="Hindi")
    ex.change(load, ex, txt)
    chk.click(check, txt, status)
    go.click(render, [txt, langs], [status, v_en, v_hi])
    stop.click(cancel, None, status)

if __name__ == "__main__":
    demo.queue(default_concurrency_limit=1)
    demo.launch(server_name="127.0.0.1", server_port=int(os.environ.get("PORT", "7862")), inbrowser=True,
                allowed_paths=[OUT])
