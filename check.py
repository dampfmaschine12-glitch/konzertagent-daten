"""Selbstcheck Konzertagent: vergleicht alte und neue konzertagent.json.
Aufruf: python3 -I check.py alt.json neu.json TT.MM.JJJJ
Ausgabe: "OK ..." oder Zeilen mit "WARNUNG:" / "STOPP:".
Exit 0 = ok/Warnungen, 2 = STOPP (neue Daten nicht veroeffentlichen)."""
import json, sys, re, datetime

alt = json.load(open(sys.argv[1], encoding="utf-8"))
neu = json.load(open(sys.argv[2], encoding="utf-8"))
heute = datetime.datetime.strptime(sys.argv[3], "%d.%m.%Y").date()
WT = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]
warn, stopp = [], []

def datum(s):
    m = re.search(r"(\d{2})\.(\d{2})\.(\d{4})", s or "")
    return datetime.date(int(m[3]), int(m[2]), int(m[1])) if m else None

def termine(d):
    out = {}
    for k in d.get("kuenstler", []):
        out[k["n"]] = {(t.get("d"), t.get("s")) for t in k.get("t", [])
                       if (datum(t.get("d")) or heute) >= heute}
    return out

# 1. Aktualitaet
st = datum(neu.get("stand"))
if st != heute:
    warn.append(f"Morgenlauf hat heute nichts Neues geliefert (Stand {neu.get('stand')}).")

# 2. Kuenstler vollstaendig?
a, n = termine(alt), termine(neu)
fehlen = [k for k in a if k not in n]
if fehlen:
    stopp.append("Künstler fehlen plötzlich: " + ", ".join(fehlen))
if len(n) < 20:
    stopp.append(f"Nur noch {len(n)} Künstler in den Daten.")

# 3. Termine verschwunden?
summe_a = sum(len(v) for v in a.values())
summe_n = sum(len(v) for v in n.values())
weg = []
for k, ts in a.items():
    if k in n:
        verloren = ts - n[k]
        if verloren:
            weg.append(f"{k}: " + "; ".join(f"{d} {s}" for d, s in sorted(verloren)))
        if ts and not n[k]:
            warn.append(f"{k}: plötzlich gar keine Termine mehr.")
if weg:
    warn.append("Termine verschwunden (abgesagt oder Suchfehler?): " + " | ".join(weg))
if summe_a and summe_n < summe_a * 0.7:
    stopp.append(f"Termine stark geschrumpft: {summe_a} -> {summe_n}.")

# 4. Wochentage plausibel
for k in neu.get("kuenstler", []):
    for t in k.get("t", []):
        d = datum(t.get("d"))
        p = (t.get("d") or "")[:2]
        if d and p in WT and WT[d.weekday()] != p:
            warn.append(f"Falscher Wochentag: {k['n']} {t['d']} (richtig: {WT[d.weekday()]}).")

# 5. Nicht sicher gepruefte Kuenstler
g = neu.get("geprueft", "")
i = g.find("nicht sicher")
if i >= 0:
    namen = [x for x in n if x in g[i:]]
    if len(namen) >= 8:
        warn.append(f"{len(namen)} Künstler heute nicht sicher geprüft: " + ", ".join(namen))

for s in stopp: print("STOPP:", s)
for w in warn: print("WARNUNG:", w)
if not stopp and not warn:
    print(f"OK: {len(n)} Künstler, {summe_n} kommende Termine, Stand {neu.get('stand')}")
sys.exit(2 if stopp else 0)
