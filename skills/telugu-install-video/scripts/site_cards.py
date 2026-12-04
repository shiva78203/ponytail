from PIL import Image, ImageDraw, ImageFont
import re

W, H = 1080, 1920
TE = "/home/claude/font/NotoSansTelugu-{}.ttf"
DJ = "/usr/share/fonts/truetype/dejavu/DejaVuSans{}.ttf"
_c = {}
def font(kind, sz, bold):
    k = (kind, sz, bold)
    if k not in _c:
        _c[k] = ImageFont.truetype(TE.format("700" if bold else "400") if kind == "te" else DJ.format("-Bold" if bold else ""), sz)
    return _c[k]

def runs(txt):
    out = []
    for m in re.finditer(r"[ఀ-౿‌‍]+(?:[ ఀ-౿‌‍]*[ఀ-౿])?|[^ఀ-౿‌‍]+", txt):
        s = m.group(0)
        out.append(("te" if re.match(r"[ఀ-౿]", s) else "dj", s))
    return out

def tlen(txt, sz, bold):
    return sum(font(k, sz, bold).getlength(s) for k, s in runs(txt))

def draw_line(d, x, y, txt, sz, bold, col):
    for k, s in runs(txt):
        f = font(k, sz, bold)
        d.text((x, y), s, font=f, fill=col, anchor="ls")
        x += f.getlength(s)

def wrap(txt, sz, bold, width):
    words, lines, cur = txt.split(" "), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tlen(t, sz, bold) <= width: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur)
    return lines

BG = (250, 250, 246); NAVY = (16, 36, 62); GREEN = (0, 135, 70); RED = (200, 30, 30); AMB = (190, 110, 0); TXT = (25, 25, 25)

def card(fname, num, title, items, foot=None):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 210), fill=NAVY)
    draw_line(d, 50, 80, "ION9000T + RD192  |  METSEION95040", 30, True, (180, 220, 255))
    draw_line(d, 50, 160, title, 54, True, (255, 255, 255))
    d.text((W - 50, 80), num, font=font("dj", 30, True), fill=(180, 220, 255), anchor="rs")
    y = 290
    for it in items:
        if isinstance(it, tuple): txt, col = it
        else: txt, col = it, TXT
        if txt.startswith("##"):
            y += 10
            d.rounded_rectangle((40, y - 52, W - 40, y + 14), 12, fill=(225, 235, 245))
            draw_line(d, 60, y, txt[2:].strip(), 38, True, NAVY); y += 74; continue
        lines = wrap(txt, 36, col != TXT, W - 150)
        d.ellipse((55, y - 30, 79, y - 6), fill=col if col != TXT else GREEN)
        for ln in lines:
            draw_line(d, 100, y, ln, 36, col != TXT, col); y += 54
        y += 18
    if foot:
        d.rectangle((0, H - 170, W, H), fill=(255, 236, 200))
        ly = H - 110
        for ln in wrap(foot, 34, True, W - 100):
            draw_line(d, 50, ly, ln, 34, True, (140, 60, 0)); ly += 50
    im.save(fname)

