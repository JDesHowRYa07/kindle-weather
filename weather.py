"""Draws a 600x800 grayscale weather picture for a Kindle 4."""
import json, sys, urllib.request
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

PLACE, LAT, LON, TZ = "Smithville", 39.387, -94.581, "America/Chicago"
HERE = Path(__file__).parent
URL = (f"https://api.open-meteo.com/v1/forecast?latitude={LAT}&longitude={LON}"
  "&current=temperature_2m,apparent_temperature,weather_code,wind_speed_10m,wind_gusts_10m,wind_direction_10m,is_day"
  "&daily=weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset"
  "&temperature_unit=fahrenheit&wind_speed_unit=mph&timezone=America%2FChicago&forecast_days=4")
W, H, S = 600, 800, 3

def font(size, bold=False):
    return ImageFont.truetype(str(HERE / f"Inter-{'Bold' if bold else 'Medium'}.otf"), size)

def describe(c):
    for codes, text, icon in [((0,), "Clear", "sun"), ((1,), "Mostly clear", "sun"), ((2,), "Partly cloudy", "part"),
        ((3,), "Cloudy", "cloud"), ((45, 48), "Fog", "fog"), ((51, 53, 55), "Drizzle", "rain"),
        ((56, 57, 66, 67), "Freezing rain", "rain"), ((61, 63, 65), "Rain", "rain"), ((80, 81, 82), "Showers", "rain"),
        ((71, 73, 75, 77), "Snow", "snow"), ((85, 86), "Snow showers", "snow"), ((95, 96, 99), "Thunderstorms", "storm")]:
        if c in codes: return text, icon
    return "Unknown", "cloud"

def icon(kind, size, day=True):
    n = size * S; im = Image.new("L", (n, n), 255); d = ImageDraw.Draw(im); u = n / 100
    def disc(x, y, r, f): d.ellipse([(x-r)*u, (y-r)*u, (x+r)*u, (y+r)*u], fill=f)
    def line(a, b, c, e, w, f=0):
        d.line([a*u, b*u, c*u, e*u], fill=f, width=int(w*u)); disc(a, b, w/2, f); disc(c, e, w/2, f)
    def sun(x, y, r):
        if not day:
            disc(x, y, r*1.35, 0); disc(x + r*.65, y - r*.45, r*1.15, 255); return
        import math
        for i in range(8):
            a = i * math.pi / 4
            line(x+math.cos(a)*r*1.4, y+math.sin(a)*r*1.4, x+math.cos(a)*r*1.85, y+math.sin(a)*r*1.85, r*.24)
        disc(x, y, r, 0)
    def cloud(dy=0, f=70):
        for g, c in ((4, 255), (0, f)):
            disc(30, 58+dy, 17+g, c); disc(50, 45+dy, 23+g, c); disc(72, 57+dy, 18+g, c)
            d.rounded_rectangle([(13-g)*u, (52+dy-g)*u, (90+g)*u, (75+dy+g)*u], radius=11*u, fill=c)
    if kind == "sun": sun(50, 50, 24)
    elif kind == "part": sun(66, 32, 15); cloud(8)
    elif kind == "cloud": cloud()
    elif kind == "fog":
        cloud(-14)
        for y in (74, 88): line(18, y, 82, y, 5)
    else:
        cloud(-14)
        if kind == "rain":
            for x in (32, 52, 72): line(x, 72, x-7, 90, 5)
        elif kind == "snow":
            for x, y in ((30, 74), (51, 82), (72, 74), (38, 92), (64, 93)): disc(x, y, 4.5, 0)
        else: d.polygon([(a*u, b*u) for a, b in ((55,62),(36,82),(49,82),(42,98),(66,76),(52,76),(60,62))], fill=0)
    return im.resize((size, size), Image.LANCZOS)

def clock(iso): return datetime.fromisoformat(iso).strftime("%I:%M").lstrip("0")

def draw(data, now):
    c, dy = data["current"], data["daily"]
    im = Image.new("L", (W, H), 255); d = ImageDraw.Draw(im)
    # Gray header blends with the four spots stuck on mid-gray near y=115-130
    d.rectangle([0, 0, W, 156], fill=95)
    d.text((30, 58), now.strftime("%A"), font=font(66, True), fill=255, anchor="lm")
    d.text((30, 122), now.strftime("%b ") + str(now.day), font=font(36, True), fill=255, anchor="lm")
    text, kind = describe(c["weather_code"])
    im.paste(icon(kind, 200, bool(c["is_day"])), (366, 178))
    d.text((24, 282), f"{round(c['temperature_2m'])}°", font=font(176, True), fill=0, anchor="lm")
    d.text((30, 404), text, font=font(38, True), fill=0, anchor="lm")
    d.text((570, 404), f"Feels like {round(c['apparent_temperature'])}°", font=font(28), fill=0, anchor="rm")
    d.line([30, 440, 570, 440], fill=0, width=3)
    dirs = ["N","NE","E","SE","S","SW","W","NW"][round(c["wind_direction_10m"] / 45) % 8]
    cells = [("High / Low", f"{round(dy['temperature_2m_max'][0])}° / {round(dy['temperature_2m_min'][0])}°"),
             (f"Wind, gusts {round(c['wind_gusts_10m'])}", f"{dirs} {round(c['wind_speed_10m'])} mph"),
             ("Rain or snow", f"{dy['precipitation_probability_max'][0] or 0}%"),
             ("Sunrise / Sunset", f"{clock(dy['sunrise'][0])} / {clock(dy['sunset'][0])}")]
    for i, (label, val) in enumerate(cells):
        x, y = 30 + (i % 2) * 280, 466 + (i // 2) * 78
        d.text((x, y), label, font=font(22), fill=60, anchor="lm")
        d.text((x, y + 32), val, font=font(34, True), fill=0, anchor="lm")
    d.line([30, 608, 570, 608], fill=0, width=3)
    for i in range(1, 4):
        x = 30 + (i - 1) * 190
        day = datetime.fromisoformat(dy["time"][i]).strftime("%a")
        im.paste(icon(describe(dy["weather_code"][i])[1], 72), (x + 78, 624))
        d.text((x, 658), day, font=font(32, True), fill=0, anchor="lm")
        d.text((x, 720), f"{round(dy['temperature_2m_max'][i])}° / {round(dy['temperature_2m_min'][i])}°", font=font(27), fill=0, anchor="lm")
    stamp = now.strftime("%a %I:%M %p").replace(" 0", " ")
    d.text((30, 772), f"{PLACE}  ·  Updated {stamp}", font=font(20), fill=60, anchor="lm")
    d.text((570, 772), "Open-Meteo.com", font=font(20), fill=60, anchor="rm")
    return im

if __name__ == "__main__":
    if len(sys.argv) > 1: data = json.loads(Path(sys.argv[1]).read_text())
    else:
        with urllib.request.urlopen(URL, timeout=30) as r: data = json.load(r)
    draw(data, datetime.now(ZoneInfo(TZ))).save(HERE / "weather.png", optimize=True)
