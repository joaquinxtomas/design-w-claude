"""Run with: pip install pytest playwright && playwright install chromium && pytest tests/test_web.py"""
import re
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "plugins/capas/skills/web-page/scripts/check_web.py"
PAGE = """<!doctype html><html lang="es-AR"><head><meta charset="utf-8"><title>Pastas caseras en Barrio Norte | Fonda Lucero</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="robots" content="noindex">
<meta name="description" content="Pastas del día y vino por copa. Jueves a sábados de 18 a 2.">
<meta property="og:title" content="Fonda Lucero"><meta property="og:description" content="Pastas"><meta property="og:image" content="https://fonda.example/p.jpg">
<link rel="canonical" href="https://fonda.example/"><link rel="icon" href="data:,">
<style>body{margin:0;font:18px/1.5 sans-serif;color:#222;background:#fff}main{padding:16px}.b{display:inline-block;padding:14px 20px;background:#7a1f1f;color:#fff}</style>
<script type="application/ld+json">{"@context":"https://schema.org","@type":"Restaurant","name":"Fonda Lucero","telephone":"+54 11 5555-0000",
"address":{"@type":"PostalAddress","streetAddress":"Calle Falsa 123"},"openingHours":"Th-Sa 18:00-02:00"}</script></head>
<body><header><a class="b" href="https://reservas.example/lucero">Reservar mesa</a></header><main><h1>Fonda Lucero</h1><p>Pastas caseras. Mirá <a href="#carta">la carta</a>.</p>
<section id="carta"><h2>Carta</h2><p>Ravioles</p></section><h2>Cómo llegar</h2><p>Calle Falsa 123</p><a class="b" href="tel:+541155550000">Llamar</a></main></body></html>"""


def run(tmp, html=PAGE, mode="demo", *extra):
    f = tmp / "index.html"
    f.write_text(html, encoding="utf-8")
    r = subprocess.run([sys.executable, SCRIPT, f, "--mode", mode, "--cta", "Reservar", "--must", "Calle Falsa 123", *extra],
                       capture_output=True, text=True)
    assert "Traceback" not in r.stderr, r.stderr
    return r.returncode, r.stdout


def test_good_demo_passes(tmp_path):
    code, out = run(tmp_path, PAGE, "demo", "--shots", str(tmp_path / "s"))
    assert code == 0 and "WARN" not in out, out
    assert sorted(p.name for p in (tmp_path / "s").iterdir()) == ["1440.png", "375.png", "768.png"]
    assert "https://reservas.example/lucero" in out


def test_live_needs_to_be_indexable(tmp_path):
    assert "FAIL  indexable" in run(tmp_path, PAGE, "live")[1]
    assert run(tmp_path, PAGE.replace('<meta name="robots" content="noindex">', ""), "live")[0] == 0


@pytest.mark.parametrize("old, new, expected", [
    ("Calle Falsa 123</p>", "Calle Falsa 321</p>", "fact 'Calle Falsa 123'"),
    ("Calle Falsa 123</p>", "Calle Falsa 321</p>", "Restaurant address"),
    ('"telephone":"+54 11 5555-0000"', '"telephone":"+54 11 4444-1111"', "Restaurant telephone"),
    ('"@type":"Restaurant",', '"@type":"Restaurant"', "invalid JSON"),
    ('href="#carta"', 'href="#menu"', "no such section: #menu"),
    ('href="#carta"', 'href="#"', "links have a destination"),
    ("<p>Ravioles</p>", '<img src="no.jpg">', "no alt on no.jpg"),
    ("<p>Ravioles</p>", '<img src="no.jpg" alt="x">', "images load: no.jpg"),
    ("<p>Ravioles</p>", '<div style="width:600px">ancho</div>', "375 px fits the screen"),
    ("<p>Ravioles</p>", '<p style="color:#bbb">Ravioles</p>', "375 px contrast"),
    ("<p>Ravioles</p>", '<button style="width:18px;height:18px;padding:0">x</button>', "touch size"),
    ("<p>Ravioles</p>", '<input type="text">', "form labels"),
    ("<p>Ravioles</p>", "<script>throw new Error('roto')</script>", "JavaScript: roto"),
    ("<h1>Fonda Lucero</h1>", '<div style="height:900px"></div><h1>Fonda Lucero</h1>', None),
    ('<header><a class="b" href="https://reservas.example/lucero">Reservar mesa</a></header>', "", "first phone screen"),
    ("<h1>Fonda Lucero</h1>", "<p>Fonda Lucero</p>", "one h1"),
])
def test_problems_are_found(tmp_path, old, new, expected):
    assert old in PAGE
    code, out = run(tmp_path, PAGE.replace(old, new, 1))
    if expected is None:
        assert code == 0, out
    else:
        assert code == 1 and any(expected in l and l.startswith("FAIL") for l in out.splitlines()), out


def test_pending_marks(tmp_path):
    html = PAGE.replace("<p>Ravioles</p>", "<p>[DATO PENDIENTE: precio]</p>")
    code, out = run(tmp_path, html)
    assert code == 0 and re.search(r"WARN  pending: \[DATO PENDIENTE: precio\]", out)
    assert "FAIL  pending" in run(tmp_path, html, "live")[1]


def test_text_over_a_photo_is_left_to_the_eye(tmp_path):
    html = PAGE.replace("<p>Ravioles</p>", '<div style="background-image:linear-gradient(#fff,#eee)"><p style="color:#fff">Ravioles</p></div>')
    code, out = run(tmp_path, html)
    assert code == 0 and "375 px text over images or gradients: 1" in out
