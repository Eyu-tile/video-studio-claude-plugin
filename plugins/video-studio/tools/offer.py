#!/usr/bin/env python3
"""Offer cards for ads from a checked spec: prices, discounts, codes and deadlines computed, never typed.

  vs offer check work/offer.json                       validate and print every derived fact
  vs offer apply work/offer.json work/edl.json -o work/edl.offer.json [--today 2026-12-08]

offer.json:
  {"currency": "$", "price": 49, "discount_pct": 30,           (or "sale_price": 34.3; both = must agree)
   "code": "GLOW30", "ends": "2026-12-12", "cta": "Shop now", "url": "example.com",
   "cards": [{"type": "price-drop", "at": 2.0, "dur": 2.5},
             {"type": "code", "at": 6.0},
             {"type": "countdown", "at": 9.0},
             {"type": "end-card", "dur": 3.0}],                 ("at" defaults to the end for end-card)
   "style": {"accent": "#E6261F", "text": "#FFFFFF", "box": "#111111", "pos": "center", "font": "Inter"}}

Every number on screen comes from code: sale price, percent off and saving are derived from what the spec gives
and checked against each other; the countdown is counted from --today. The cards are written as EDL texts tagged
"offer", so `apply` can be re-run after any change to the spec and replaces its own cards only.
"""
import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from vs_common import die, load_json, save_json, total_duration  # noqa: E402

TYPES = ("price-drop", "price", "saving", "code", "countdown", "cta", "end-card")


def money(v, cur):
    v = round(float(v) + 1e-9, 2)
    s = f"{v:,.0f}" if abs(v - round(v)) < 0.005 else f"{v:,.2f}"
    return f"{cur}{s}" if len(cur) <= 1 or not cur.isalpha() else f"{s} {cur}"


def facts(spec, today=None):
    """Derived facts, or SystemExit with every problem listed."""
    errs = []
    cur = spec.get("currency", "$")
    price = spec.get("price")
    if not isinstance(price, (int, float)) or price <= 0:
        errs.append("price: a number above 0 is required")
    sale, pct = spec.get("sale_price"), spec.get("discount_pct")
    out = {"currency": cur}
    if not errs:
        if sale is None and pct is None:
            sale = price
        if pct is not None and (not isinstance(pct, (int, float)) or not 0 < pct < 100):
            errs.append("discount_pct: between 0 and 100")
        if sale is not None and (not isinstance(sale, (int, float)) or sale <= 0 or sale > price):
            errs.append("sale_price: above 0 and not above price")
        if not errs:
            if sale is None:
                sale = round(price * (1 - pct / 100), 2)
            calc_pct = round((price - sale) / price * 100, 1)
            if pct is not None and abs(calc_pct - pct) > 0.6:
                errs.append(f"sale_price {sale} is {calc_pct}% off {price}, not the {pct}% given")
            out.update(price=price, sale_price=sale, discount_pct=pct if pct is not None else round(calc_pct),
                       saving=round(price - sale, 2), price_text=money(price, cur), sale_text=money(sale, cur),
                       saving_text=money(price - sale, cur))
    if spec.get("ends"):
        try:
            end = dt.date.fromisoformat(str(spec["ends"])[:10])
            now = today or dt.date.today()
            days = (end - now).days
            if days < 0:
                errs.append(f"ends: {end} is in the past (today {now})")
            out["days_left"] = days
            out["countdown_text"] = ("Last day" if days == 0 else "Ends tomorrow" if days == 1
                                     else f"Ends in {days} days" if days <= 14 else f"Ends {end.strftime('%B')} {end.day}")
        except ValueError:
            errs.append("ends: use YYYY-MM-DD")
    for k, c in enumerate(spec.get("cards", [])):
        if c.get("type") not in TYPES:
            errs.append(f"cards[{k}].type: one of {', '.join(TYPES)}")
        if c.get("type") == "code" and not spec.get("code"):
            errs.append(f"cards[{k}]: a code card needs \"code\"")
        if c.get("type") == "countdown" and not spec.get("ends"):
            errs.append(f"cards[{k}]: a countdown card needs \"ends\"")
        if c.get("type") in ("price-drop", "saving") and "sale_price" in out and out["sale_price"] >= out["price"]:
            errs.append(f"cards[{k}]: a {c['type']} card needs a discount (\"discount_pct\", or a \"sale_price\" "
                        f"below \"price\")")
    if errs:
        die("offer spec problems:\n  " + "\n  ".join(errs))
    return out


