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
    for needle in ('id="mapov"', 'id="navbtn"', 'id="infobtn"', 'id="mapexp"', 'id="mapbig"', 'id="mtabs"', 'id="mapclose"', 'role="dialog"'):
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
    before = _html(tmp_path, assets, copy.deepcopy(m)).count(_PNG)             # (without Pillow the test's panoramas are this same picture)
    m["images"] = {"u1": _PNG, "unused": _PNG}
    for p in m["points"][:2]:
        p["tags"] = [{"yaw": 0, "pitch": 0, "text": "t", "html": '<img data-img="u1" alt="a" width="1" height="1">'}]
    html = _html(tmp_path, assets, m)
    assert html.count(_PNG) == before + 1 and '"unused"' not in html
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


# ---- linked videos ------------------------------------------------------------------------------

_YT = '<a href="https://www.youtube.com/watch?v=dQw4w9WgXcQ" data-video="youtube">▶ YouTube</a>'
_MP4 = '<a href="https://cdn.example.org/clip.mp4" data-video="file">▶ clip.mp4</a>'
_VIDEOS = "<p>Intro</p>" + _YT + _MP4


def test_viewer_frames_only_what_it_builds_itself():
    body = JS.split("function parseVideo")[1].split("function dimOf")[0]
    assert 'sandbox", "allow-scripts allow-same-origin allow-presentation"' in body and 'referrerpolicy", "strict-origin-when-cross-origin"' in body
    assert "youtube-nocookie.com/embed/" in body and "player.vimeo.com/video/" in body
    assert 'u.protocol !== "https:"' in body and "src = info.url" in body
    assert "setAttribute(\"src\"" not in body.split("function videoNode")[1].split("play.addEventListener")[0]       # nothing is loaded before the person presses play
    assert "allow-top-navigation" not in body and "allow-forms" not in body and "allow-popups" not in body          # the minimum
    assert "tb.innerHTML" not in JS


def _dump(tmp_path, url):
    r = subprocess.run([_browser(), "--headless=new", "--disable-gpu", "--no-sandbox", f"--user-data-dir={tmp_path / 'prof'}",
                        "--virtual-time-budget=4000", "--dump-dom", url], capture_output=True, timeout=90)
    dom = r.stdout.decode("utf-8", "replace")
    return dom.split('<div id="marks"')[1].split('<div id="fade"')[0]


def _video_manifest(html):
    m = copy.deepcopy(manifest())
    m["title"] = "SAFE"
    m["points"][0]["tags"] = [{"yaw": 0, "pitch": 0, "text": "t", "html": html}]
    return m


@pytest.mark.skipif(_browser() is None, reason="no Chrome/Edge found")
def test_from_a_file_a_service_video_is_a_link_and_a_file_video_can_play(tmp_path, assets):
    out = build_html(_video_manifest(_VIDEOS), assets, tmp_path / "v.html")
    body = _dump(tmp_path, out.as_uri())
    assert "<iframe" not in body                                                          # nothing is framed, nothing is asked of the network
    assert body.count('class="vid"') == 2
    assert 'href="https://www.youtube.com/watch?v=dQw4w9WgXcQ"' in body and 'target="_blank" rel="noopener noreferrer"' in body
    youtube = body.split('class="vid"')[1]
    assert "vplay" not in youtube.split("</div></div>")[0].split('class="vid"')[0] and "vframe" not in youtube.split("<a ")[0]     # only the link, no empty box
    assert body.count("vplay") == 1 and "<video" not in body                               # the .mp4 has its play button; the video loads only on press
    assert 'data-video' not in body


