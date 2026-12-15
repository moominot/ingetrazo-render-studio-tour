# SPDX-License-Identifier: GPL-3.0-or-later
"""The viewer's three newer features: tag HTML (contract + safety), full-screen map, tunnel transition."""
import copy
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_export import assets, codes, manifest  # noqa: E402,F401
from visita_virtual.export import build_html, validate_manifest  # noqa: E402

JS = (Path(__file__).resolve().parents[1] / "visita_virtual" / "export" / "templates" / "visor.js").read_text(encoding="utf-8")


def _html(tmp_path, assets, m=None, **kw):
    return build_html(m or manifest(), assets, tmp_path / "v.html", **kw).read_text(encoding="utf-8")


# ---- tag html: contract and validation -------------------------------------------------

def test_tag_html_must_be_text(assets):
    m = manifest()
    m["points"][0]["tags"][0]["html"] = "<b>x</b>"
    assert validate_manifest(m, assets) == []
    m["points"][0]["tags"][0]["html"] = None
    assert validate_manifest(m, assets) == []
    for bad in (5, ["<b>"], {"a": 1}, True):
        m["points"][0]["tags"][0]["html"] = bad
        issues = validate_manifest(m, assets)
        assert codes(issues) == {"tag_html"} and issues[0]["point"] == "a" and issues[0]["field"] == "tags[0]"


def test_tag_html_reaches_the_page_and_cannot_close_the_script(tmp_path, assets):
    m = manifest()
    m["points"][0]["tags"][0].update(text="L1\nL2", html="<p>Hi</p></script><script>alert(1)</script><!--")
    html = _html(tmp_path, assets, m)
    assert '"html"' in html and "L1\\nL2" in html
    assert html.count("</script>") == 2 and "<!--" not in html.split("window.TOUR=")[1].split("</script>")[0]


def test_viewer_has_a_whitelist_and_safe_links():
    m = re.search(r"var OKT = \{([^}]*)\}", JS)
    assert set(re.findall(r"(\w+): 1", m.group(1))) == {"B", "STRONG", "I", "EM", "U", "BR", "P", "UL", "OL", "LI", "H3", "H4", "A", "IMG"}
    assert "DOMParser" in JS  and "tb.innerHTML" not in JS     # rebuilt node by node, never innerHTML
    assert 'rel", "noopener noreferrer"' in JS and 'target", "_blank"' in JS and "(https?:\\/\\/|mailto:)" in JS
    assert "white-space:pre-line" in (Path(__file__).resolve().parents[1] / "visita_virtual/export/templates/base.css").read_text(encoding="utf-8")


# ---- full-screen map and tunnel: the generated page carries the pieces ------------------------

def test_page_has_the_fullscreen_map(tmp_path, assets):
    html = _html(tmp_path, assets)
    for needle in ('id="mapov"', 'id="mapbtn"', 'id="mapexp"', 'id="mapbig"', 'id="mtabs"', 'id="mapclose"', 'role="dialog"'):
        assert needle in html
    assert "env(safe-area-inset-top)" in html and "prefers-reduced-motion" in html
    assert "closeBig" in html and '"Escape"' in html and "pickBig" in html
    assert "mapexp: \"Amplia el mapa\"" in html and "mapclose: \"Cerrar el mapa\"" in html          # texts in the three languages
    assert 'map: "Map"' in html


def test_page_has_the_tunnel(tmp_path, assets):
    html = _html(tmp_path, assets)
    assert "uniform sampler2D t,t2" in html and "function fx(" in html and "function stepTr(" in html
    assert "requestAnimationFrame" in html
    assert "canFx" in html and "gy.on" in JS.split("function canFx()")[1].split("\n")[0]       # gyroscope keeps the plain fade
    assert "isVR()" in JS.split("function canFx()")[1].split("\n")[0] and "xr.s" in JS.split("function canFx()")[1].split("\n")[0]
    assert re.search(r"if \(c\.rm\)", JS)                                                      # reduced motion: plain melt


# ---- safety, run in a real browser (Chrome/Edge headless) -------------------------------------

def _browser():
    for p in (os.environ.get("CHROME_BIN"), shutil.which("chrome"), shutil.which("google-chrome"), shutil.which("chromium"), shutil.which("msedge"),
              r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
              r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe", r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"):
        if p and Path(p).is_file():
            return p
    return None


EVIL = ('<h3>T<script>document.title="PWN1"</script></h3>'
        '<img src=x onerror="document.title=\'PWN2\'">'
        '<svg onload="document.title=\'PWN3\'"><circle r=1></circle></svg>'
        '<iframe srcdoc="<script>parent.document.title=\'PWN4\'</script>"></iframe><style>body{display:none}</style>'
        '<p onclick="document.title=\'PWN5\'" style="position:fixed">ok <b onmouseover="document.title=\'PWN6\'">bold</b></p>'
        '<a href="javascript:document.title=\'PWN7\'">a</a><a href=" jav&#x09;ascript:document.title=\'PWN8\'">b</a>'
        '<a href="data:text/html,x">c</a><a href="https://example.org/x" onclick="document.title=\'PWN9\'">good</a>'
        '<form action="https://evil.example"><input name=x></form>'
        '<img src="https://evil.example/t.gif" alt="remote"><img src="data:image/svg+xml;base64,PHN2Zy8+" alt="svg">'
        '<img src="javascript:document.title=\'PWN11\'"><img src=" data:image/png;base64,AAAA" onerror="document.title=\'PWN12\'" alt="pic" width="40" height="30" style="x">')


