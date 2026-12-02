#!/usr/bin/env python3
"""Crea i file di calendario (.ics) per il Calendario di Apple.

Per ogni gioco di games.json con il giorno di uscita fissato (precision "day")
scrive ics/it/ID.ics e ics/en/ID.ics: un evento di un giorno intero che
iPhone, iPad e Mac aprono con "Aggiungi al calendario". Per ogni showcase di
showcases.json con orario (precision "time") o giorno (precision "day") scrive
ics/showcase/it/ID.ics e ics/showcase/en/ID.ics. Cancella i file di giochi e
showcase che non ci sono più. Va eseguito dalla cartella del repository dopo
ogni modifica a games.json o showcases.json:

    python3 tools/build_ics.py
"""
import json
import os
import datetime

SITE = "https://gdigest.github.io/calendar/"
PLATFORMS = {"PC": "PC", "PS5": "PS5", "PS4": "PS4", "XSX": "Xbox Series X|S",
             "XBO": "Xbox One", "NS2": "Switch 2", "NS": "Switch"}
# Stessa tabella della pagina (GENRE_EN in index.html)
GENRE_EN = {
    "Avventura": "Adventure", "Azione": "Action", "GDR": "RPG", "GDR tattico": "Tactical RPG", "Mondo aperto": "Open world",
    "Simulazione di vita": "Life sim", "Simulazione": "Simulation", "Simulazione sociale": "Social sim", "Simulazione di guida": "Driving sim",
    "Strategia": "Strategy", "Strategia in tempo reale": "Real-time strategy", "Sparatutto": "Shooter", "Sparatutto (FPS)": "Shooter (FPS)",
    "Picchiaduro": "Fighting", "Picchiaduro a scorrimento": "Beat 'em up", "Gestionale": "Management", "Gioco di carte": "Card game",
    "Cooperativo": "Co-op", "Sport": "Sports", "Raccolta": "Compilation", "Corse": "Racing", "Avventura grafica": "Point-and-click adventure",
    "Platform": "Platformer",
}
TXT = {
    "it": {"title": "Uscita: ", "platforms": "Piattaforme: ", "dev": "Sviluppatore: ", "pub": "Publisher: ", "genre": "Genere: ",
           "nd": "n.d.", "from": "Da Gamer's Calendar di Gamer's Digest: " + SITE, "cal": "Gamer's Calendar"},
    "en": {"title": "Release: ", "platforms": "Platforms: ", "dev": "Developer: ", "pub": "Publisher: ", "genre": "Genre: ",
           "nd": "TBA", "from": "From Gamer's Calendar by Gamer's Digest: " + SITE, "cal": "Gamer's Calendar"},
}


def esc(s):
    return str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\r\n", "\\n").replace("\n", "\\n")


def fold(line):
    """Spezza le righe oltre i 75 byte, senza tagliare un carattere a metà."""
    out, cur, size = [], "", 0
    for ch in line:
        n = len(ch.encode("utf-8"))
        limit = 75 if not out else 74
        if size + n > limit:
            out.append(cur)
            cur, size = ch, n
        else:
            cur += ch
            size += n
    out.append(cur)
    return "\r\n ".join(out)


def event(g, lang, stamp):
    t = TXT[lang]
    day = datetime.date.fromisoformat(g["date"])
    end = day + datetime.timedelta(days=1)
    genres = [GENRE_EN.get(x, x) if lang == "en" else x for x in g.get("genres", [])]
    nd = lambda v: t["nd"] if v == "n.d." else v
    desc = "\n".join([
        t["platforms"] + ", ".join(PLATFORMS.get(p, p) for p in g.get("platforms", [])),
        t["dev"] + nd(g.get("developer", "n.d.")),
        t["pub"] + nd(g.get("publisher", "n.d.")),
        t["genre"] + ", ".join(genres),
        "",
        t["from"],
    ])
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Gamer's Digest//Gamer's Calendar//" + lang.upper(),
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:" + t["cal"],
        "BEGIN:VEVENT",
        "UID:" + g["id"] + "-" + day.strftime("%Y%m%d") + "@gdigest.github.io",
        "DTSTAMP:" + stamp,
        "DTSTART;VALUE=DATE:" + day.strftime("%Y%m%d"),
        "DTEND;VALUE=DATE:" + end.strftime("%Y%m%d"),
        "SUMMARY:" + esc(t["title"] + g["title"]),
        "DESCRIPTION:" + esc(desc),
        "URL:" + SITE,
        "TRANSP:TRANSPARENT",
        "END:VEVENT", "END:VCALENDAR",
    ]
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