@pytest.mark.skipif(_browser() is None, reason="no Chrome/Edge found")
def test_served_over_http_the_video_waits_for_a_press_and_a_lying_link_is_plain(tmp_path, assets, monkeypatch):
    import functools
    import http.server
    import threading
    from visita_virtual.export import build as _build
    monkeypatch.setattr(_build, "validate_manifest", lambda *a, **k: [])               # the viewer is the last guard: test it with what the validator refuses
    lying = ('<a href="https://evil.example/v" data-video="youtube">evil</a><a href="https://vimeo.com/76979871" data-video="youtube">kind</a>'
             '<a href="javascript:x" data-video="file">js</a><a href="http://cdn.example.org/a.mp4" data-video="file">plain http</a>')
    build_html(_video_manifest(_VIDEOS + lying), assets, tmp_path / "v.html")
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(tmp_path))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        body = _dump(tmp_path, f"http://127.0.0.1:{server.server_address[1]}/v.html")
    finally:
        server.shutdown()
        server.server_close()
    assert body.count('class="vid"') == 2 and body.count("vplay") == 2 and "<iframe" not in body and "<video" not in body
    assert body.count('class="vframe"') == 2
    assert "evil.example" in body and "<a " in body                                       # the lying ones are links to nowhere dangerous (or just their text)
    assert 'class="vid"' not in body.split("evil")[1].split("plain http")[0]


# ---- Cardboard: the floor menu (map first, settings folded under it, centre dot) ----------------

def test_cardboard_menu_shows_the_map_first_and_opens_the_settings_apart(tmp_path, assets):
    body = JS.split("function fillMenu()")[1].split("function vrAct")[0]
    assert body.index('"vrmap"') < body.index('btn("opts"') < body.index('btn("info"') and 'btn("exit"' not in body
    card = JS.split("function fillSettings()")[1].split("function refresh")[0]
    for what in ('btn("smaller"', 'btn("bigger"', '"dot"', '"zoom"', 'btn("exit"', 'btn("close"'):
        assert what in card
    assert 'CARDPITCH = 4' in JS and ".vrset{" in _html(tmp_path, assets)          # at eye level, over the rest
    for key in ("vropts", "vrdot"):
        assert len(re.findall(rf"\b{key}: \"", JS)) == 3


def test_cardboard_centre_dot_is_remembered_and_keeps_the_dot_in_sight():
    assert 'localStorage.getItem("visita-vrdot")' in JS and 'localStorage.setItem("visita-vrdot"' in JS
    assert 'vrDot && o === "0" ? "1" : o' in JS          # off: only when there is something to click, as before


def test_cardboard_labels_are_zoomed_before_they_open_and_their_text_opens_aside():
    c = {k: float(v) for k, v in re.findall(r"\b(TAG_DWELL|CARDTURN|ZOOM_WAIT|ZOOM_IN) = (\d+)", JS)}
    assert c["TAG_DWELL"] > c["ZOOM_WAIT"] + c["ZOOM_IN"] and c["CARDTURN"] >= 30
    assert "vrCard = pair(box, o.yaw + CARDTURN" in JS


def test_cardboard_gaze_zoom_has_its_switch_and_keeps_off_the_controls():
    consts = {k: float(v) for k, v in re.findall(r"\b(ZOOM[A-Z_]*) = (-?[\d.]+)", JS)}
    assert consts["ZOOM"] > 1 and consts["ZOOM_OUT"] < consts["ZOOM_IN"] and consts["ZOOM_STILL"] < consts["ZOOM_LEAVE"]
    busy = re.search(r"var busy = (.*);", JS).group(1)
    for what in ("!zm.on", "st.busy", "vrMenu", "overCard()", "vrVid", 'vg.key.indexOf("tag:") !== 0', "ZOOM_FLOOR", "gazed(b)"):
        assert what in busy
    assert 'localStorage.getItem("visita-vrzoom") === "1"' in JS and 'toggle("zoom"' in JS


def test_cardboard_menu_opens_the_project_information():
    body = JS.split("function openInfo()")[1].split("function openVideo")[0]
    for what in ("T.title", "T.subtitle", "T.info", "p.text", 'btn("close"', 'btn("up"', 'btn("down"', '"vrbody tb"'):
        assert what in body
    assert 'btn("info"' in JS.split("function fillMenu()")[1].split("function vrAct")[0]


def test_cardboard_settings_card_has_no_text_to_scroll():
    body = JS.split("function vrScroll()")[1].split("function vrGaze")[0]
    assert "if (!a) return false;" in body          # without it the drawing loop died as the settings opened


