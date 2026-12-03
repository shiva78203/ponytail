import json, os, subprocess, sys, wave
import scene_video as M
from scene_video import *
sys.path.insert(0, "/home/claude/tts")
from narration_example import NARR
from PIL import ImageFont

TF = {}
def TFont(sz, bold=True):
    k=(sz,bold)
    if k not in TF: TF[k]=ImageFont.truetype(f"/home/claude/font/NotoSansTelugu-{'700' if bold else '400'}.ttf", sz)
    return TF[k]

M.caption = lambda *a, **k: None   # replaced by Telugu subtitles
LEAD, GAP, TAIL = 0.7, 0.45, 0.9
SR = 22050

def wav_samples(p):
    import numpy as np
    w = wave.open(p); n = w.getnframes(); a = np.frombuffer(w.readframes(n), dtype=np.int16); return a

def build_audio():
    import numpy as np
    timing = {}
    os.makedirs("te_audio", exist_ok=True)
    for name, fn, dur in SCENES:
        parts = [np.zeros(int(LEAD*SR), np.int16)]; t = LEAD; subs = []
        for i, txt in enumerate(NARR[name]):
            a = wav_samples(f"/home/claude/tts/lines/{name}_{i}.wav")
            L = len(a)/SR
            subs.append((t, t+L, txt)); parts.append(a); t += L
            g = GAP if i < len(NARR[name])-1 else TAIL
            parts.append(np.zeros(int(g*SR), np.int16)); t += g
        audio = np.concatenate(parts)
        newdur = max(len(audio)/SR, dur*0.8)
        pad = int(newdur*SR) - len(audio)
        if pad > 0: audio = np.concatenate([audio, np.zeros(pad, np.int16)])
        w = wave.open(f"te_audio/{name}.wav","wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(audio.tobytes()); w.close()
        timing[name] = {"dur": len(audio)/SR, "subs": subs}
    json.dump(timing, open("te_audio/timing.json","w"), ensure_ascii=False, indent=1)
    return timing

PLATE = (34, 40, 46)
def site_bg(d):
    # mounting plate of an open panel (left), perforated, with cable trunking
    d.rounded_rectangle((40, 160, 1010, 930), 10, fill=PLATE, outline=(70, 78, 86), width=4)
    for yy in range(185, 920, 34):
        for xx in range(65, 1000, 34):
            d.ellipse((xx-3, yy-3, xx+3, yy+3), fill=(26, 31, 36))
    d.rectangle((40, 160, 1010, 185), fill=(95, 100, 105))
    for xx in range(55, 1010, 40):
        d.rectangle((xx, 160, xx+22, 175), fill=(70, 74, 78))
    for (x, y) in [(58, 200), (992, 200), (58, 912), (992, 912)]:
        d.ellipse((x-7, y-7, x+7, y+7), fill=(150, 155, 160))

def wrap_te(txt, font, width):
    out, cur = [], ""
    for w_ in txt.split(" "):
        test = (cur+" "+w_).strip()
        if font.getlength(test) <= width: cur = test
        else: out.append(cur); cur = w_
    out.append(cur); return out

def subtitle(d, t, subs):
    for s, e, txt in subs:
        if s - 0.1 <= t <= e + 0.35:
            f = TFont(34)
            txt = txt.replace(",", " ").replace(".", "  ").replace("?", "").strip(); txt = " ".join(txt.split())
            lines = wrap_te(txt, f, 1700)
            h = 52*len(lines) + 24
            y0 = 1050 - h
            d.rounded_rectangle((90, y0, 1830, 1050), 14, fill=(0, 0, 0))
            for j, ln in enumerate(lines):
                d.text((960, y0 + 12 + j*52 + 26), ln, font=f, fill=(255, 235, 120), anchor="mm")
            break

def frame_te(name, fn, orig, dur, subs, t):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    if name not in ("01_title", "13_end"):
        site_bg(d)
    ta = t * min(1.0, (orig) / dur) if dur > orig else t
    fn(d, min(ta, orig - 0.45))
    subtitle(d, t, subs)
    d.rectangle((0, H-6, int(W*t/dur), H), fill=GREEN)
    fa = min(1, t/0.4, (dur-t)/0.4)
    if fa < 1: img = Image.blend(Image.new("RGB",(W,H),BG), img, max(0, fa))
    return img

def render(name, fn, orig, info):
    dur = info["dur"]; subs = info["subs"]
    out = f"te_out/{name}.mp4"; tmp = f"te_out/{name}.tmp.mp4"
    n = int(round(dur*FPS))
    p = subprocess.Popen(["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
        "-i", f"te_audio/{name}.wav", "-c:v","libx264","-preset","veryfast","-crf","20","-pix_fmt","yuv420p",
        "-c:a","aac","-b:a","160k","-ar","44100","-ac","2","-af","loudnorm=I=-16:TP=-1.5","-shortest", tmp], stdin=subprocess.PIPE)
    for i in range(n):
        p.stdin.write(frame_te(name, fn, orig, dur, subs, i/FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, out)

if __name__ == "__main__":
    os.makedirs("te_out", exist_ok=True)
    timing = build_audio()
    mode = sys.argv[1]
    if mode == "preview":
        for name, fn, orig in SCENES:
            info = timing[name]; s = info["subs"][-1]
            frame_te(name, fn, orig, info["dur"], info["subs"], (s[0]+s[1])/2).save(f"te_out/prev_{name}.png")
        print({k: round(v["dur"],1) for k, v in timing.items()}, sum(v["dur"] for v in timing.values()))
    else:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as ex:
            list(ex.map(render, [s[0] for s in SCENES], [s[1] for s in SCENES], [s[2] for s in SCENES], [timing[s[0]] for s in SCENES]))
