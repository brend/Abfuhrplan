"""Straßenbezogene Abfuhrtermine für Neunkirchen (Saar), Kalenderjahr 2026."""

import argparse
from datetime import date, datetime
from html import escape
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import re
from urllib.parse import parse_qs, urlencode, urlsplit
from zoneinfo import ZoneInfo

DATA = Path(__file__).resolve().parent / "data"
STREETS = json.loads((DATA / "strassen.json").read_text(encoding="utf-8"))
ROUTES = json.loads((DATA / "touren.json").read_text(encoding="utf-8"))
COLUMNS = {"Restabfall": 0, "Biogut": 0, "Wertstoffe": 1, "Papier": 2}


def normalize(name):
    return " ".join(name.casefold().replace("strasse", "str.").split())


def lookup(query, start):
    if not re.fullmatch(r"2026-\d{2}-\d{2}", start):
        raise ValueError("Bitte ein Datum im Kalenderjahr 2026 eingeben.")
    try:
        date.fromisoformat(start)
    except ValueError:
        raise ValueError("Dieses Datum gibt es nicht.") from None
    key = normalize(query)
    if not key:
        raise ValueError("Bitte eine Straße eingeben.")
    matches = [name for name in STREETS if key == normalize(name)]
    if not matches:
        matches = [name for name in STREETS if key in normalize(name)]
    if not matches:
        return 404, {"fehler": "Keine passende Straße im Kalender gefunden."}
    if len(matches) > 1:
        return 300, {"auswahl": matches}
    name = matches[0]
    codes = STREETS[name]
    days = {}
    for kind, column in COLUMNS.items():
        for day in ROUTES[kind][codes[column]]:
            if day >= start:
                days.setdefault(day, []).append(kind)
    return 200, {"strasse": name, "ab": start, "termine": [
        {"datum": day, "abfallarten": days[day]} for day in sorted(days)
    ]}


def page(query, start, result):
    content = ""
    if "fehler" in result:
        content = f'<p role="alert">{escape(result["fehler"])}</p>'
    elif "auswahl" in result:
        links = []
        for name in result["auswahl"]:
            url = urlencode({"strasse": name, "ab": start})
            links.append(f'<li><a href="?{escape(url)}">{escape(name)}</a></li>')
        content = '<h2>Straße oder Abschnitt auswählen</h2><ul>' + "".join(links) + '</ul>'
    elif "termine" in result:
        content = f'<h2>{escape(result["strasse"])}</h2>'
        if result["termine"]:
            rows = []
            for item in result["termine"]:
                day = date.fromisoformat(item["datum"])
                weekday = ("Mo", "Di", "Mi", "Do", "Fr", "Sa", "So")[day.weekday()]
                rows.append(f'<tr><td>{weekday}, {day:%d.%m.%Y}</td><td>{", ".join(item["abfallarten"])}</td></tr>')
            content += '<table><thead><tr><th>Abfuhrtag</th><th>Abfallart</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table>'
        else:
            content += '<p>Ab diesem Datum sind für 2026 keine weiteren Abholungen eingetragen.</p>'
    options = "".join(f'<option value="{escape(name)}"></option>' for name in STREETS)
    return f"""<!doctype html>
<html lang="de"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Abfuhrkalender 2026 · Neunkirchen (Saar)</title>
<style>
*{{box-sizing:border-box}} body{{margin:0;background:#f6f7f2;color:#1c3028;font:1rem/1.5 system-ui,sans-serif}}
main{{margin:3rem auto;padding:0 1.2rem;max-width:48rem}} h1{{font-size:clamp(2rem,6vw,3rem);line-height:1.1;margin:.3rem 0 2rem}}
form{{display:flex;flex-wrap:wrap;gap:1rem;align-items:end}} label{{display:grid;gap:.3rem}}
input,button{{font:inherit;padding:.6rem;border:1px solid #718478;border-radius:.3rem;max-width:100%}}
button{{background:#20563f;color:white;cursor:pointer}} table{{width:100%;border-collapse:collapse}}
th,td{{padding:.5rem;text-align:left;border-bottom:1px solid #ccd6cf}} a{{color:#20563f}}
</style><main><p>Neunkirchen (Saar)</p><h1>Abfuhrkalender 2026</h1>
<p>Diese Terminauskunft wird privat betrieben. Die Daten stammen aus dem <a href="https://www.neunkirchen.de/fileadmin/user_upload/neunkirchen/37_Dateien-Hochladen/37_PDF-Flyer-Hochladen/Abfuhr-Kalender_2026_A4.pdf">Abfuhrkalender 2026 der Kreisstadt Neunkirchen (PDF)</a>.</p>
<form action="/" method="get"><label>Straße oder Abschnitt<input list="strassen" name="strasse" required value="{escape(query)}"></label>
<datalist id="strassen">{options}</datalist><label>Termine ab<input type="date" name="ab" min="2026-01-01" max="2026-12-31" required value="{escape(start)}"></label>
<button>Termine anzeigen</button></form>{content}</main></html>"""


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlsplit(self.path)
        if url.path not in ("/", "/api/termine"):
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        params = parse_qs(url.query, keep_blank_values=True)
        query = params.get("strasse", [""])[0]
        today = datetime.now(ZoneInfo("Europe/Berlin")).date()
        start = params.get("ab", [today.isoformat() if today.year == 2026 else "2026-01-01"])[0]
        status, result = 200, {}
        if url.path == "/api/termine" or params:
            try:
                status, result = lookup(query, start)
            except ValueError as exc:
                status, result = 400, {"fehler": str(exc)}
        if url.path == "/":
            body = page(query, start, result)
            mime = "text/html"
        else:
            body = json.dumps(result, ensure_ascii=False)
            mime = "application/json"
        data = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
        print(f"Abfuhrkalender unter http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