cards = [
("1_safety_mounting.png", "1/4", "సేఫ్టీ & మౌంటింగ్", [
 "## ముందు సేఫ్టీ",
 "గ్లవ్స్, షూస్ (PPE) వేసుకోండి",
 "ప్యానెల్ సప్లై మొత్తం OFF చేయండి",
 "టెస్టర్ తో డెడ్ అని కన్ఫర్మ్ చేయండి",
 ("CT సెకండరీ ఎప్పుడూ ఓపెన్ చేయకూడదు - ముందు షార్ట్ చేయాలి", RED),
 ("VT/PT సెకండరీ ఎప్పుడూ షార్ట్ చేయకూడదు", RED),
 "## మీటర్ మౌంటింగ్ (DIN రైల్)",
 "మీటర్ ఎప్పుడూ నిలువుగా - క్లిప్స్ కింద వైపు",
 "DIN రైల్ TH35-7.5 లేదా TH35-15",
 "పైన హుక్ చేసి, కింద 'క్లిక్' అయ్యే వరకు నొక్కండి",
 "పైన, కింద వైరింగ్ కి జాగా వదలండి",
 "తీయాలంటే: స్క్రూడ్రైవర్ తో కింద క్లిప్ కిందకి లాగండి",
], "ఇండోర్ మాత్రమే. -25 నుంచి 70°C. తడి ఉండే చోట వద్దు."),
("2_display_mounting.png", "2/4", "డిస్ప్లే (RD192) మౌంటింగ్", [
 "## ప్యానెల్ డోర్ కి రంధ్రాలు",
 "మధ్యలో ఒక రంధ్రం: 30 - 31 mm",
 "చుట్టూ 4 రంధ్రాలు: 3.5 - 4.0 mm",
 "4 రంధ్రాల మధ్య దూరం: 82.4 mm x 82.4 mm (చతురస్రం)",
 "ప్యానెల్ షీట్ మందం: 1 - 6 mm",
 "## బిగించడం",
 "ముందు వైపు RD192 డిస్ప్లే పెట్టండి",
 "వెనక వైపు బ్యాక్-టు-బ్యాక్ అడాప్టర్ (METSE9B2BMA)",
 "అడాప్టర్ మీద మీటర్ ఫిక్స్ చేయండి",
 "స్క్రూ టార్క్: 0.9 - 1.0 N·m (ఎక్కువ టైట్ చేయకండి)",
 "డిస్ప్లే కేబుల్ -> మీటర్ 'REMOTE DISPLAY' పోర్ట్",
 "వేరే దారి: 1/4 DIN కటౌట్ అడాప్టర్ (కిట్ లో ఉంది)",
], "మీటర్ ని DIN రైల్ మీద పెట్టి, డిస్ప్లే మాత్రమే డోర్ మీద కూడా పెట్టొచ్చు."),
("3_wiring.png", "3/4", "వైరింగ్", [
 "## వోల్టేజ్ (టెర్మినల్ 1-6)",
 "L1 -> V1 (1),  L2 -> V2 (2),  L3 -> V3 (3)",
 "న్యూట్రల్ -> VN (5),  ఎర్త్ -> VE (6)",
 "ప్రతి ఫేజ్ కి 2A ఫ్యూజ్ + డిస్కనెక్ట్ స్విచ్",
 "వైర్ 0.82 - 3.31 mm², స్ట్రిప్ 8 mm, 0.5 - 0.6 N·m",
 ("415V LT డైరెక్ట్ OK. HT అయితే PT ద్వారా మాత్రమే", AMB),
 "## కరెంట్ (CT)",
 "CT1 -> I1,  CT2 -> I2,  CT3 -> I3 (షార్టింగ్ బ్లాక్ ద్వారా)",
 "పోలారిటీ: P1 సోర్స్ వైపు, S1/S2 సరిగ్గా",
 "రింగ్ లగ్స్: 3.3 - 5.3 mm² (10A వరకు), 8.4 mm² (10-20A). PH2, 0.9 - 1.0 N·m",
 ("CT సెకండరీ ఎర్త్ చేయాలి", RED),
 "## కంట్రోల్ పవర్ (టెర్మినల్ 8, 9)",
 "ఫేజ్ -> L1 (ఫ్యూజ్ తో),  న్యూట్రల్ -> L2",
 "90 - 480 V AC లేదా 110 - 480 V DC",
], "ఫేజ్ సీక్వెన్స్ (R-Y-B) వోల్టేజ్ కి, CT కి ఒకటే ఉండాలి!"),
("4_setup_check.png", "4/4", "సెటప్ & చెకింగ్", [
 "## పవర్ ON చేసే ముందు",
 "అన్ని టెర్మినల్స్ మళ్ళీ చెక్ చేసి టైట్ చేయండి",
 "టెర్మినల్ కవర్స్ పెట్టి సీల్ వేయండి",
 "CT షార్టింగ్ లింక్స్ తీసేయండి, తర్వాత సప్లై ON",
 "పవర్ LED వెలుగుతుందో చూడండి",
 "## డిస్ప్లే లో సెటప్",
 "Home -> Setup Menu -> Meter Setup",
 "Volts mode = 4W-WYE (3 ఫేజ్ 4 వైర్)",
 "PT ratio, CT ratio (ఉదా: 200/5) సెట్ చేయండి",
 "Communications Setup లో IP అడ్రస్",
 "డీఫాల్ట్: User = USER1, Password = 0",
 "## చివరి చెక్",
 ("V, A, kW, PF రీడింగ్స్ సరిగ్గా ఉండాలి. kW నెగటివ్ వస్తే CT పోలారిటీ తప్పు", AMB),
], "సందేహం ఉంటే: Schneider instruction sheet NVE78642 చూడండి."),
]
for c in cards:
    card(*c)