def cards(spec, f, total):
    st = spec.get("style", {})
    accent, txt, box = st.get("accent", "#E6261F"), st.get("text", "#FFFFFF"), st.get("box", "#111111")
    pos, font = st.get("pos", "center"), st.get("font")
    out = []

    def add(text, at, dur, size=0.085, color=txt, bx=box, p=pos, anim="pop"):
        t = {"text": text, "start": round(max(0.0, at), 3), "end": round(min(total, at + dur), 3), "pos": p,
             "size": size, "color": color, "box": bx, "anim": anim, "source": "offer"}
        if font:
            t["font"] = font
        if t["end"] - t["start"] > 0.1:
            out.append(t)
        else:
            print(f"warning: \"{text.splitlines()[0][:24]}\" at {at:.2f}s is past the end of the edit ({total:.2f}s): "
                  f"not added; move its \"at\" earlier", file=sys.stderr)

    off = f"-{f['discount_pct']:g}%" if f.get("discount_pct") else ""
    for c in spec.get("cards", []):
        ty, dur = c["type"], float(c.get("dur", 2.5))
        at = float(c["at"]) if "at" in c else (total - dur if ty == "end-card" else 0.0)
        if ty == "price-drop":
            add(f"Was {f['price_text']}", at, min(1.0, dur / 2), size=0.06, bx=box)
            add(f"Now {f['sale_text']}  {off}".strip(), at + min(1.0, dur / 2), dur - min(1.0, dur / 2), bx=accent)
        elif ty == "price":
            add(f"{f['sale_text']}", at, dur, bx=accent)
        elif ty == "saving":
            add(f"Save {f['saving_text']}", at, dur, bx=accent)
        elif ty == "code":
            add(f"Code {spec['code']}" + (f"  {off}" if off else ""), at, dur, bx=accent)
        elif ty == "countdown":
            add(f["countdown_text"], at, dur, size=0.07)
        elif ty == "cta":
            add(spec.get("cta", "Shop now"), at, dur, bx=accent, p="bottom")
        elif ty == "end-card":
            lines = [spec.get("cta", "Shop now")]
            if f.get("discount_pct") and spec.get("code"):
                lines.append(f"{off} with code {spec['code']}")
            elif f.get("sale_price") and f["sale_price"] < f["price"]:
                lines.append(f"Now {f['sale_text']}")
            if spec.get("url"):
                lines.append(spec["url"])
            add("\n".join(lines), at, dur, size=0.075, bx=accent, anim="fade")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    c.add_argument("spec")
    c.add_argument("--today")
    p = sub.add_parser("apply")
    p.add_argument("spec")
    p.add_argument("edl")
    p.add_argument("-o", "--out", required=True)
    p.add_argument("--today")
    a = ap.parse_args()
    spec = load_json(a.spec)
    try:
        today = dt.date.fromisoformat(a.today) if a.today else None
    except ValueError:
        die(f"--today {a.today}: use YYYY-MM-DD")
    f = facts(spec, today)
    if a.cmd == "check":
        print(json.dumps(f, indent=1, ensure_ascii=False))
        return
    edl = load_json(a.edl)
    total = total_duration(edl)
    new = cards(spec, f, total)
    texts = [t for t in edl.get("texts", []) if t.get("source") != "offer"] + new
    save_json(a.out, dict(edl, texts=sorted(texts, key=lambda t: t["start"])))
    for t in new:
        print(f"{t['start']:6.2f}-{t['end']:6.2f}  {t['text'].replace(chr(10), ' / ')}")
    srt = sorted(new, key=lambda t: t["start"])
    for x, y in zip(srt, srt[1:]):
        if y["start"] < x["end"] - 0.05 and x["pos"] == y["pos"]:
            print(f"warning: \"{x['text'][:24]}\" and \"{y['text'][:24]}\" overlap at {y['start']:.2f}s "
                  f"in the same place: move one card (\"at\") or give it another \"pos\"", file=sys.stderr)
    print(f"{len(new)} offer card(s) -> {a.out}")


if __name__ == "__main__":
    main()