@pytest.mark.skipif(_browser() is None, reason="no Chrome/Edge found")
def test_malicious_tag_runs_nothing_in_a_browser(tmp_path, assets):
    m = copy.deepcopy(manifest())
    m["title"] = "SAFE"
    m["points"][0]["tags"] = [{"yaw": 0, "pitch": 0, "text": "plain <b>not bold</b>\nline 2", "html": EVIL}]
    m["points"][1]["tags"] = [{"yaw": 0, "pitch": 0, "text": "<script>document.title='PWN10'</script>"}]
    out = build_html(m, assets, tmp_path / "evil.html")
    r = subprocess.run([_browser(), "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={tmp_path / 'prof'}",
                        "--virtual-time-budget=4000", "--dump-dom", out.as_uri()], capture_output=True, timeout=90)
    dom = r.stdout.decode("utf-8", "replace")
    assert "<title>SAFE" in dom or "SAFE · A" in dom
    assert "PWN" not in dom.split("<body")[0]                                  # title untouched: nothing ran
    body = dom.split('<div id="marks"')[1].split('<div id="fade"')[0]
    assert "<script" not in body and "<iframe" not in body and "<svg onload" not in body and "<form" not in body
    assert " onclick" not in body and " onmouseover" not in body and "javascript:" not in body and "data:text" not in body and "style=\"position" not in body
    assert 'href="https://example.org/x" target="_blank" rel="noopener noreferrer"' in body
    assert body.count("<img") == 1 and 'src="data:image/png;base64,AAAA"' in body and 'width="40" height="30"' in body   # only the embedded one survives
    assert "evil.example/t.gif" not in body and "svg+xml" not in body and "onerror" not in body
    assert "<b>bold</b>" in body and "plain &lt;b&gt;not bold&lt;/b&gt;" in body        # plain text stays text


def test_viewer_only_takes_embedded_images():
    assert "data:image\\/(jpeg|png|webp);base64[,]" in JS and "lightbox" in JS and "closeLightbox" in JS
    assert "http" not in JS.split("var IMGRE")[1].split("\n")[0]


# ---- pictures named in the tag (``data-img``), written once in ``images`` -------------------------

_PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg=="


def test_build_sends_each_named_picture_once_and_only_the_used_ones(tmp_path, assets):
    m = copy.deepcopy(manifest())
    m["images"] = {"u1": _PNG, "unused": _PNG}
    for p in m["points"][:2]:
        p["tags"] = [{"yaw": 0, "pitch": 0, "text": "t", "html": '<img data-img="u1" alt="a" width="1" height="1">'}]
    html = _html(tmp_path, assets, m)
    assert html.count(_PNG) == 1 and '"unused"' not in html
    m["images"] = {"u1": _PNG}
    m["points"][0]["tags"][0]["html"] = '<img data-img="nope">'
    assert any(i["code"] == "image_unknown" for i in validate_manifest(m, assets))


def test_viewer_resolves_names_from_the_dictionary_only():
    body = JS.split("function copyClean")[1].split("function cleanHtml")[0]
    assert 'getAttribute("data-img")' in body and "hasOwnProperty" in body and "T.images" in body


@pytest.mark.skipif(_browser() is None, reason="no Chrome/Edge found")
def test_malicious_data_img_runs_nothing_in_a_browser(tmp_path, assets, monkeypatch):
    from visita_virtual.export import build as _build
    monkeypatch.setattr(_build, "validate_manifest", lambda *a, **k: [])      # the validator would refuse it: test the viewer, the last guard
    m = copy.deepcopy(manifest())
    m["title"] = "SAFE"
    m["images"] = {"ok": _PNG}
    html = ('<img data-img="ok" alt="good" width="1" height="1" onerror="document.title=\'PWN1\'">'
            '<img data-img="__proto__"><img data-img="constructor"><img data-img="toString"><img data-img="nope">'
            '<img data-img="ok&quot; onerror=&quot;document.title=\'PWN2\'" alt="q">'
            '<img data-img="ok" src="https://evil.example/t.gif">')
    m["points"][0]["tags"] = [{"yaw": 0, "pitch": 0, "text": "t", "html": html}]
    out = build_html(m, assets, tmp_path / "evil.html")   # (the page is built from the manifest as it is; the viewer is the last guard)
    r = subprocess.run([_browser(), "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={tmp_path / 'prof'}",
                        "--virtual-time-budget=4000", "--dump-dom", out.as_uri()], capture_output=True, timeout=90)
    dom = r.stdout.decode("utf-8", "replace")
    assert "PWN" not in dom.split("<body")[0]
    body = dom.split('<div id="marks"')[1].split('<div id="fade"')[0]
    assert "onerror" not in body and "evil.example" not in body
    assert body.count("<img") == 2 and body.count(_PNG) == 2         # the two that name "ok" (the dictionary's own picture)
