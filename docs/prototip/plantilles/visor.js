/* Visor 360 mínim, sense dependències (WebGL1). Prototip d'IngeTrazo · Visita virtual. Llicència GPL-3.0-or-later. */
(function () {
  "use strict";
  var T = window.TOUR, IMG = window.PANOS, D2R = Math.PI / 180;
  var $ = function (id) { return document.getElementById(id); };
  var cv = $("pano"), gl = cv.getContext("webgl", { antialias: false }) || cv.getContext("experimental-webgl");
  var st = { yaw: 0, pitch: 0, fov: 90, cur: null, busy: false, tex: {} };
  window.TOURVIEW = st; var byId = {}; T.points.forEach(function (p) { byId[p.id] = p; });

  /* ---------- WebGL: un quadrat a pantalla completa que mostra l'equirectangular ---------- */
  function sh(type, src) { var s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s); return s; }
  var pr = gl.createProgram();
  gl.attachShader(pr, sh(gl.VERTEX_SHADER, "attribute vec2 p;varying vec2 q;void main(){q=p;gl_Position=vec4(p,0.,1.);}"));
  gl.attachShader(pr, sh(gl.FRAGMENT_SHADER,
    "precision highp float;varying vec2 q;uniform sampler2D t;uniform vec3 F,R,U;uniform vec2 S;" +
    "void main(){vec3 d=normalize(F+R*q.x*S.x+U*q.y*S.y);" +
    "float u=.5+atan(d.x,d.y)/6.2831853,v=.5-asin(clamp(d.z,-1.,1.))/3.1415927;" +
    "gl_FragColor=texture2D(t,vec2(u,v));}"));
  gl.linkProgram(pr); gl.useProgram(pr);
  var buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(pr, "p"); gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var U = {}; ["t", "F", "R", "U", "S"].forEach(function (n) { U[n] = gl.getUniformLocation(pr, n); });

  function texture(id, cb) {
    if (st.tex[id]) return cb(st.tex[id]);
    var im = new Image();
    im.onload = function () {
      var t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t);
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, im);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
      gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
      st.tex[id] = t; cb(t);
    };
    im.src = IMG[id];
  }

  /* ---------- càmera: base (davant, dreta, amunt) i projecció de direccions a pantalla ---------- */
  function dir(yaw, pitch) { var c = Math.cos(pitch * D2R); return [c * Math.sin(yaw * D2R), c * Math.cos(yaw * D2R), Math.sin(pitch * D2R)]; }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  /* giroscopi: R = Rz(alfa)·Rx(beta)·Ry(gamma) (W3C: x est, y nord, z amunt); la càmera mira per darrere del mòbil */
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
  var dirty = true, VRFOV = 95;
  function isVR() { return document.body.classList.contains("vr"); }
  function draw() {
    var w = cv.clientWidth, h = cv.clientHeight, dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    var b = basis(), vr = isVR(), eyes = vr ? 2 : 1, ew = Math.floor(cv.width / eyes), asp = (w / eyes) / h;
    var th = Math.tan((vr ? VRFOV : st.fov) * D2R / 2), sx = asp >= 1 ? th : th * asp;
    gl.uniform3fv(U.F, b.f); gl.uniform3fv(U.R, b.r); gl.uniform3fv(U.U, b.u); gl.uniform1i(U.t, 0);
    gl.uniform1f(U.K, vr ? 0.22 : 0.0); gl.uniform2f(U.S, sx, sx / asp);
    for (var i = 0; i < eyes; i++) { gl.viewport(i * ew, 0, ew, cv.height); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    if (vr) gaze(b); else place(b);
  }
  var marks = [];                                   /* elements sobre el pano: enllaços i etiquetes */
  function place(b) {
    var w = cv.clientWidth, h = cv.clientHeight, th = Math.tan(st.fov * D2R / 2), asp = w / h;
    marks.forEach(function (m) {
      var d = dir(m.yaw, m.pitch), z = dot(d, b.f);
      if (z <= 0.05) { m.el.style.display = "none"; return; }
      var sx = asp >= 1 ? th : th * asp, x = dot(d, b.r) / z / sx, y = dot(d, b.u) / z / (sx / asp);
      m.el.style.display = ""; m.el.style.left = ((x + 1) / 2 * w) + "px"; m.el.style.top = ((1 - y) / 2 * h) + "px";
    });
  }
  /* Cardboard: l'enllaç que s'ha mirat 1,4 s (o tocar la pantalla) és el que se segueix */
  var gz = { id: null, t0: 0 }, reticle = $("reticle"), reticle2 = $("reticle2");
  function gazed(b) {
    var best = null, bd = 10;
    (byId[st.cur].links || []).forEach(function (l) {
      var d = dir(l.yaw, Math.min(l.pitch - 8, -4)), ang = Math.acos(Math.max(-1, Math.min(1, dot(d, b.f)))) / D2R;
      if (ang < bd) { bd = ang; best = l; }
    });
    return best;
  }
  function gaze(b) {
    var l = gazed(b), now = performance.now();
    if (!l || st.busy) { gz.id = null; reticle.style.setProperty("--p", 0); reticle2.style.setProperty("--p", 0); return; }
    if (gz.id !== l.to) { gz.id = l.to; gz.t0 = now; }
    var k = Math.min(1, (now - gz.t0) / 1400); reticle.style.setProperty("--p", k); reticle2.style.setProperty("--p", k);
    reticle.dataset.to = byId[l.to].name; dirty = true;
    if (k >= 1) { gz.id = null; travel(l); }
  }
  function loop() { if (dirty || gy.on) { dirty = false; draw(); } requestAnimationFrame(loop); }

  /* ---------- ratolí, tàctil i roda ---------- */
  var drag = null, pinch = 0;
  function clampv() { st.pitch = Math.max(-85, Math.min(85, st.pitch)); st.fov = Math.max(30, Math.min(110, st.fov)); }
  cv.addEventListener("pointerdown", function (e) { drag = { x: e.clientX, y: e.clientY }; cv.setPointerCapture(e.pointerId); cv.classList.add("grab"); });
  cv.addEventListener("pointermove", function (e) {
    if (!drag || pinch) return;
    var k = st.fov / cv.clientHeight; if (gy.on) gy.off -= (e.clientX - drag.x) * k; else { st.yaw -= (e.clientX - drag.x) * k; st.pitch += (e.clientY - drag.y) * k; }
    drag.x = e.clientX; drag.y = e.clientY; clampv(); dirty = true;
  });
  cv.addEventListener("pointerup", function () { drag = null; cv.classList.remove("grab"); });
  cv.addEventListener("wheel", function (e) { e.preventDefault(); st.fov += e.deltaY * 0.05; clampv(); dirty = true; }, { passive: false });
  cv.addEventListener("touchmove", function (e) {
    if (e.touches.length === 2) {
      var d = Math.hypot(e.touches[0].clientX - e.touches[1].clientX, e.touches[0].clientY - e.touches[1].clientY);
      if (pinch) { st.fov *= pinch / d; clampv(); dirty = true; } pinch = d; e.preventDefault();
    }
  }, { passive: false });
  cv.addEventListener("touchend", function () { pinch = 0; });
  window.addEventListener("resize", function () { dirty = true; });
  window.addEventListener("keydown", function (e) {
    var k = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 5], ArrowDown: [0, -5] }[e.key];
    if (k) { st.yaw += k[0]; st.pitch += k[1]; clampv(); dirty = true; }
  });

  /* ---------- punts, enllaços, etiquetes, mapa ---------- */
  var overlay = $("marks");
  function mk(cls, html, yaw, pitch, onclick, title) {
    var el = document.createElement("button"); el.className = cls; el.innerHTML = html; if (title) el.title = title;
    el.addEventListener("click", function (e) { e.stopPropagation(); onclick(); });
    overlay.appendChild(el); marks.push({ el: el, yaw: yaw, pitch: pitch });
  }
  function show(id, arrivalYaw, fast) {
    if (st.busy) return; st.busy = true;
    var p = byId[id], fade = $("fade");
    function go() {
      texture(id, function (t) {
        gl.bindTexture(gl.TEXTURE_2D, t);
        st.cur = id; if (arrivalYaw !== undefined) { st.yaw = arrivalYaw; st.pitch = 0; if (gy.on && gy.ev) gy.off = arrivalYaw - gyroYaw(); }
        overlay.innerHTML = ""; marks = [];
        (p.links || []).forEach(function (l) {
          mk("link", "<svg viewBox='0 0 24 24'><path d='M12 4l8 14H4z' fill='currentColor'/></svg><span>" + byId[l.to].name + "</span>", l.yaw, Math.min(l.pitch - 8, -4),
             function () { travel(l); }, byId[l.to].name);
        });
        (p.tags || []).forEach(function (g) { mk("tag", "<i></i><span>" + g.text + "</span>", g.yaw, g.pitch, function () {}, g.text); });
        $("pname").textContent = p.name; $("ptext").textContent = p.text || "";
        document.title = T.title + " · " + p.name;
        document.querySelectorAll(".dot").forEach(function (d) { d.classList.toggle("on", d.dataset.id === id); });
        dirty = true; fade.style.opacity = 0; setTimeout(function () { st.busy = false; }, fast ? 0 : 250);
      });
    }
    if (fast) { go(); } else { fade.style.opacity = 1; setTimeout(go, 220); }
  }
  function travel(l) {                               /* gira cap a l'enllaç, s'hi acosta i hi arriba mirant endavant */
    var y0 = st.yaw, dy = ((l.yaw - y0 + 540) % 360) - 180, p0 = st.pitch, f0 = st.fov, n = 0;
    if (gy.on) { show(l.to, l.yaw); return; }
    (function step() {
      n++; var k = n / 14; k = k * k * (3 - 2 * k);
      st.yaw = y0 + dy * k; st.pitch = p0 * (1 - k); st.fov = f0 - 22 * k; dirty = true;
      if (n < 14) requestAnimationFrame(step); else { var arr = l.yaw; st.fov = f0; show(l.to, arr); }
    })();
  }
  /* mapa: imatge isomètrica amb punts clicables */
  var mp = $("map");
  if (T.map) {
    mp.style.backgroundImage = "url(" + IMG.__map + ")";
    T.points.forEach(function (p) {
      if (!p.map) return;
      var d = document.createElement("button"); d.className = "dot"; d.dataset.id = p.id; d.title = p.name;
      d.style.left = (p.map[0] * 100) + "%"; d.style.top = (p.map[1] * 100) + "%";
      d.addEventListener("click", function () { show(p.id, undefined, false); });
      mp.appendChild(d);
    });
  } else { mp.style.display = "none"; }
  $("ptitle").textContent = T.title; $("psub").textContent = T.subtitle || ""; $("pinfo").textContent = T.info || "";
  $("full").addEventListener("click", function () {
    if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen();
  });
  $("togg").addEventListener("click", function () { document.body.classList.toggle("side-off"); setTimeout(function () { dirty = true; }, 50); });
  /* ---------- giroscopi i Cardboard ---------- */
  function onOri(e) { if (e.alpha === null || e.beta === null) return; gy.ev = e; if (gy.pending) { gy.pending(); gy.pending = null; } }
  function gyroOn(done) {
    function go() {
      window.addEventListener("deviceorientation", onOri);
      gy.pending = function () { gy.off = st.yaw - gyroYaw(); gy.on = true; $("gyro").classList.add("act"); dirty = true; if (done) done(true); };
      setTimeout(function () { if (!gy.on) { window.removeEventListener("deviceorientation", onOri); gy.pending = null; $("msg").textContent = "Aquest dispositiu no té giroscopi (o no el deixa llegir)."; if (done) done(false); } }, 1800);
    }
    var D = window.DeviceOrientationEvent;
    if (D && typeof D.requestPermission === "function") D.requestPermission().then(function (r) { if (r === "granted") go(); else $("msg").textContent = "Permís del giroscopi denegat."; });
    else go();
  }
  function gyroOff() { gy.on = false; window.removeEventListener("deviceorientation", onOri); $("gyro").classList.remove("act"); dirty = true; }
  $("gyro").addEventListener("click", function () { if (gy.on) gyroOff(); else gyroOn(); });
  function vrOn() {
    function enter() {
      document.body.classList.add("vr", "side-off"); dirty = true;
      var el = document.documentElement; if (el.requestFullscreen) el.requestFullscreen().catch(function () {});
      try { screen.orientation.lock("landscape").catch(function () {}); } catch (x) {}
      try { navigator.wakeLock.request("screen"); } catch (x) {}
    }
    if (gy.on) enter(); else gyroOn(function (ok) { if (ok) enter(); });
  }
  function vrOff() { document.body.classList.remove("vr"); try { screen.orientation.unlock(); } catch (x) {} dirty = true; }
  $("vr").addEventListener("click", function () { if (isVR()) vrOff(); else vrOn(); });
  document.addEventListener("fullscreenchange", function () { if (!document.fullscreenElement && isVR()) vrOff(); });
  cv.addEventListener("click", function () { if (isVR() && st.cur) { var l = gazed(basis()); if (l) travel(l); } });

  /* ---------- WebXR (ulleres de realitat virtual: Quest, etc.) ---------- */
  var xr = { s: null, ref: null, layer: null };
  function qrot(q, v) {                              /* v rotat pel quaternió q = (x,y,z,w) */
    var x = q.x, y = q.y, z = q.z, w = q.w, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
    return [v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx)];
  }
  function xrToWorld(v) { return [v[0], -v[2], v[1]]; }            /* XR: x dreta, y amunt, −z davant → est, nord, amunt */
  function xrFrame(t, frame) {
    if (!xr.s) return; xr.s.requestAnimationFrame(xrFrame);
    var pose = frame.getViewerPose(xr.ref); if (!pose) return;
    gl.bindFramebuffer(gl.FRAMEBUFFER, xr.layer.framebuffer); gl.uniform1i(U.t, 0); gl.uniform1f(U.K, 0);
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
  function xrTravel(l) { xr.off = l.yaw - xrYawRaw(); show(l.to, l.yaw); }
  function xrYawRaw() { return xr.raw || 0; }
  function xrOn() {
    navigator.xr.requestSession("immersive-vr").then(function (s) {
      xr.s = s; xr.off = st.yaw;
      s.addEventListener("end", function () { xr.s = null; gl.bindFramebuffer(gl.FRAMEBUFFER, null); dirty = true; $("xrbtn").classList.remove("act"); });
      s.addEventListener("select", function () { if (xr.gaze) xrTravel(xr.gaze); });
      return gl.makeXRCompatible().then(function () {
        xr.layer = new XRWebGLLayer(s, gl); s.updateRenderState({ baseLayer: xr.layer });
        return s.requestReferenceSpace("local");
      }).then(function (ref) { xr.ref = ref; $("xrbtn").classList.add("act"); s.requestAnimationFrame(xrFrame); });
    }).catch(function (e) { $("msg").textContent = "No s'ha pogut entrar en VR: " + e.message; });
  }
  if (navigator.xr && navigator.xr.isSessionSupported) navigator.xr.isSessionSupported("immersive-vr").then(function (ok) {
    if (ok) { $("xrbtn").style.display = ""; $("xrbtn").addEventListener("click", function () { if (xr.s) xr.s.end(); else xrOn(); }); }
  }).catch(function () {});
  window.TOURTEST = { gyroOn: gyroOn, vrOn: vrOn, vrOff: vrOff, onOri: onOri, gy: gy };
  show(T.start || T.points[0].id, T.startYaw || 0, true);
  loop();
})();