SC_TXT = {
    "it": {"title": "Showcase: ", "org": "Organizzazione: ", "watch": "Dove guardarlo: ", "site": "Sito ufficiale: ",
           "remind": "Tra 15 minuti: ", "from": "Da Gamer's Calendar di Gamer's Digest: " + SITE + "#showcase"},
    "en": {"title": "Showcase: ", "org": "Organizer: ", "watch": "Where to watch: ", "site": "Official site: ",
           "remind": "In 15 minutes: ", "from": "From Gamer's Calendar by Gamer's Digest: " + SITE + "#showcase"},
}


def sc_event(s, lang, stamp):
    t = SC_TXT[lang]
    org = s.get("organizerEn", s["organizer"]) if lang == "en" else s["organizer"]
    note = s.get("noteEn" if lang == "en" else "note", "")
    desc = [t["org"] + org, t["watch"] + ", ".join(s.get("watch", []))]
    if s.get("site"):
        desc.append(t["site"] + s["site"])
    if note:
        desc += ["", note]
    desc += ["", t["from"]]
    lines = [
        "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Gamer's Digest//Gamer's Calendar//" + lang.upper(),
        "CALSCALE:GREGORIAN", "METHOD:PUBLISH", "X-WR-CALNAME:Gamer's Calendar",
        "BEGIN:VEVENT",
        "DTSTAMP:" + stamp,
    ]
    if s.get("precision") == "time":
        start = datetime.datetime.fromisoformat(s["start"].replace("Z", "+00:00"))
        end = start + datetime.timedelta(minutes=int(s.get("duration", 60)))
        lines += ["UID:sc-" + s["id"] + "-" + start.strftime("%Y%m%dT%H%M") + "@gdigest.github.io",
                  "DTSTART:" + start.strftime("%Y%m%dT%H%M%SZ"), "DTEND:" + end.strftime("%Y%m%dT%H%M%SZ")]
    else:
        day = datetime.date.fromisoformat(s["date"])
        lines += ["UID:sc-" + s["id"] + "-" + day.strftime("%Y%m%d") + "@gdigest.github.io",
                  "DTSTART;VALUE=DATE:" + day.strftime("%Y%m%d"),
                  "DTEND;VALUE=DATE:" + (day + datetime.timedelta(days=1)).strftime("%Y%m%d"), "TRANSP:TRANSPARENT"]
    lines += ["SUMMARY:" + esc(t["title"] + s["title"]), "DESCRIPTION:" + esc("\n".join(desc)),
              "URL:" + (s.get("site") or SITE + "#showcase")]
    if s.get("precision") == "time":
        lines += ["BEGIN:VALARM", "ACTION:DISPLAY", "TRIGGER:-PT15M", "DESCRIPTION:" + esc(t["remind"] + s["title"]), "END:VALARM"]
    lines += ["END:VEVENT", "END:VCALENDAR"]
    return "\r\n".join(fold(l) for l in lines) + "\r\n"


def build_showcases(stamp):
    if not os.path.exists("showcases.json"):
        return 0, 0
    shows = json.load(open("showcases.json", encoding="utf-8"))
    keep = {s["id"] for s in shows if s.get("precision") in ("time", "day")}
    written = 0
    for lang in ("it", "en"):
        folder = os.path.join("ics", "showcase", lang)
        os.makedirs(folder, exist_ok=True)
        for s in shows:
            if s["id"] in keep:
                path = os.path.join(folder, s["id"] + ".ics")
                data = sc_event(s, lang, stamp)
                old = open(path, encoding="utf-8", newline="").read() if os.path.exists(path) else None
                if old != data:
                    with open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(data)
                    written += 1
        for name in os.listdir(folder):
            if name.endswith(".ics") and name[:-4] not in keep:
                os.remove(os.path.join(folder, name))
    return len(keep), written


def main():
    games = json.load(open("games.json", encoding="utf-8"))
    try:
        updated = json.load(open("meta.json", encoding="utf-8")).get("updated", "")
        stamp = datetime.date.fromisoformat(updated).strftime("%Y%m%dT000000Z")
    except Exception:
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    keep = {g["id"] for g in games if g.get("precision", "day") == "day"}
    written = 0
    for lang in ("it", "en"):
        folder = os.path.join("ics", lang)
        os.makedirs(folder, exist_ok=True)
        for g in games:
            if g["id"] in keep:
                path = os.path.join(folder, g["id"] + ".ics")
                data = event(g, lang, stamp)
                old = open(path, encoding="utf-8", newline="").read() if os.path.exists(path) else None
                if old != data:
                    with open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(data)
                    written += 1
        for name in os.listdir(folder):
            if name.endswith(".ics") and name[:-4] not in keep:
                os.remove(os.path.join(folder, name))
    print(f"{len(keep)} giochi con data esatta, {written} file scritti o aggiornati")
    n, w = build_showcases(stamp)
    if n:
        print(f"{n} showcase con data, {w} file scritti o aggiornati")


if __name__ == "__main__":
    main()
