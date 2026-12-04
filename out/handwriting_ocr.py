"""Offline handwriting OCR with a local vision LLM (Ollama or LM Studio).

Reads every image/PDF in a folder, asks the local model to transcribe it,
and writes per page: Markdown (.md) and every table as .csv. Nothing leaves your PC.
Then give Claude the small .md/.csv files instead of the scans.

SETUP (Windows, once)
  1. Install Ollama (ollama.com) and run:   ollama pull qwen2.5vl:7b
     (8 GB GPU or 16 GB RAM. Weaker PC: qwen2.5vl:3b.  Stronger: qwen2.5vl:32b)
     -- or LM Studio: download a Qwen2.5-VL model, Developer tab > Start Server.
  2. pip install pymupdf          (only needed for PDFs)

RUN
  python handwriting_ocr.py C:\\scans                         (Ollama)
  python handwriting_ocr.py C:\\scans --lmstudio --model qwen2.5-vl-7b-instruct
  python handwriting_ocr.py --selftest

Output goes to C:\\scans\\ocr_out\\  (one .md per page, .csv per table, ALL.md combined)
"""
import argparse, base64, csv, json, os, sys, urllib.request

PROMPT = ("Transcribe this handwritten page exactly. Keep every number, unit, sign (+/-), date and serial number as written. "
          "Write any table as a Markdown table with the same columns and rows. Write normal text as plain lines. "
          "If a character is unclear write [?] instead of guessing. Output only the transcription.")

def pages(path, dpi):
    """Yield (name, png_bytes) for an image or each page of a PDF."""
    ext = os.path.splitext(path)[1].lower()
    base = os.path.splitext(os.path.basename(path))[0]
    if ext == ".pdf":
        import fitz  # pymupdf
        for i, pg in enumerate(fitz.open(path), 1):
            yield f"{base}_p{i}", pg.get_pixmap(dpi=dpi).tobytes("png")
    elif ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"):
        yield base, open(path, "rb").read()

def ask(url, model, img, timeout=600):
    body = {"model": model, "temperature": 0, "messages": [{"role": "user", "content": [
        {"type": "text", "text": PROMPT},
        {"type": "image_url", "image_url": {"url": "data:image/png;base64," + base64.b64encode(img).decode()}}]}]}
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()

def md_tables(md):
    """Return list of tables (list of rows) found in Markdown text."""
    tables, cur = [], []
    for line in md.splitlines() + [""]:
        s = line.strip()
        if s.startswith("|") and s.endswith("|") and len(s) > 1:
            cells = [c.strip() for c in s[1:-1].split("|")]
            if not all(set(c) <= set("-: ") and c for c in cells):  # skip |---|---| separator
                cur.append(cells)
        elif cur:
            tables.append(cur); cur = []
    return tables

def selftest():
    md = "Report 1\n| S.No | Meter | Error |\n|---|:---:|---|\n| 1 | 1080145 | -0.21 |\n| 2 | 11[?]7199 | +0.3 |\nend\n\n| a | b |\n|-|-|\n| x | y |"
    t = md_tables(md)
    assert t == [[["S.No", "Meter", "Error"], ["1", "1080145", "-0.21"], ["2", "11[?]7199", "+0.3"]], [["a", "b"], ["x", "y"]]], t
    assert md_tables("no table here") == []
    print("selftest OK")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?")
    ap.add_argument("--model", default="qwen2.5vl:7b")
    ap.add_argument("--lmstudio", action="store_true", help="use LM Studio server (port 1234) instead of Ollama (11434)")
    ap.add_argument("--url", help="custom OpenAI-compatible chat URL")
    ap.add_argument("--dpi", type=int, default=150)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: return selftest()
    if not a.folder: ap.error("give a folder of scans")
    url = a.url or ("http://localhost:1234/v1/chat/completions" if a.lmstudio else "http://localhost:11434/v1/chat/completions")
    out = os.path.join(a.folder, "ocr_out"); os.makedirs(out, exist_ok=True)
    allmd = []
    for f in sorted(os.listdir(a.folder)):
        p = os.path.join(a.folder, f)
        if not os.path.isfile(p): continue
        for name, img in pages(p, a.dpi):
            mdp = os.path.join(out, name + ".md")
            if os.path.exists(mdp):  # resume: skip pages already done
                text = open(mdp, encoding="utf-8").read()
            else:
                print("reading", name, flush=True)
                try: text = ask(url, a.model, img)
                except Exception as e: print("  FAILED:", e); continue
                open(mdp, "w", encoding="utf-8").write(text)
            for i, t in enumerate(md_tables(text), 1):
                with open(os.path.join(out, f"{name}_table{i}.csv"), "w", newline="", encoding="utf-8-sig") as fh:
                    csv.writer(fh).writerows(t)
            allmd.append(f"## {name}\n\n{text}\n")
    open(os.path.join(out, "ALL.md"), "w", encoding="utf-8").write("\n".join(allmd))
    print("done ->", out, "| [?] marks unclear characters: check those by eye")

if __name__ == "__main__":
    main()