def test_the_gyroscope_turns_the_marks_and_presses_what_is_looked_at():
    css = (Path(__file__).resolve().parents[1] / "visita_virtual" / "export" / "templates" / "base.css").read_text(encoding="utf-8")
    assert "function rollOf(b)" in JS and "if (gy.on) autoGaze(b)" in JS
    assert "rotate(var(--ro,0deg))" in css
    off = JS.split("function gyroOff()")[1].split("\n")[0]
    assert "autoOff()" in off and 'classList.remove("gyro")' in off


def test_a_tag_shows_its_text_only_when_it_is_opened():
    css = (Path(__file__).resolve().parents[1] / "visita_virtual" / "export" / "templates" / "base.css").read_text(encoding="utf-8")
    shown = [l for l in css.splitlines() if ".tt" in l and "opacity:1" in l]
    assert len(shown) == 1 and shown[0].startswith(".tag.open .tt{")


def test_every_word_of_the_viewer_is_in_its_three_languages():
    import re
    words = [set(re.findall(r"(\w+): \"", JS.split(f"    {lang}: {{", 1)[1].split("}", 1)[0])) for lang in ("ca", "es", "en")]
    assert words[0] == words[1] == words[2] and {"vrlow", "vrsound", "vclose"} <= words[0]


def test_the_movement_is_smoothed_unless_it_is_turned_off():
    c = {k: float(v) for k, v in re.findall(r"\b(SOFT[A-Z]*) = (-?[\d.]+)", JS)}
    assert 1 / (2 * 3.1416 * c["SOFTGAIN"]) < .5                  # degrees the picture can stay behind the head in a turn
    assert 'localStorage.getItem("visita-vrsoft") !== "0"' in JS and 'toggle("soft"' in JS and "sensed(e, performance.now())" in JS


def test_a_video_always_opens_on_the_whole_screen_with_its_buttons_in_one_row(tmp_path, assets):
    assert "bigVideo(info, text" in JS.split("play.addEventListener")[1].split("});")[0] and "vbig" not in JS and "vfull" not in JS
    css = _html(tmp_path, assets)
    assert ".vrcard.vrbar{z-index:3;width:max-content}" in css and ".vrbar .vrrow{flex-wrap:nowrap}" in css


def test_staring_at_a_switch_presses_it_only_once():
    """The viewer's own autoGaze, with the clock, the look and the picture that loads made up."""
    qml = pytest.importorskip("PySide6.QtQml")
    from PySide6.QtCore import QCoreApplication
    app = QCoreApplication.instance() or QCoreApplication([])
    gaze = "  function autoGaze(b) {" + JS.split("  function autoGaze(b) {")[1].split("\n  }\n")[0] + "\n  }\n"
    run = """(function (stare) {
      var NOW = 0, performance = { now: function () { return NOW; } }, AUTO = 1400, AUTOAWAY = 32, D2R = Math.PI / 180, marks = [], ptrs = {}, sw = null, lb = null, big = {};
      var st = { cur: "p", busy: false }, ag = { key: null, t0: 0, mute: null, cur: "p", tag: null, at: -999 }, presses = 0, ready = 0, button = {}, looking = true;
      function autoRing() {}
      function autoTarget() {
        if (st.busy || sw || lb || big.open || Object.keys(ptrs).length || !looking) return null;
        return { k: button, run: function () { presses++; st.busy = true; ready = NOW + 700; } };      /* as choose(): a picture loads and fades in */
      }
      %s
      for (; NOW < 12000; NOW += 16) { if (st.busy && NOW >= ready) st.busy = false; looking = stare || NOW < 5000 || NOW > 5600; autoGaze(); }
      return presses;
    })""" % gaze
    engine = qml.QJSEngine()
    press = engine.evaluate(run)
    assert not press.isError(), press.toString()
    assert press.call([qml.QJSValue(True)]).toInt() == 1          # staring on
    assert press.call([qml.QJSValue(False)]).toInt() == 2         # looking away and back
    assert app is not None
