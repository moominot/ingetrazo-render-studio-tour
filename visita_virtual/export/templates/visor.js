/* 360 viewer, no dependencies (WebGL1). IngeTrazo · Visita virtual. License: GPL-3.0-or-later.
   Angles: yaw in degrees, 0 = +Y of the model, clockwise seen from above; pitch 0 = horizon, + up. */
(function () {
  "use strict";
  var T = window.TOUR, IMG = window.PANOS || {}, D2R = Math.PI / 180;
  var $ = function (id) { return document.getElementById(id); };

  /* ---------- texts of the viewer interface ---------- */
  var I18N = {
    ca: { panel: "Panell", view: "Vista", points: "Punts", gyro: "Giroscopi: mou el mòbil per mirar al voltant", cardboard: "Ulleres de cartró (Cardboard): posa el mòbil horitzontal",
          vr: "Ulleres de realitat virtual", fullscreen: "Pantalla completa", nogl: "Aquest navegador no pot mostrar el 360° (falta WebGL). Es mostra la imatge plana; fes servir la llista de punts per canviar de vista.",
          nogyro: "Aquest dispositiu no té giroscopi (o no deixa llegir-lo).", gyrodenied: "Permís del giroscopi denegat.", vrfail: "No s'ha pogut entrar en VR: ",
          loading: "Carregant…", loadfail: "No s'ha pogut carregar la imatge.", goto: "Vés a " },
    es: { panel: "Panel", view: "Vista", points: "Puntos", gyro: "Giroscopio: mueve el móvil para mirar alrededor", cardboard: "Gafas de cartón (Cardboard): pon el móvil en horizontal",
          vr: "Gafas de realidad virtual", fullscreen: "Pantalla completa", nogl: "Este navegador no puede mostrar el 360° (falta WebGL). Se muestra la imagen plana; usa la lista de puntos para cambiar de vista.",
          nogyro: "Este dispositivo no tiene giroscopio (o no deja leerlo).", gyrodenied: "Permiso del giroscopio denegado.", vrfail: "No se ha podido entrar en VR: ",
          loading: "Cargando…", loadfail: "No se ha podido cargar la imagen.", goto: "Ir a " },
    en: { panel: "Panel", view: "View", points: "Points", gyro: "Gyroscope: move your phone to look around", cardboard: "Cardboard headset: put the phone in landscape",
          vr: "Virtual reality headset", fullscreen: "Fullscreen", nogl: "This browser cannot show the 360° view (WebGL is missing). The flat image is shown; use the list of points to change view.",
          nogyro: "This device has no gyroscope (or does not allow reading it).", gyrodenied: "Gyroscope permission denied.", vrfail: "Could not enter VR: ",
          loading: "Loading…", loadfail: "The image could not be loaded.", goto: "Go to " }
  };
  var L = I18N[T.lang] || I18N.en;
  document.querySelectorAll("[data-i]").forEach(function (e) { e.textContent = L[e.getAttribute("data-i")] || ""; });
  document.querySelectorAll("[data-title]").forEach(function (e) { e.title = L[e.getAttribute("data-title")] || ""; e.setAttribute("aria-label", e.title); });

  var ICONS = {   /* optional icon of a tag (24x24 paths) */
    info: "M12 2a10 10 0 100 20 10 10 0 000-20zm1 15h-2v-6h2v6zm0-8h-2V7h2v2z",
    material: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z",
    door: "M5 21V3h14v18h-3V5H8v16zM13 11h2v2h-2z",
    window: "M4 3h16v18H4zM6 5v6h5V5zm7 0v6h5V5zM6 13v6h5v-6zm7 0v6h5v-6z",
    light: "M9 21h6v-1H9zm3-19a7 7 0 00-4 12.7V17h8v-2.3A7 7 0 0012 2z",
    plant: "M12 22v-8c-5 0-8-3-8-9 6 0 9 3 8 9 0-6 3-9 8-9 0 6-3 9-8 9z",
    stairs: "M3 21v-4h4v-4h4V9h4V5h6v16z",
    star: "M12 2l3 7 7 .6-5.3 4.7 1.7 7.3-6.4-3.8-6.4 3.8 1.7-7.3L2 9.6 9 9z"
  };

  var byId = {}; T.points.forEach(function (p) { byId[p.id] = p; });
  var cv = $("pano"), gl = null;
  try { gl = cv.getContext("webgl", { antialias: false }) || cv.getContext("experimental-webgl"); } catch (e) { gl = null; }
  var st = { yaw: 0, pitch: 0, fov: 90, cur: null, busy: false, tex: {}, order: [] };
  window.TOURVIEW = st;
  var dirty = true, marks = [], reqId = 0;

  /* ---------- image source: embedded (single file) or lazily loaded script (folder mode) ---------- */
  var waiting = {};
  window.__pano = function (id, uri) { IMG[id] = uri; flush(id, uri); };
  function flush(id, uri) { var w = waiting[id] || []; delete waiting[id]; w.forEach(function (cb) { cb(uri); }); }
  function getSrc(id, cb) {
    if (IMG[id]) return cb(IMG[id]);
    var f = (T._src || {})[id]; if (!f) return cb(null);
    (waiting[id] = waiting[id] || []).push(cb); if (waiting[id].length > 1) return;
    var s = document.createElement("script"); s.src = f; s.onerror = function () { flush(id, null); }; document.head.appendChild(s);
  }

  /* ---------- WebGL: one full-screen quad that samples the equirectangular image ---------- */
  var U = {}, NL = 0, LINKS = new Float32Array(24), maxTex = 2048;
  if (gl) {
    var sh = function (type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; };
    var pr = gl.createProgram();
    gl.attachShader(pr, sh(gl.VERTEX_SHADER, "attribute vec2 p;varying vec2 q;void main(){q=p;gl_Position=vec4(p,0.,1.);}"));
    gl.attachShader(pr, sh(gl.FRAGMENT_SHADER,
      "precision highp float;varying vec2 q;uniform sampler2D t;uniform vec3 F,R,U;uniform vec2 S;uniform float K,N;uniform vec3 L[8];uniform vec3 AC;" +
      "void main(){vec2 w=q*(1.+K*dot(q,q));vec3 d=normalize(F+R*w.x*S.x+U*w.y*S.y);" +
      "vec3 c=texture2D(t,vec2(.5+atan(d.x,d.y)/6.2831853,.5-asin(clamp(d.z,-1.,1.))/3.1415927)).rgb;" +
      "for(int i=0;i<8;i++){if(float(i)<N){float a=acos(clamp(dot(d,L[i]),-1.,1.));" +
      "c=mix(c,vec3(1.),smoothstep(.085,.075,a)*.9);c=mix(c,AC,smoothstep(.06,.05,a));}}" +
      "gl_FragColor=vec4(c,1.);}"));
    gl.linkProgram(pr);
    if (!gl.getProgramParameter(pr, gl.LINK_STATUS)) gl = null;
  }
  if (gl) {
    gl.useProgram(pr);
    var buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    var loc = gl.getAttribLocation(pr, "p"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
    ["t", "F", "R", "U", "S", "K", "N", "L", "AC"].forEach(function (n) { U[n] = gl.getUniformLocation(pr, n); });
    maxTex = gl.getParameter(gl.MAX_TEXTURE_SIZE) || 2048;
    var ac = (getComputedStyle(document.documentElement).getPropertyValue("--accent") || "").trim(), m = /^#([0-9a-f]{6})$/i.exec(ac);
    gl.uniform3f(U.AC, m ? parseInt(m[1].slice(0, 2), 16) / 255 : .8, m ? parseInt(m[1].slice(2, 4), 16) / 255 : .4, m ? parseInt(m[1].slice(4), 16) / 255 : .1);
  } else { document.body.classList.add("nogl"); }

  function texture(id, cb) {
    if (st.tex[id]) { touch(id); return cb(st.tex[id]); }
    getSrc(id, function (src) {
      if (!src) return cb(null);
      var im = new Image();
      im.onerror = function () { cb(null); };
      im.onload = function () {
        var src2 = im, w = im.width, h = im.height;
        if (w > maxTex) {                                   /* old phones: downscale to the maximum texture size */
          var c = document.createElement("canvas"); c.width = maxTex; c.height = Math.round(maxTex * h / w);
          c.getContext("2d").drawImage(im, 0, 0, c.width, c.height); src2 = c;
        }
        var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, src2);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
        st.tex[id] = t; touch(id);
        while (st.order.length > 4) {                       /* keep a few textures in GPU memory */
          var old = st.order.shift(); if (old === id) { st.order.push(old); break; }
          gl.deleteTexture(st.tex[old]); delete st.tex[old];
        }
        cb(t);
      };
      im.src = src;
    });
  }
  function touch(id) { var i = st.order.indexOf(id); if (i >= 0) st.order.splice(i, 1); st.order.push(id); }

  /* ---------- camera ---------- */
  function dir(yaw, pitch) { var c = Math.cos(pitch * D2R); return [c * Math.sin(yaw * D2R), c * Math.cos(yaw * D2R), Math.sin(pitch * D2R)]; }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function linkPitch(l) { return Math.min((l.pitch || 0) - 8, -4); }      /* arrows lie a bit below the horizon, on the floor */
  /* gyroscope: R = Rz(alpha)·Rx(beta)·Ry(gamma) (W3C: x east, y north, z up); the camera looks out of the back of the phone */
  var gy = { on: false, ev: null, off: 0 };
  function mulv(m, v) { return [m[0]*v[0]+m[1]*v[1]+m[2]*v[2], m[3]*v[0]+m[4]*v[1]+m[5]*v[2], m[6]*v[0]+m[7]*v[1]+m[8]*v[2]]; }
  function mm(a, b) { var o = []; for (var i = 0; i < 3; i++) for (var j = 0; j < 3; j++) o.push(a[3*i]*b[j] + a[3*i+1]*b[3+j] + a[3*i+2]*b[6+j]); return o; }
  function gyroRaw() {
    var e = gy.ev, a = e.alpha * D2R, b = e.beta * D2R, g = e.gamma * D2R;
    var Rz = [Math.cos(a), -Math.sin(a), 0, Math.sin(a), Math.cos(a), 0, 0, 0, 1];
    var Rx = [1, 0, 0, 0, Math.cos(b), -Math.sin(b), 0, Math.sin(b), Math.cos(b)];
    var Ry = [Math.cos(g), 0, Math.sin(g), 0, 1, 0, -Math.sin(g), 0, Math.cos(g)];
    var R = mm(mm(Rz, Rx), Ry), so = ((screen.orientation && screen.orientation.angle) || window.orientation || 0) * D2R;
    return { f: mulv(R, [0, 0, -1]), u: mulv(R, [Math.sin(so), Math.cos(so), 0]), r: mulv(R, [Math.cos(so), -Math.sin(so), 0]) };
  }
  function rotz(v, t) { var c = Math.cos(t), s = Math.sin(t); return [v[0]*c + v[1]*s, -v[0]*s + v[1]*c, v[2]]; }
  function gyroYaw() { var f = gyroRaw().f; return Math.atan2(f[0], f[1]) / D2R; }
  function basis() {
    if (gy.on && gy.ev) {
      var q = gyroRaw(), o = gy.off * D2R, f = rotz(q.f, o), r = rotz(q.r, o), u = rotz(q.u, o);
      st.yaw = Math.atan2(f[0], f[1]) / D2R; st.pitch = Math.asin(Math.max(-1, Math.min(1, f[2]))) / D2R;
      return { f: f, r: r, u: u };
    }
    var f = dir(st.yaw, st.pitch), r = [Math.cos(st.yaw * D2R), -Math.sin(st.yaw * D2R), 0];
    var u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    return { f: f, r: r, u: u };
  }
  var VRFOV = 95;
  function isVR() { return document.body.classList.contains("vr"); }
  function setLinkUniforms(on) {
    var ls = on && st.cur ? (byId[st.cur].links || []).slice(0, 8) : [];
    NL = ls.length;
    ls.forEach(function (l, i) { var d = dir(l.yaw, linkPitch(l)); LINKS[3*i] = d[0]; LINKS[3*i+1] = d[1]; LINKS[3*i+2] = d[2]; });
    gl.uniform1f(U.N, NL); gl.uniform3fv(U.L, LINKS);
  }
  function draw() {
    if (!gl) return;
    var w = cv.clientWidth, h = cv.clientHeight, dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    if (!st.cur || !st.tex[st.cur]) return;
    gl.bindTexture(gl.TEXTURE_2D, st.tex[st.cur]);
    var b = basis(), vr = isVR(), eyes = vr ? 2 : 1, ew = Math.floor(cv.width / eyes), asp = (w / eyes) / h;
    var th = Math.tan((vr ? VRFOV : st.fov) * D2R / 2), sx = asp >= 1 ? th : th * asp;
    gl.uniform3fv(U.F, b.f); gl.uniform3fv(U.R, b.r); gl.uniform3fv(U.U, b.u); gl.uniform1i(U.t, 0);
    gl.uniform1f(U.K, vr ? 0.22 : 0.0); gl.uniform2f(U.S, sx, sx / asp); setLinkUniforms(vr);
    for (var i = 0; i < eyes; i++) { gl.viewport(i * ew, 0, ew, cv.height); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    if (vr) gaze(b); else place(b);
  }
  function place(b) {                                  /* screen position of links and tags */
    var w = cv.clientWidth, h = cv.clientHeight, th = Math.tan(st.fov * D2R / 2), asp = w / h, tw = Math.min(240, w * .42);
    overlay.style.setProperty("--tw", tw + "px");      /* the width a tag's text may take: it must fit beside its icon */
    marks.forEach(function (m) {
      var d = dir(m.yaw, m.pitch), z = dot(d, b.f);
      if (z <= 0.05) { m.el.style.display = "none"; return; }
      var sx = asp >= 1 ? th : th * asp, x = dot(d, b.r) / z / sx, y = dot(d, b.u) / z / (sx / asp);
      m.el.style.display = ""; m.el.style.left = ((x + 1) / 2 * w) + "px"; m.el.style.top = ((1 - y) / 2 * h) + "px";
      if (m.el.classList.contains("tag")) { m.el.classList.toggle("near", Math.abs(x) < .3 && Math.abs(y) < .3); m.el.classList.toggle("flip", (x + 1) / 2 * w + tw + 24 > w); }   /* the text goes to the other side near the right edge */
    });
  }
  /* Cardboard: the link looked at for 1.4 s (or a tap) is followed */
  var gz = { id: null, t0: 0 }, reticle = $("reticle"), reticle2 = $("reticle2"), cap = $("cap"), cap2 = $("cap2");
  function gazed(b) {
    var best = null, bd = 10;
    (byId[st.cur].links || []).forEach(function (l) {
      var ang = Math.acos(Math.max(-1, Math.min(1, dot(dir(l.yaw, linkPitch(l)), b.f)))) / D2R;
      if (ang < bd) { bd = ang; best = l; }
    });
    return best;
  }
  function gaze(b) {
    var l = gazed(b), now = performance.now();
    if (!l || st.busy) { gz.id = null; reticle.style.setProperty("--p", 0); reticle2.style.setProperty("--p", 0); cap.textContent = cap2.textContent = ""; return; }
    if (gz.id !== l.to) { gz.id = l.to; gz.t0 = now; }
    var k = Math.min(1, (now - gz.t0) / 1400); reticle.style.setProperty("--p", k); reticle2.style.setProperty("--p", k);
    cap.textContent = cap2.textContent = byId[l.to].name; dirty = true;
    if (k >= 1) { gz.id = null; travel(l); }
  }
  function loop() { if (dirty || gy.on || vel[0] || vel[1]) { dirty = false; inertia(); draw(); } requestAnimationFrame(loop); }

  /* ---------- mouse, touch (drag + pinch), wheel, keyboard ---------- */
  var ptrs = {}, pinchD = 0, vel = [0, 0], lastT = 0;
  function clampv() { st.pitch = Math.max(-85, Math.min(85, st.pitch)); st.fov = Math.max(30, Math.min(110, st.fov)); }
  function inertia() {
    if (!vel[0] && !vel[1]) return;
    if (Object.keys(ptrs).length) { vel = [0, 0]; return; }
    if (gy.on) gy.off -= vel[0]; else { st.yaw -= vel[0]; st.pitch += vel[1]; }
    vel = [vel[0] * .92, vel[1] * .92]; if (Math.abs(vel[0]) < .02 && Math.abs(vel[1]) < .02) vel = [0, 0];
    clampv(); dirty = true;
  }
  function closeTags() { overlay.querySelectorAll(".tag.open").forEach(function (t) { t.classList.remove("open"); }); }
  cv.addEventListener("pointerdown", function (e) {
    closeTags();                                       /* a tap on the picture closes the open text */
    ptrs[e.pointerId] = { x: e.clientX, y: e.clientY }; try { cv.setPointerCapture(e.pointerId); } catch (x) {}
    vel = [0, 0]; pinchD = 0; lastT = performance.now(); cv.classList.add("grab"); cv.focus();
  });
  cv.addEventListener("pointermove", function (e) {
    var p = ptrs[e.pointerId]; if (!p) return;
    var dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY;
    var ids = Object.keys(ptrs);
    if (ids.length >= 2) {
      var a = ptrs[ids[0]], b = ptrs[ids[1]], d = Math.hypot(a.x - b.x, a.y - b.y);
      if (pinchD) { st.fov *= pinchD / d; clampv(); dirty = true; } pinchD = d; return;
    }
    var k = st.fov / cv.clientHeight, now = performance.now();
    if (gy.on) gy.off -= dx * k; else { st.yaw -= dx * k; st.pitch += dy * k; }
    vel = [dx * k, dy * k]; lastT = now; clampv(); dirty = true;
  });
  function up(e) {
    delete ptrs[e.pointerId]; pinchD = 0;
    if (!Object.keys(ptrs).length) { cv.classList.remove("grab"); if (performance.now() - lastT > 80) vel = [0, 0]; }
  }
  cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
  cv.addEventListener("wheel", function (e) { e.preventDefault(); st.fov += e.deltaY * 0.05; clampv(); dirty = true; }, { passive: false });
  window.addEventListener("resize", function () { dirty = true; });
  window.addEventListener("keydown", function (e) {
    var k = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 5], ArrowDown: [0, -5] }[e.key];
    if (k) { st.yaw += k[0]; st.pitch += k[1]; clampv(); dirty = true; e.preventDefault(); return; }
    if (e.key === "+" || e.key === "=" || e.key === "PageUp") { st.fov -= 5; clampv(); dirty = true; }
    else if (e.key === "-" || e.key === "PageDown") { st.fov += 5; clampv(); dirty = true; }
    else if (e.key === "f" || e.key === "F") toggleFull();
    else if (e.key === "m" || e.key === "M") $("togg").click();
    else if (e.key === "Escape" && isVR()) vrOff();
  });

  /* ---------- points, links, tags, map ---------- */
  var overlay = $("marks");
  function mk(cls, html, yaw, pitch, onclick, title) {
    var el = document.createElement("button"); el.type = "button"; el.className = cls; el.innerHTML = html; if (title) el.title = title;
    el.addEventListener("click", function (e) { e.stopPropagation(); onclick(el); });
    overlay.appendChild(el); marks.push({ el: el, yaw: yaw, pitch: pitch });
  }
  function esc(s) { var d = document.createElement("div"); d.textContent = s; return d.innerHTML; }
  function setActive(id) {
    document.querySelectorAll(".dot,#plist button").forEach(function (d) { d.classList.toggle("on", d.dataset.id === id); });
  }
  function show(id, arrivalYaw, fast, keepMap) {
    if (st.busy) return; st.busy = true;
    var p = byId[id], fade = $("fade"), my = ++reqId;
    function go() {
      if (!gl) { flat(id); finish(); return; }
      $("msg").textContent = L.loading;
      texture(id, function (t) {
        if (!t) { $("msg").textContent = L.loadfail; fade.style.opacity = 0; st.busy = false; return; }
        $("msg").textContent = ""; finish();
      });
    }
    function finish() {
      if (arrivalYaw === undefined && typeof p.yaw === "number") arrivalYaw = p.yaw;   /* entered on its own (list, map, start): look where the point was saved looking */
      st.cur = id; if (arrivalYaw !== undefined) { st.yaw = arrivalYaw; st.pitch = 0; if (gy.on && gy.ev) gy.off = arrivalYaw - gyroYaw(); }
      overlay.innerHTML = ""; marks = [];
      (p.links || []).forEach(function (l) {
        var q = byId[l.to]; if (!q) return;
        mk("link", "<svg viewBox='0 0 24 24'><path d='M12 3l9 17-9-5-9 5z'/></svg><span>" + esc(q.name) + "</span>", l.yaw, linkPitch(l), function () { travel(l); }, L.goto + q.name);
      });
      (p.tags || []).forEach(function (g) {
        var ic = g.icon && ICONS[g.icon] ? "<svg viewBox='0 0 24 24'><path fill-rule='evenodd' d='" + ICONS[g.icon] + "'/></svg>" : "";
        mk("tag", "<i>" + ic + "</i><span>" + esc(g.text || "") + "</span>", g.yaw, g.pitch, function (el) { var was = el.classList.contains("open"); closeTags(); if (!was) el.classList.add("open"); }, g.text || "");
      });
      $("pname").textContent = p.name; $("ptext").textContent = p.text || "";
      document.title = T.title + " · " + p.name;
      var nm = mapFor(p, keepMap); if (nm && nm !== curMap) drawMap(nm);
      setActive(id);
      try { history.replaceState(null, "", "#" + encodeURIComponent(id)); } catch (x) {}
      dirty = true; fade.style.opacity = 0; setTimeout(function () { st.busy = false; }, fast ? 0 : 250);
      (p.links || []).forEach(function (l) { getSrc(l.to, function () {}); });   /* warm up the neighbours (folder mode) */
    }
    if (fast) go(); else { fade.style.opacity = 1; setTimeout(go, 220); }
  }
  function flat(id) {                                  /* fallback without WebGL: the flat image */
    var f = $("flat"); f.hidden = false; f.innerHTML = ""; $("msg").textContent = L.nogl;
    getSrc(id, function (src) { if (src) { var im = new Image(); im.src = src; im.alt = byId[id].name; f.appendChild(im); } });
  }
  function travel(l) {                                 /* turn towards the link, approach it, arrive looking forward */
    var y0 = st.yaw, dy = ((l.yaw - y0 + 540) % 360) - 180, p0 = st.pitch, f0 = st.fov, n = 0;
    if (gy.on || isVR() || !gl) { show(l.to, l.yaw); return; }
    (function step() {
      n++; var k = n / 14; k = k * k * (3 - 2 * k);
      st.yaw = y0 + dy * k; st.pitch = p0 * (1 - k); st.fov = f0 - 22 * k; dirty = true;
      if (n < 14) requestAnimationFrame(step); else { st.fov = f0; show(l.to, l.yaw); }
    })();
  }
  var mp = $("map"), ftabs = $("ftabs"), FL = T.floors || [], MAPS = [], curMap = null;
  function hasImg(k) { return IMG[k] !== undefined || (T._src || {})[k] !== undefined; }
  function floorOf(p) { return FL.some(function (f) { return f.id === p.floor; }) ? p.floor : ""; }
  function floorBy(id) { return FL.filter(function (x) { return x.id === id; })[0]; }
  function colorOf(fid) { var f = floorBy(fid); return f && f.color ? f.color : ""; }
  if (T.maps) {                                        /* maps: any scene, with the points it shows (pos per map) */
    T.maps.forEach(function (m) { MAPS.push({ id: m.id, name: m.name || m.id, floor: m.floor || "", north: m.north, key: "__map:" + m.id }); });
  } else {                                             /* first version: one map per floor and/or the only one */
    if (T.map && hasImg("__map")) MAPS.push({ id: "", name: FL.length ? "·" : "", floor: "", north: (T.map || {}).north, key: "__map" });
    FL.forEach(function (f) { MAPS.push({ id: f.id, name: f.name, floor: f.id, north: f.north, key: "__map:" + f.id }); });
  }
  function posOn(p, m) {                               /* where the point is on that map (null: it does not show there) */
    if (T.maps) return (p.pos && p.pos[m.id]) || null;
    return p.map && floorOf(p) === m.floor ? p.map : null;
  }
  function mapFor(p, keep) {                           /* the map to show for a point: the current one if it is its floor's (or the user clicked on it), else its floor's */
    var here = MAPS.filter(function (m) { return posOn(p, m); });
    if (!here.length) return null;
    var inCur = curMap && here.indexOf(curMap) >= 0;
    if (inCur && (keep || curMap.floor === floorOf(p))) return curMap;
    return here.filter(function (m) { return m.floor === floorOf(p); })[0] || (inCur ? curMap : here[0]);
  }
  function drawMap(m) {
    curMap = m; mp.innerHTML = ""; mp.style.backgroundImage = "";
    getSrc(m.key, function (src) { if (src && curMap === m) mp.style.backgroundImage = "url(" + src + ")"; });
    T.points.forEach(function (p) {
      var xy = posOn(p, m); if (!xy) return;
      var d = document.createElement("button"); d.type = "button"; d.className = "dot"; d.dataset.id = p.id; d.title = p.name; d.setAttribute("aria-label", p.name);
      d.style.left = (xy[0] * 100) + "%"; d.style.top = (xy[1] * 100) + "%";
      var c = colorOf(floorOf(p)); if (c) d.style.setProperty("--dc", c);
      d.addEventListener("click", function () { show(p.id, undefined, false, true); });
      mp.appendChild(d);
    });
    if (typeof m.north === "number") {
      var c2 = document.createElement("div"); c2.className = "compass"; c2.textContent = "N"; c2.style.transform = "rotate(" + m.north + "deg)"; mp.appendChild(c2);
    }
    Array.prototype.forEach.call(ftabs.children, function (b) { b.classList.toggle("on", MAPS[+b.dataset.m] === m); });
    if (st.cur) setActive(st.cur);
  }
  if (MAPS.length) {
    MAPS.forEach(function (m, i) {
      var b = document.createElement("button"); b.type = "button"; b.dataset.m = i; b.textContent = m.name || T.title;
      var c = colorOf(m.floor); if (c) b.style.borderBottom = "3px solid " + c;
      b.addEventListener("click", function () { drawMap(m); }); ftabs.appendChild(b);
    });
    if (MAPS.length < 2) ftabs.style.display = "none";
    drawMap(MAPS[0]);
  } else { mp.style.display = "none"; ftabs.style.display = "none"; }
  var lastFloor = null;
  T.points.forEach(function (p) {
    var fl = floorOf(p), li = document.createElement("li"), b = document.createElement("button");
    if (FL.length && fl !== lastFloor) {
      lastFloor = fl; var h = document.createElement("li"); h.className = "fl";
      var f0 = floorBy(fl), c = colorOf(fl);
      h.innerHTML = (c ? "<i style='background:" + c + "'></i>" : "") + esc(f0 ? f0.name : "·");
      h.addEventListener("click", function () {      /* the name of a floor shows its map */
        var m = MAPS.filter(function (x) { return x.floor === fl; })[0]; if (m) drawMap(m);
      });
      $("plist").appendChild(h);
    }
    b.type = "button"; b.dataset.id = p.id; b.textContent = p.name; b.addEventListener("click", function () { show(p.id); });
    li.appendChild(b); $("plist").appendChild(li);
  });
  $("ptitle").textContent = T.title; $("psub").textContent = T.subtitle || ""; $("pinfo").textContent = T.info || "";
  function toggleFull() {
    var el = document.documentElement;
    if (document.fullscreenElement || document.webkitFullscreenElement) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
    else (el.requestFullscreen || el.webkitRequestFullscreen || function () {}).call(el);
  }
  $("full").addEventListener("click", toggleFull);
  $("togg").addEventListener("click", function () { document.body.classList.toggle("side-off"); setTimeout(function () { dirty = true; }, 50); });

  /* ---------- gyroscope and Cardboard ---------- */
  var touchy = ("ontouchstart" in window) || (navigator.maxTouchPoints > 0);
  if (gl && touchy && (window.DeviceOrientationEvent || matchMedia("(pointer:coarse)").matches)) { $("gyro").hidden = false; $("vr").hidden = false; }
  function onOri(e) { if (e.alpha === null || e.beta === null) return; gy.ev = e; if (gy.pending) { gy.pending(); gy.pending = null; } }
  function gyroOn(done) {
    function go() {
      window.addEventListener("deviceorientation", onOri);
      gy.pending = function () { gy.off = st.yaw - gyroYaw(); gy.on = true; $("gyro").classList.add("act"); dirty = true; if (done) done(true); };
      setTimeout(function () { if (!gy.on) { window.removeEventListener("deviceorientation", onOri); gy.pending = null; $("msg").textContent = L.nogyro; if (done) done(false); } }, 1800);
    }
    var D = window.DeviceOrientationEvent;
    if (D && typeof D.requestPermission === "function") D.requestPermission().then(function (r) { if (r === "granted") go(); else $("msg").textContent = L.gyrodenied; });
    else go();
  }
  function gyroOff() { gy.on = false; window.removeEventListener("deviceorientation", onOri); $("gyro").classList.remove("act"); dirty = true; }
  $("gyro").addEventListener("click", function () { if (gy.on) gyroOff(); else gyroOn(); });
  function vrOn() {
    function enter() {
      document.body.classList.add("vr", "side-off"); dirty = true;
      var el = document.documentElement; if (el.requestFullscreen) el.requestFullscreen().catch(function () {});
      try { screen.orientation.lock("landscape").catch(function () {}); } catch (x) {}
      try { navigator.wakeLock.request("screen").catch(function () {}); } catch (x) {}
    }
    if (gy.on) enter(); else gyroOn(function (ok) { if (ok) enter(); });
  }
  function vrOff() { document.body.classList.remove("vr"); try { screen.orientation.unlock(); } catch (x) {} dirty = true; }
  $("vr").addEventListener("click", function () { if (isVR()) vrOff(); else vrOn(); });
  document.addEventListener("fullscreenchange", function () { if (!document.fullscreenElement && isVR()) vrOff(); });
  cv.addEventListener("click", function () { if (isVR() && st.cur) { var l = gazed(basis()); if (l) travel(l); } });

  /* ---------- WebXR (Quest and similar): the button only appears if a headset is detected ---------- */
  var xr = { s: null, ref: null, layer: null, off: 0 };
  function qrot(q, v) {
    var x = q.x, y = q.y, z = q.z, w = q.w, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
    return [v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx)];
  }
  function xrToWorld(v) { return [v[0], -v[2], v[1]]; }            /* XR: x right, y up, -z forward  ->  east, north, up */
  function xrFrame(t, frame) {
    if (!xr.s) return; xr.s.requestAnimationFrame(xrFrame);
    var pose = frame.getViewerPose(xr.ref); if (!pose || !st.cur || !st.tex[st.cur]) return;
    gl.bindFramebuffer(gl.FRAMEBUFFER, xr.layer.framebuffer); gl.bindTexture(gl.TEXTURE_2D, st.tex[st.cur]);
    gl.uniform1i(U.t, 0); gl.uniform1f(U.K, 0); setLinkUniforms(true);
    var o = xr.off * D2R, first = null;
    pose.views.forEach(function (v) {
      var q = v.transform.orientation, vp = xr.layer.getViewport(v), P = v.projectionMatrix;
      var b = { f: rotz(xrToWorld(qrot(q, [0, 0, -1])), o), r: rotz(xrToWorld(qrot(q, [1, 0, 0])), o), u: rotz(xrToWorld(qrot(q, [0, 1, 0])), o) };
      if (!first) { first = b; var rf = xrToWorld(qrot(q, [0, 0, -1])); xr.raw = Math.atan2(rf[0], rf[1]) / D2R; }
      gl.uniform3fv(U.F, b.f); gl.uniform3fv(U.R, b.r); gl.uniform3fv(U.U, b.u); gl.uniform2f(U.S, 1 / P[0], 1 / P[5]);
      gl.viewport(vp.x, vp.y, vp.width, vp.height); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    });
    if (first) { st.yaw = Math.atan2(first.f[0], first.f[1]) / D2R; var l = gazed(first); xr.gaze = l; gazeXR(l); }
  }
  function gazeXR(l) {
    var now = performance.now();
    if (!l || st.busy) { gz.id = null; return; }
    if (gz.id !== l.to) { gz.id = l.to; gz.t0 = now; }
    if (now - gz.t0 > 1400) { gz.id = null; xrTravel(l); }
  }
  function xrTravel(l) { xr.off = l.yaw - (xr.raw || 0); show(l.to, l.yaw); }
  function xrOn() {
    navigator.xr.requestSession("immersive-vr").then(function (s) {
      xr.s = s; xr.off = st.yaw;
      s.addEventListener("end", function () { xr.s = null; gl.bindFramebuffer(gl.FRAMEBUFFER, null); dirty = true; $("xrbtn").classList.remove("act"); });
      s.addEventListener("select", function () { if (xr.gaze) xrTravel(xr.gaze); });
      return gl.makeXRCompatible().then(function () {
        xr.layer = new XRWebGLLayer(s, gl); s.updateRenderState({ baseLayer: xr.layer });
        return s.requestReferenceSpace("local");
      }).then(function (ref) { xr.ref = ref; $("xrbtn").classList.add("act"); s.requestAnimationFrame(xrFrame); });
    }).catch(function (e) { $("msg").textContent = L.vrfail + e.message; });
  }
  if (gl && navigator.xr && navigator.xr.isSessionSupported) navigator.xr.isSessionSupported("immersive-vr").then(function (ok) {
    if (ok) { $("xrbtn").hidden = false; $("xrbtn").addEventListener("click", function () { if (xr.s) xr.s.end(); else xrOn(); }); }
  }).catch(function () {});

  window.TOURTEST = { gyroOn: gyroOn, vrOn: vrOn, vrOff: vrOff, onOri: onOri, gy: gy, show: show };
  var hash = ""; try { hash = decodeURIComponent(location.hash.slice(1)); } catch (x) {}
  var startId = byId[hash] ? hash : (byId[T.start] ? T.start : T.points[0].id);
  show(startId, byId[hash] || !T.start_yaw ? undefined : T.start_yaw, true);
  loop();
})();
