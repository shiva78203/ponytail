---
name: telugu-install-video
description: Turn an equipment instruction sheet (PDF) into a Telugu site-installation video with a male Telugu voice and subtitles, plus phone-size Telugu step cards for the person fixing it on site.
---

# Telugu installation video + site cards

Use when the user sends a product instruction/installation sheet (meter, relay, panel device…) and wants a video or step guide "in Telugu, like a man explaining at site", usually for his father or a technician who will install it soon.

## What to deliver (in this order of priority)
1. **Telugu step cards** (4 PNG images, 1080x1920, phone/WhatsApp size): safety & mounting, display/panel mounting, wiring, setup & final check. These are what the technician actually uses on site; make them first if time is short.
2. **Telugu voice video** (MP4, 1080p, 30 fps): animated scenes on a "panel mounting plate" background, English technical values on the right, male Telugu narration with yellow Telugu subtitles.
3. Optional English-only silent version.

Do not promise real camera footage — say once that it is animation. If the user wants it "more real", the best route is the user's own site photos/clips with the Telugu voice and arrows laid over them. A 3D render takes hours on this 2-CPU workspace; don't start it when the job is for tomorrow.

## Accuracy rules
- Take every number (cut-out sizes, torque, wire size, strip length, terminal numbers, voltage ranges, default login) from the PDF only. Read the PDF and render key pages (`pdftoppm -r 60`) to look at the drawings.
- If a terminal number is unclear in the sheet, leave it out rather than guess.
- Always include: isolate & test dead, never open CT secondary, never short VT secondary, earth CT secondary, fuses on voltage and control power, phase sequence, CT polarity, Volts mode, PT/CT ratio, sealing, reading check.
- Before site, remind the user to confirm: LT or HT supply (HT = via PT only), CT ratio, IP address.

## Tools that work in this environment
- **Telugu font**: `npm pack @fontsource/noto-sans-telugu`, convert the 400/700 woff2 to TTF with fontTools (`pip install fonttools brotli`). PIL has raqm, so conjuncts shape correctly. The font has no Latin digits/punctuation: use `site_cards.py`'s mixed-run drawing (Telugu runs in Noto, the rest in DejaVu), and strip `, . ?` from subtitles.
- **Telugu male voice**: AI4Bharat Indic-TTS FastPitch+HiFiGAN, downloadable from GitHub releases (Hugging Face is blocked):
  `curl -L -o te.zip https://github.com/AI4Bharat/Indic-TTS/releases/download/v1-checkpoints-release/te.zip` (~1.5 GB), unzip.
  Install: `pip install --break-system-packages torch` (PyPI; download.pytorch.org is blocked), then `coqui-tts torchaudio torchcodec`. Speakers: `male`, `female`. ~2 s per sentence on CPU.
- Narration text must be **Telugu script only**: write English terms phonetically (సి టి, ఎల్ వన్, డిస్ప్లే) and numbers in Telugu words. The model vocab has no digits or Latin letters.
- apt and download.pytorch.org are blocked; pip, npm and GitHub release downloads work.

## Workflow
1. Read the PDF; list the steps and the exact values.
2. Make the 4 site cards with `scripts/site_cards.py` (edit the `cards` list) and send them right away.
3. Scenes: adapt `scripts/scene_video.py` (PIL-drawn meter, display, terminal blocks, wires that draw themselves, bullets). Preview frames with `python3 scene_video.py preview`, look at a contact sheet, fix overlaps, then render.
4. Narration: write `NARR = {scene_name: [sentences…]}` like `scripts/narration_example.py` — short spoken sentences, like an electrician talking to a helper. Run `scripts/telugu_tts.py all` to make one WAV per sentence.
5. `scripts/telugu_voice_video.py all`: builds each scene's audio (0.7 s lead, 0.45 s gaps), stretches the scene to the voice length, adds the mounting-plate background and timed subtitles, renders scenes in parallel with AAC audio (loudnorm), then join with the concat demuxer and `-c copy`.
6. Send the MP4 and cards; reply in Telugu, short, with the pre-site checklist.

## Paths used by the scripts (adjust if different)
- Font: `/home/claude/font/NotoSansTelugu-{400,700}.ttf`
- Voice model: `/home/claude/tts/te/te/{fastpitch,hifigan}`; sentence WAVs in `/home/claude/tts/lines/`
- The example scenes and narration are for the Schneider ION9000T + RD192 (METSEION95040); replace them for other products.
