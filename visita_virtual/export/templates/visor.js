/* 360 viewer, no dependencies (WebGL1). IngeTrazo · Visita virtual. License: GPL-3.0-or-later.
   Angles: yaw in degrees, 0 = +Y of the model, clockwise seen from above; pitch 0 = horizon, + up. */
(function () {
  "use strict";
  var T = window.TOUR, IMG = window.PANOS || {}, D2R = Math.PI / 180;
  var $ = function (id) { return document.getElementById(id); };

  /* ---------- texts of the viewer interface ---------- */
  var I18N = {
    ca: { info: "Informació", nav: "Navegació", view: "Vista", points: "Punts", gyro: "Giroscopi: mou el mòbil per mirar al voltant", cardboard: "Ulleres de cartró (Cardboard): posa el mòbil horitzontal",
          vr: "Ulleres de realitat virtual", fullscreen: "Pantalla completa", nogl: "Aquest navegador no pot mostrar el 360° (falta WebGL). Es mostra la imatge plana; fes servir la llista de punts per canviar de vista.",
          nogyro: "Aquest dispositiu no té giroscopi (o no deixa llegir-lo).", gyrodenied: "Permís del giroscopi denegat.", vrfail: "No s'ha pogut entrar en VR: ",
          loading: "Carregant…", loadfail: "No s'ha pogut carregar la imatge.", goto: "Vés a ", map: "Mapa", mapexp: "Amplia el mapa", mapclose: "Tanca el mapa", tags: "Mostra o amaga les etiquetes",
          vplay: "Reprodueix el vídeo", vopen: "Obre el vídeo en una pestanya nova", vfail: "No s'ha pogut reproduir el vídeo aquí.",
          vclose: "Tanca", vrsize: "Mida", vrexit: "Surt", vropts: "Ajustos", vrdot: "Punt central", vrzoom: "Zoom", vrsoft: "Moviment suau", vrhint: "Mira a terra per obrir el menú", vrnovid: "Els vídeos de YouTube i Vimeo no es poden veure amb les ulleres.", vrvideo: "Vídeo", vrpress: "Prem el botó de les ulleres o toca la pantalla", vrsound: "Toca la pantalla per sentir-lo", vrlow: "Baixa el cap per veure els botons" },
    es: { info: "Información", nav: "Navegación", view: "Vista", points: "Puntos", gyro: "Giroscopio: mueve el móvil para mirar alrededor", cardboard: "Gafas de cartón (Cardboard): pon el móvil en horizontal",
          vr: "Gafas de realidad virtual", fullscreen: "Pantalla completa", nogl: "Este navegador no puede mostrar el 360° (falta WebGL). Se muestra la imagen plana; usa la lista de puntos para cambiar de vista.",
          nogyro: "Este dispositivo no tiene giroscopio (o no deja leerlo).", gyrodenied: "Permiso del giroscopio denegado.", vrfail: "No se ha podido entrar en VR: ",
          loading: "Cargando…", loadfail: "No se ha podido cargar la imagen.", goto: "Ir a ", map: "Mapa", mapexp: "Ampliar el mapa", mapclose: "Cerrar el mapa", tags: "Mostrar u ocultar las etiquetas",
          vplay: "Reproducir el vídeo", vopen: "Abrir el vídeo en una pestaña nueva", vfail: "No se ha podido reproducir el vídeo aquí.",
          vclose: "Cerrar", vrsize: "Tamaño", vrexit: "Salir", vropts: "Ajustes", vrdot: "Punto central", vrzoom: "Zoom", vrsoft: "Movimiento suave", vrhint: "Mira al suelo para abrir el menú", vrnovid: "Los vídeos de YouTube y Vimeo no se pueden ver con las gafas.", vrvideo: "Vídeo", vrpress: "Pulsa el botón de las gafas o toca la pantalla", vrsound: "Toca la pantalla para oírlo", vrlow: "Baja la cabeza para ver los botones" },
    en: { info: "Information", nav: "Navigation", view: "View", points: "Points", gyro: "Gyroscope: move your phone to look around", cardboard: "Cardboard headset: put the phone in landscape",
          vr: "Virtual reality headset", fullscreen: "Fullscreen", nogl: "This browser cannot show the 360° view (WebGL is missing). The flat image is shown; use the list of points to change view.",
          nogyro: "This device has no gyroscope (or does not allow reading it).", gyrodenied: "Gyroscope permission denied.", vrfail: "Could not enter VR: ",
          loading: "Loading…", loadfail: "The image could not be loaded.", goto: "Go to ", map: "Map", mapexp: "Enlarge the map", mapclose: "Close the map", tags: "Show or hide the tags",
          vplay: "Play the video", vopen: "Open the video in a new tab", vfail: "The video could not be played here.",
          vclose: "Close", vrsize: "Size", vrexit: "Exit", vropts: "Settings", vrdot: "Centre dot", vrzoom: "Zoom", vrsoft: "Smooth movement", vrhint: "Look at the floor to open the menu", vrnovid: "YouTube and Vimeo videos cannot be watched in the headset.", vrvideo: "Video", vrpress: "Press the headset button or touch the screen", vrsound: "Touch the screen to hear it", vrlow: "Lower your head to see the buttons" }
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
    star: "M12 2l3 7 7 .6-5.3 4.7 1.7 7.3-6.4-3.8-6.4 3.8 1.7-7.3L2 9.6 9 9z",
    lift: "M5 2h14a1 1 0 011 1v18a1 1 0 01-1 1H5a1 1 0 01-1-1V3a1 1 0 011-1zM12 5l-4 5.5h8zM12 19l4-5.5H8z",
    arrow: "M3 9h9V4l9 8-9 8v-5H3z",
    place: "M12 2a7 7 0 00-7 7c0 5 7 13 7 13s7-8 7-13a7 7 0 00-7-7zm0 4.5a2.5 2.5 0 110 5 2.5 2.5 0 010-5z",
    furniture: "M6 5h12a2 2 0 012 2v2.2A3 3 0 0017 12v2H7v-2a3 3 0 00-3-2.8V7a2 2 0 012-2zM3 11a2 2 0 012 2v3h14v-3a2 2 0 114 0v4a2 2 0 01-2 2v1h-2v-1H5v1H3v-1a2 2 0 01-2-2v-4a2 2 0 012-2z",
    bed: "M2 5h2v8h7V8h7a4 4 0 014 4v8h-2v-3H4v3H2zM7.500 7.500a2.200 2.200 0 110 4.400 2.200 2.200 0 010-4.400z",
    bath: "M5 12V5.500A2.500 2.500 0 017.500 3 2.500 2.500 0 0110 5.500V7H8V5.500a.5.5 0 00-1 0V12h15v2a5 5 0 01-3 4.600V21h-2v-2H7v2H5v-2.400A5 5 0 012 14v-2z",
    kitchen: "M11 3h2v2h6v2H5V5h6zM5 9h14v2h3v2h-3v6a2 2 0 01-2 2H7a2 2 0 01-2-2v-6H2v-2h3z",
    water: "M2 6c3-3 5-3 8 0s5 3 8 0c1.500-1.500 2.500-2 4-2v3c-1 0-1.500.300-2.500 1.200-3.500 3.300-7 3.300-10.500 0C7 6.200 5.500 6.200 3.500 8.200L2 9.500zM2 14c3-3 5-3 8 0s5 3 8 0c1.500-1.500 2.500-2 4-2v3c-1 0-1.500.300-2.500 1.200-3.500 3.300-7 3.300-10.500 0-2-2-3.500-2-5.500 0L2 17.500z"
  };

  var AICONS = {   /* icon of an action (24x24 paths) */
    light: ICONS.light, material: ICONS.material, plant: ICONS.plant,
    sun: "M12 7a5 5 0 100 10 5 5 0 000-10zM11 1h2v4h-2zM11 19h2v4h-2zM1 11h4v2H1zM19 11h4v2h-4zM3.5 4.9l1.4-1.4 2.8 2.8-1.4 1.4zM16.3 17.7l1.4-1.4 2.8 2.8-1.4 1.4zM3.5 19.1l2.8-2.8 1.4 1.4-2.8 2.8zM16.3 6.3l2.8-2.8 1.4 1.4-2.8 2.8z",
    furniture: "M6 5h12a2 2 0 012 2v2.2A3 3 0 0017 12v2H7v-2a3 3 0 00-3-2.8V7a2 2 0 012-2zM3 11a2 2 0 012 2v3h14v-3a2 2 0 114 0v4a2 2 0 01-2 2v1h-2v-1H5v1H3v-1a2 2 0 01-2-2v-4a2 2 0 012-2z",
    swap: "M7 4l-5 5 5 5v-4h9V8H7zM17 10v4H8v2h9v4l5-5z"
  };

  var byId = {}; T.points.forEach(function (p) { byId[p.id] = p; });
  var cv = $("pano"), gl = null;
  try { gl = cv.getContext("webgl", { antialias: false }) || cv.getContext("experimental-webgl"); } catch (e) { gl = null; }
  var st = { yaw: 0, pitch: 0, fov: 90, cur: null, img: null, sel: {}, want: "", busy: false, tex: {}, order: [] };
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
      "precision highp float;varying vec2 q;uniform sampler2D t,t2;uniform vec3 F,R,U,F2,R2,U2;uniform vec2 S;uniform float K,N,A,X,B,V,Zo,Zn;uniform vec3 L[8];uniform vec3 AC;" +
      "vec3 smp(sampler2D s,vec3 f,vec3 r,vec3 u,float z,vec2 w){vec3 d=normalize(f+r*w.x*S.x*z+u*w.y*S.y*z);" +
      "return texture2D(s,vec2(.5+atan(d.x,d.y)/6.2831853,.5-asin(clamp(d.z,-1.,1.))/3.1415927)).rgb;}" +
      "void main(){vec2 w=q*(1.+K*dot(q,q));vec3 d=normalize(F+R*w.x*S.x+U*w.y*S.y);vec3 c;" +
      "if(A<.5){c=smp(t,F,R,U,1.,w);}else{" +                       /* travelling: old and new panorama, zoom blur towards the centre, vignette */
      "vec3 a=vec3(0.),b=vec3(0.);for(int i=0;i<4;i++){vec2 ww=w*(1.-B*float(i)/3.);a+=smp(t,F,R,U,Zo,ww);if(X>0.)b+=smp(t2,F2,R2,U2,Zn,ww);}" +
      "c=mix(a,b,X)*.25;c*=1.-V*smoothstep(.3,1.5,length(q));}" +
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
    ["t", "t2", "F", "R", "U", "F2", "R2", "U2", "S", "K", "N", "A", "X", "B", "V", "Zo", "Zn", "L", "AC"].forEach(function (n) { U[n] = gl.getUniformLocation(pr, n); });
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
        var t = gl.createTexture(); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, t);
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

  /* ---------- rich text of the tags: whitelist, rebuilt node by node (nothing from the manifest is trusted) ---------- */
  var OKT = { B: 1, STRONG: 1, I: 1, EM: 1, U: 1, BR: 1, P: 1, UL: 1, OL: 1, LI: 1, H3: 1, H4: 1, A: 1, IMG: 1 };
  var DROPT = { SCRIPT: 1, STYLE: 1, TEMPLATE: 1, IFRAME: 1, OBJECT: 1, EMBED: 1, NOSCRIPT: 1, SVG: 1, MATH: 1, TITLE: 1, HEAD: 1, TEXTAREA: 1, SELECT: 1, OPTION: 1, AUDIO: 1, VIDEO: 1, CANVAS: 1, FRAME: 1, FRAMESET: 1, APPLET: 1 };
  function safeUrl(v) {                                /* only http(s) and mailto; blanks and control characters cannot hide a scheme */
    v = String(v || "").replace(/[\u0000-\u0020\u007f-\u00a0\u00ad\u1680\u180e\u2000-\u200f\u2028-\u202f\u205f-\u2064\u3000\ufeff]/g, "");
    return /^(https?:\/\/|mailto:)[^\s]/i.test(v) ? v : "";
  }
  var IMGRE = /^data:image\/(jpeg|png|webp);base64[,][A-Za-z0-9+\/]+={0,2}$/i;   /* embedded pictures only: nothing is ever fetched from the network */
  /* ---------- linked videos: the same white list as visita_virtual/videos.py; the embed address is built HERE from an id, never taken from the tag ---------- */
  function parseVideo(raw) {
    var u; try { u = new URL(String(raw || "").trim()); } catch (x) { return null; }
    if (u.protocol !== "https:" || u.username || u.password || (u.port && u.port !== "443")) return null;
    var h = u.hostname.toLowerCase(), parts = u.pathname.split("/").filter(Boolean), id = "";
    if (/^((www|m|music)\.)?youtube\.com$|^(www\.)?youtube-nocookie\.com$/.test(h)) {
      id = parts[0] === "watch" ? (u.searchParams.get("v") || "") : (parts.length === 2 && /^(embed|shorts|live|v)$/.test(parts[0]) ? parts[1] : "");
      return /^[A-Za-z0-9_-]{11}$/.test(id) ? { kind: "youtube", id: id, url: "https://www.youtube.com/watch?v=" + id } : null;
    }
    if (h === "youtu.be") return parts.length === 1 && /^[A-Za-z0-9_-]{11}$/.test(parts[0]) ? { kind: "youtube", id: parts[0], url: "https://www.youtube.com/watch?v=" + parts[0] } : null;
    if (h === "vimeo.com" || h === "www.vimeo.com" || h === "player.vimeo.com") {
      id = h === "player.vimeo.com" ? (parts.length === 2 && parts[0] === "video" ? parts[1] : "") : (parts.length === 1 ? parts[0] : "");
      return /^[0-9]{1,12}$/.test(id) ? { kind: "vimeo", id: id, url: "https://vimeo.com/" + id } : null;
    }
    return /\.(mp4|webm|ogv)$/i.test(u.pathname) && h.indexOf(".") > 0 ? { kind: "file", id: "", url: u.href } : null;
  }
  function videoNode(info, text) {     /* nothing is requested until the person presses play; where it cannot play (a file:// page cannot frame YouTube) there is only the link */
    var box = document.createElement("div"); box.className = "vid";
    var web = /^https?:$/.test(location.protocol), frame = null, play = null;
    if (info.kind === "file" || web) {
      frame = document.createElement("div"); frame.className = "vframe";
      play = document.createElement("button"); play.type = "button"; play.className = "vplay"; play.textContent = "\u25b6"; play.setAttribute("aria-label", L.vplay); play.title = L.vplay;
      frame.appendChild(play); box.appendChild(frame);
    }
    var a = document.createElement("a"); a.className = "vlink"; a.href = info.url; a.target = "_blank"; a.rel = "noopener noreferrer"; a.textContent = text || L.vopen; a.title = L.vopen;
    box.info = info;
    if (play) play.addEventListener("click", function () {      /* always the whole screen (the click goes on up: it also opens the tag) */
      bigVideo(info, text, function () { box.classList.add("failed"); a.title = L.vfail; });
    });
    box.appendChild(a);
    return box;
  }
  function start(m, quiet) {                           /* quiet: if the browser wants a touch to give sound, it starts without it */
    if (!m.play) return; var pr = m.play();
    if (pr && pr.catch) pr.catch(function (e) { if (quiet && !m.muted && e && e.name === "NotAllowedError") { m.muted = true; start(m); } });
  }
  function wholeVideo(o, media) {                      /* a video takes the whole screen and the view waits, still, until it closes or ends */
    var yaw = st.yaw, own = false, el = document.documentElement;
    if (!document.fullscreenElement && el.requestFullscreen) el.requestFullscreen().then(function () { if (lb === o) own = true; else document.exitFullscreen().catch(function () {}); }).catch(function () {});       /* where it cannot, it fills the window */
    function left() { if (lb === o && !document.fullscreenElement) closeLightbox(); }           /* Esc, or the back gesture of a phone: one is enough */
    document.addEventListener("fullscreenchange", left);
    o.back = function () {
      document.removeEventListener("fullscreenchange", left); if (own && document.fullscreenElement) document.exitFullscreen().catch(function () {});
      faceAgain(yaw); ag.at = performance.now(); dirty = true;                                  /* (what is under the look on coming back is not pressed) */
    };
    media.addEventListener("ended", function () { if (lb === o) closeLightbox(); });
  }
  function upright(o) {                                /* the phone on its side with a screen that does not turn: the video turns */
    if (!gy.on || !gy.ev) return;
    var q = Math.round(rollOf(basis()) / 90) * 90, side = Math.abs(q) === 90, v = o.style; if (o.quarter === q) return; o.quarter = q;
    v.setProperty("--vr", q + "deg"); v.setProperty("--vw", side ? "100dvh" : "100vw"); v.setProperty("--vh", side ? "100vw" : "100dvh");
  }
  function faceAgain(yaw) { if (gy.on && gy.ev) { gy.off = yaw - gyroYaw(); vel = [0, 0]; dirty = true; } }       /* the view that was there, wherever one has turned meanwhile */
  function player(info, text, failed) {
    var media;
    if (info.kind === "file") {
      media = document.createElement("video"); media.controls = true; media.setAttribute("controlsList", "nofullscreen"); media.preload = "metadata"; media.setAttribute("playsinline", ""); media.src = info.url;
      media.addEventListener("error", failed);
    } else {
      media = document.createElement("iframe");
      media.src = (info.kind === "youtube" ? "https://www.youtube-nocookie.com/embed/" + info.id + "?autoplay=1&rel=0&playsinline=1" : "https://player.vimeo.com/video/" + info.id + "?autoplay=1&dnt=1");
      media.setAttribute("sandbox", "allow-scripts allow-same-origin allow-presentation");
      media.setAttribute("allow", "autoplay; fullscreen; picture-in-picture"); media.setAttribute("allowfullscreen", "");
      media.setAttribute("referrerpolicy", "strict-origin-when-cross-origin"); media.title = text || L.vplay;
    }
    return media;
  }
  function bigVideo(info, text, failed) {              /* the cross, Esc or its end closes it */
    if (lb) return;
    lb = document.createElement("div"); lb.id = "imgov"; lb.className = "vidov"; lb.setAttribute("role", "dialog"); lb.setAttribute("aria-modal", "true");
    var box = document.createElement("div"); box.className = "vbox";
    var x = document.createElement("button"); x.type = "button"; x.className = "vclose"; x.textContent = "\u2715"; x.title = L.vclose; x.setAttribute("aria-label", L.vclose);
    var media = player(info, text, function () { closeLightbox(); failed(); });
    wholeVideo(lb, media);
    box.appendChild(media); lb.appendChild(box); lb.appendChild(x); document.body.appendChild(lb); start(media, true); media.focus();
    x.addEventListener("click", closeLightbox);
    requestAnimationFrame(function () { if (lb) lb.classList.add("on"); });
  }
  function viewNode(to) {                              /* the button of a tag that takes to another point; the one you are at is only marked */
    var b = document.createElement("button"), here = to === st.cur, s = document.createElement("span");
    b.type = "button"; b.className = "vgo"; b.dataset.go = to; b.disabled = here; s.textContent = byId[to].name;
    b.innerHTML = "<svg viewBox='0 0 24 24'><path d='" + (here ? ICONS.place : ICONS.arrow) + "'/></svg>"; b.appendChild(s);
    if (!here) b.title = L.goto + byId[to].name;
    b.addEventListener("click", function (e) { e.stopPropagation(); if (st.busy) return; closeTags(); go(to); });
    return b;
  }
  function dimOf(v) { v = parseInt(v, 10); return v > 0 && v < 4000 ? String(v) : ""; }
  function copyClean(src, dst, depth) {
    if (depth > 24) { dst.appendChild(document.createTextNode(src.textContent || "")); return; }
    for (var n = src.firstChild; n; n = n.nextSibling) {
      if (n.nodeType === 3) { dst.appendChild(document.createTextNode(n.nodeValue)); continue; }
      if (n.nodeType !== 1) continue;
      var tag = (n.namespaceURI === "http://www.w3.org/1999/xhtml" ? n.localName : "svg").toUpperCase();
      if (DROPT[tag]) continue;
      if (!OKT[tag]) { copyClean(n, dst, depth + 1); continue; }     /* unknown tag: keep its text, lose the tag */
      var e = document.createElement(tag.toLowerCase());
      if (tag === "IMG") {
        var rf = n.getAttribute("data-img"), u;
        if (rf) {                                                       /* named: written once in T.images, resolved here (never a src from the tag) */
          u = /^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$/.test(rf) && Object.prototype.hasOwnProperty.call(T.images || {}, rf) && typeof T.images[rf] === "string" ? T.images[rf].trim() : "";
        } else u = String(n.getAttribute("src") || "").trim();           /* old manifests: the data: URI inside the tag */
        if (!IMGRE.test(u)) continue;                                  /* any other source: the picture is dropped */
        e.setAttribute("src", u); e.setAttribute("alt", String(n.getAttribute("alt") || "").slice(0, 300));
        var iw = dimOf(n.getAttribute("width")), ih = dimOf(n.getAttribute("height"));
        if (iw && ih) { e.setAttribute("width", iw); e.setAttribute("height", ih); }   /* both or none: the box keeps its shape while loading */
        dst.appendChild(e); continue;
      }
      if (tag === "A") {
        var to = n.getAttribute("data-view");                            /* a button to another point; an unknown one is just its text */
        if (to !== null && Object.prototype.hasOwnProperty.call(byId, to)) { dst.appendChild(viewNode(to)); continue; }
        var h = safeUrl(n.getAttribute("href"));
        if (!h) { copyClean(n, dst, depth + 1); continue; }
        if (n.hasAttribute("data-video")) {                            /* a video: only an address that passes, of the kind it says; otherwise a plain link */
          var vi = parseVideo(h);
          if (vi && vi.kind === n.getAttribute("data-video")) { dst.appendChild(videoNode(vi, (n.textContent || "").replace(/\s+/g, " ").trim().slice(0, 80))); continue; }
        }
        e.setAttribute("href", h); e.setAttribute("target", "_blank"); e.setAttribute("rel", "noopener noreferrer");
      }
      if (tag !== "BR") copyClean(n, e, depth + 1);
      dst.appendChild(e);
    }
  }
  function cleanHtml(html) {
    var out = document.createDocumentFragment(), doc = null;
    try { doc = new DOMParser().parseFromString("<!DOCTYPE html><html><body>" + String(html), "text/html"); } catch (x) {}
    if (doc && doc.body) copyClean(doc.body, out, 0);
    return out;
  }

  /* ---------- camera ---------- */
  function dir(yaw, pitch) { var c = Math.cos(pitch * D2R); return [c * Math.sin(yaw * D2R), c * Math.cos(yaw * D2R), Math.sin(pitch * D2R)]; }
  function dot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
  function linkPitch(l) { return Math.min((l.pitch || 0) - 8, -4); }      /* arrows lie a bit below the horizon, on the floor */
  /* gyroscope: R = Rz(alpha)·Rx(beta)·Ry(gamma) (W3C: x east, y north, z up); the camera looks out of the back of the phone */
  var gy = { on: false, ev: null, off: 0 };
  /* The sensor trembles, and browsers round it to a tenth of a degree: shown as it comes, the picture never stays still, and in a headset
     that makes one dizzy. So it is smoothed with a «1 euro» filter (Casiez, Roussel and Vogel, 2012) on the whole orientation, a
     quaternion: strong with the head still, next to nothing in a turn, because a picture that lags behind the head is dizzying too.
     The lag never goes over 1 / (2 pi SOFTGAIN) degrees once a turn is going */
  var SOFTREST = .8,           /* Hz let through with the head still */
      SOFTGAIN = .35,          /* Hz more for each degree a second */
      SOFTSPEED = 4,           /* Hz: how fast the speed itself is noticed */
      SOFTSNAP = 25;           /* degrees at which it is not a movement but another place: straight there */
  var soft = { on: true, raw: null, rawT: 0, v: [0, 0, 0], q: null, t: 0 };
  try { soft.on = localStorage.getItem("visita-vrsoft") !== "0"; } catch (x) {}
  function setSoft(on) { soft.on = !!on; try { localStorage.setItem("visita-vrsoft", on ? "1" : "0"); } catch (x) {} dirty = true; refresh(); }
  function qmul(a, b) { return [a[0]*b[0]-a[1]*b[1]-a[2]*b[2]-a[3]*b[3], a[0]*b[1]+a[1]*b[0]+a[2]*b[3]-a[3]*b[2], a[0]*b[2]-a[1]*b[3]+a[2]*b[0]+a[3]*b[1], a[0]*b[3]+a[1]*b[2]-a[2]*b[1]+a[3]*b[0]]; }
  function qturn(a, b) {                               /* from a to b, as a rotation vector in degrees */
    var d = qmul(b, [a[0], -a[1], -a[2], -a[3]]), n = Math.hypot(d[1], d[2], d[3]), k = n < 1e-9 ? 0 : 2 * Math.atan2(n, Math.abs(d[0])) / D2R / n * (d[0] < 0 ? -1 : 1);
    return [d[1] * k, d[2] * k, d[3] * k];
  }
  function qstep(q, v) {                               /* q, turned by a rotation vector in degrees */
    var a = Math.hypot(v[0], v[1], v[2]) * D2R, k = a < 1e-9 ? 0 : Math.sin(a / 2) / a * D2R, r = qmul([Math.cos(a / 2), v[0] * k, v[1] * k, v[2] * k], q), n = Math.hypot(r[0], r[1], r[2], r[3]);
    return r.map(function (x) { return x / n; });
  }
  function passed(hz, dt) { return 1 - Math.exp(-2 * Math.PI * hz * dt); }
  function sensed(e, now) {                            /* a reading: R = Rz(alpha) Rx(beta) Ry(gamma), and the speed it tells */
    var a = e.alpha * D2R / 2, b = e.beta * D2R / 2, g = (e.gamma || 0) * D2R / 2, dt = (now - soft.rawT) / 1000;
    var q = qmul(qmul([Math.cos(a), 0, 0, Math.sin(a)], [Math.cos(b), Math.sin(b), 0, 0]), [Math.cos(g), 0, Math.sin(g), 0]);
    if (!soft.raw || dt > .25) soft.v = [0, 0, 0];
    else if (dt > .001) { var d = qturn(soft.raw, q), k = passed(SOFTSPEED, dt); soft.v = soft.v.map(function (x, i) { return x + (d[i] / dt - x) * k; }); }
    else { soft.raw = q; return; }
    soft.raw = q; soft.rawT = now;
  }
  function oriented(now) {                             /* the orientation to show now */
    var dt = (now - soft.t) / 1000, d = soft.q && qturn(soft.q, soft.raw);
    if (!soft.on || !d || dt > .25 || Math.hypot(d[0], d[1], d[2]) > SOFTSNAP) { soft.q = soft.raw; soft.t = now; return soft.q; }
    if (dt < .001) return soft.q;
    var speed = now - soft.rawT > 100 ? 0 : Math.hypot(soft.v[0], soft.v[1], soft.v[2]), k = passed(SOFTREST + SOFTGAIN * speed, dt);
    soft.t = now; soft.q = qstep(soft.q, d.map(function (x) { return x * k; })); return soft.q;
  }
  function turned(q, v) { var r = qmul(qmul(q, [0, v[0], v[1], v[2]]), [q[0], -q[1], -q[2], -q[3]]); return [r[1], r[2], r[3]]; }
  function gyroRaw() {
    var q = oriented(performance.now()), so = ((screen.orientation && screen.orientation.angle) || window.orientation || 0) * D2R;
    return { f: turned(q, [0, 0, -1]), u: turned(q, [Math.sin(so), Math.cos(so), 0]), r: turned(q, [Math.cos(so), -Math.sin(so), 0]) };
  }
  function rotz(v, t) { var c = Math.cos(t), s = Math.sin(t); return [v[0]*c + v[1]*s, -v[0]*s + v[1]*c, v[2]]; }
  function gyroYaw() { var f = gyroRaw().f; return Math.atan2(f[0], f[1]) / D2R; }
  function basis() {
    if (gy.on && gy.ev) {
      var q = gyroRaw(), o = gy.off * D2R, f = rotz(q.f, o), r = rotz(q.r, o), u = rotz(q.u, o);
      st.yaw = Math.atan2(f[0], f[1]) / D2R; st.pitch = Math.asin(Math.max(-1, Math.min(1, f[2]))) / D2R;
      return { f: f, r: r, u: u };
    }
    return basisFor(st.yaw, st.pitch);
  }
  function basisFor(yaw, pitch) {
    var f = dir(yaw, pitch), r = [Math.cos(yaw * D2R), -Math.sin(yaw * D2R), 0];
    var u = [r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]];
    return { f: f, r: r, u: u };
  }
  var VRFOV = 95;
  function isVR() { return document.body.classList.contains("vr"); }
  var VRDOTS = 34;                                     /* pixels a point of Cardboard takes, a little more than its circle */
  function setLinkUniforms(on) {
    var ls = on && st.cur ? (byId[st.cur].links || []).slice(0, 8) : [];
    NL = ls.length;
    ls.forEach(function (l, i) { var d = dir(l.yaw, linkPitch(l)); LINKS[3*i] = d[0]; LINKS[3*i+1] = d[1]; LINKS[3*i+2] = d[2]; });
    gl.uniform1f(U.N, NL); gl.uniform3fv(U.L, LINKS);
  }
  /* Cardboard: a gaze that rests on the same place zooms in, smoothly; looking somewhere else zooms out, faster. Labels do not stop
     it (the detail a label talks about is what one wants to see closer): their point is zoomed first and opened after, and an open
     text is off to one side. Never on a button, over an open text, with the menu, the settings or a film open, on a link's arrow,
     nor when looking down towards the menu */
  var ZOOM = 1.8,            /* how much closer */
      ZOOM_WAIT = 800,       /* ms the gaze must rest before it starts */
      ZOOM_IN = 1200,        /* ms to get all the way in */
      ZOOM_OUT = 350,        /* ms to get all the way out */
      ZOOM_STILL = 3,        /* degrees the head may wander and still be «resting» */
      ZOOM_LEAVE = 5,        /* degrees that, once zooming, mean «looking somewhere else» */
      ZOOM_FLOOR = -35;      /* pitch below which it never zooms */
  var zm = { f: null, t0: 0, last: 0, k: 0, on: false };      /* off unless asked for: zoomed in, the picture moves more than the head */
  try { zm.on = localStorage.getItem("visita-vrzoom") === "1"; } catch (x) {}
  function zoomNow() { return 1 + (ZOOM - 1) * zm.k * zm.k * (3 - 2 * zm.k); }          /* eased at both ends */
  function zoomStep(b) {
    var now = performance.now(), dt = Math.min(100, now - zm.last); zm.last = now;
    var busy = !zm.on || st.busy || vrMenu || vrVid || (vrCard && (!vrCard.tag || overCard())) || (vg.key && vg.key.indexOf("tag:") !== 0) || st.pitch < ZOOM_FLOOR || gazed(b);
    var moved = !zm.f || Math.acos(Math.max(-1, Math.min(1, dot(zm.f, b.f)))) / D2R > (zm.k > 0 ? ZOOM_LEAVE : ZOOM_STILL);
    if (busy || moved) { zm.f = b.f.slice(); zm.t0 = now; }                              /* start counting again from here */
    var closer = !busy && !moved && now - zm.t0 >= ZOOM_WAIT;
    if (closer) zm.k = Math.min(1, zm.k + dt / ZOOM_IN);
    else if (moved || busy || zm.k < 1) zm.k = Math.max(0, zm.k - dt / ZOOM_OUT);
    if (zm.k > 0) dirty = true;
    return zoomNow();
  }
  function overCard() {                                 /* is the centre of the eye on the open text (or right at its edge)? */
    var r = eyes2[0].getBoundingClientRect(), q = vrCard.a.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2;
    return q.width > 0 && x > q.left - 12 && x < q.right + 12 && y > q.top - 12 && y < q.bottom + 12;
  }
  function zoomReset() { zm.f = null; zm.k = 0; }
  function setVrZoom(on) { zm.on = !!on; zoomReset(); try { localStorage.setItem("visita-vrzoom", on ? "1" : "0"); } catch (x) {} dirty = true; refresh(); }
  /* ---------- actions: a button of the point that shows another panorama made from the same eye ----------
     st.img is the picture shown (the point's id, or one of its views), st.sel the options that are not the first ({action: option}),
     st.want the scene of the last choice: a point that has a picture of that same scene is entered with it (the light stays off) */
  var sw = null, SWAP = 600;
  function sameSet(a, b) { var k = Object.keys(a); return k.length === Object.keys(b).length && k.every(function (x) { return a[x] === b[x]; }); }
  function copyOf(o) { var c = {}; Object.keys(o).forEach(function (k) { c[k] = o[k]; }); return c; }
  function entry(p) {                                  /* the picture a point is entered with */
    var v = st.want ? (p.views || []).filter(function (x) { return x.scene === st.want; })[0] : null;
    return v ? { img: v.id, sel: copyOf(v.set) } : { img: p.id, sel: {} };
  }
  function actionOf(p, id) { return (p.actions || []).filter(function (a) { return a.id === id; })[0]; }
  function chosen(a) { return st.sel[a.id] || a.options[0].id; }
  function reachable(p, a) { var q = a.when && actionOf(p, a.when[0]); return !q || (reachable(p, q) && chosen(q) === a.when[1]); }
  function pathTo(p, a) {                              /* the options that lead to a chained action */
    var q = a.when && actionOf(p, a.when[0]); if (!q) return {};
    var s = pathTo(p, q); if (a.when[1] !== q.options[0].id) s[q.id] = a.when[1]; return s;
  }
  function choose(aid, oid) {                          /* the others go back to their first option; what the action hangs from stays */
    if (st.busy || !st.cur) return;
    var p = byId[st.cur], a = actionOf(p, aid), sel, v = null; if (!a || chosen(a) === oid && !(p.actions || []).some(function (x) { return x.when && x.when[0] === aid && st.sel[x.id]; })) return;
    sel = pathTo(p, a); if (oid !== a.options[0].id) sel[aid] = oid;
    if (Object.keys(sel).length) { v = (p.views || []).filter(function (x) { return sameSet(x.set, sel); })[0]; if (!v) return; }
    var img = v ? v.id : p.id;
    function done() { st.img = img; st.sel = sel; st.want = v ? v.scene || "" : ""; st.busy = false; sw = null; dirty = true; actState(); }
    if (!gl) { flat(img); done(); return; }
    st.busy = true; touch(st.img); var slow = setTimeout(function () { $("msg").textContent = L.loading; }, 400);
    texture(img, function (t) {
      clearTimeout(slow); $("msg").textContent = t ? "" : L.loadfail;
      if (!t) { st.busy = false; return; }
      if (xr.s) { done(); return; }
      sw = { id: img, t0: performance.now(), dur: reduced() ? 200 : SWAP, done: done, on: true, x: 0, b: 0, v: 0, zo: 1, zn: 1 }; dirty = true;
    });
  }
  function stepSw(now) { var u = Math.max(0, Math.min(1, (now - sw.t0) / sw.dur)); sw.x = sstep(0, 1, u); dirty = true; if (u >= 1) sw.done(); }
  function next(a) { var i = a.options.map(function (o) { return o.id; }).indexOf(chosen(a)); return a.options[(i + 1) % a.options.length]; }
  function nameOf(a, o) { return (a.name ? a.name + ": " : "") + o.name; }
  function optionOf(a) { var c = chosen(a); return a.options.filter(function (o) { return o.id === c; })[0]; }
  function mkAct(a) {                                  /* two options: a press changes to the other one; more: it opens the list */
    var p = byId[st.cur], el = document.createElement("div"), b = document.createElement("button"), ic = document.createElement("i"), tx = document.createElement("span"), list = null;
    el.className = "action"; b.type = "button"; b.className = "ab"; ic.innerHTML = "<svg viewBox='0 0 24 24'><path fill-rule='evenodd' d='" + (AICONS[a.icon] || AICONS.swap) + "'/></svg>";
    b.appendChild(ic); b.appendChild(tx); el.appendChild(b);
    if (a.options.length > 2) {
      list = document.createElement("div"); list.className = "ao"; b.setAttribute("aria-haspopup", "true"); b.setAttribute("aria-expanded", "false");
      a.options.forEach(function (o) {
        var x = document.createElement("button"); x.type = "button"; x.textContent = o.name; x.dataset.o = o.id;
        x.addEventListener("click", function (e) { e.stopPropagation(); choose(a.id, o.id); }); list.appendChild(x);
      });
      el.appendChild(list);
    }
    b.addEventListener("click", function (e) {
      e.stopPropagation(); var was = el.classList.contains("open"); closeTags();
      if (!list) choose(a.id, next(a).id); else if (!was) { el.classList.add("open"); b.setAttribute("aria-expanded", "true"); dirty = true; }
    });
    overlay.appendChild(el);
    marks.push({ el: el, yaw: a.yaw, pitch: a.pitch, a: a, state: function () {
      el.hidden = !reachable(p, a); tx.textContent = nameOf(a, optionOf(a)); b.classList.toggle("on", !!st.sel[a.id]);
      if (list) Array.prototype.forEach.call(list.children, function (x) { var on = x.dataset.o === chosen(a); x.classList.toggle("on", on); x.setAttribute("aria-pressed", on); });
      else { b.title = nameOf(a, next(a)); }
    } });
  }
  function actState() {
    marks.forEach(function (m) { if (m.state) m.state(); });
    vrActs.forEach(function (o) { var on = reachable(byId[st.cur], o.act); [o.a, o.b].forEach(function (n) { n.classList.toggle("off", !on); n.classList.toggle("on", !!st.sel[o.act.id]); }); });
    dirty = true;
  }
  function draw() {
    if (!gl) return;
    var w = cv.clientWidth, h = cv.clientHeight, dpr = Math.min(window.devicePixelRatio || 1, 2);
    if (cv.width !== Math.round(w * dpr) || cv.height !== Math.round(h * dpr)) { cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr); }
    if (!st.cur || !st.tex[st.img]) return;
    var fxo = tr && tr.on ? tr : sw, nt = fxo && st.tex[fxo.img || fxo.id] ? fxo : null;
    gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, nt ? st.tex[nt.img || nt.id] : st.tex[st.img]);
    gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, st.tex[st.img]);
    var b = basis(), vr = isVR(), eyes = vr ? 2 : 1, ew = Math.floor(cv.width * (vr ? vrs : 1) / eyes), eh = Math.floor(cv.height * (vr ? vrs : 1)), asp = (w / eyes) / h;
    var th = Math.tan((vr ? VRFOV : st.fov) * D2R / 2) * (vr ? vrs / zoomStep(b) : 1), sx = asp >= 1 ? th : th * asp;
    gl.uniform3fv(U.F, b.f); gl.uniform3fv(U.R, b.r); gl.uniform3fv(U.U, b.u); gl.uniform1i(U.t, 0); gl.uniform1i(U.t2, 1);
    gl.uniform1f(U.A, nt ? 1 : 0);
    if (nt) {                                           /* the arriving panorama is seen looking where we will arrive */
      var b2 = nt === sw ? b : basisFor(nt.yaw, 0);          /* (another option: the same look) */
      gl.uniform3fv(U.F2, b2.f); gl.uniform3fv(U.R2, b2.r); gl.uniform3fv(U.U2, b2.u);
      gl.uniform1f(U.X, nt.x); gl.uniform1f(U.B, nt.b); gl.uniform1f(U.V, nt.v); gl.uniform1f(U.Zo, nt.zo); gl.uniform1f(U.Zn, nt.zn);
    }
    gl.uniform1f(U.K, vr ? VRK : 0.0); gl.uniform2f(U.S, sx, sx / asp); setLinkUniforms(vr && !vrMenu && !vrCard && !vrVid);
    if (vr) { gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT); }
    var x0 = vr ? Math.floor(cv.width / 2) - ew : 0, y0 = Math.floor((cv.height - eh) / 2);
    for (var i = 0; i < eyes; i++) { gl.viewport(x0 + i * ew, y0, ew, eh); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }
    if (vr) { vrLayout(b, sx, sx / asp); if (!vrGaze(b)) gaze(b); } else { place(b); if (gy.on) autoGaze(b); }
  }
  /* How much the horizon is turned on the screen (degrees, clockwise): a phone whose screen does not turn by itself, held sideways,
     shows the picture turned, and the marks turn with it. Looking almost straight up or down there is no horizon: it stays as it was */
  var roll = 0;
  function rollOf(b) { if (!gy.on) roll = 0; else if (Math.hypot(b.r[2], b.u[2]) > .3) roll = Math.atan2(b.r[2], b.u[2]) / D2R; return roll; }
  function room(px, py, w, h, cx, cy) {                /* pixels from a point to the edge of the screen, in a direction */
    return Math.max(0, Math.min(cx > .001 ? (w - px) / cx : cx < -.001 ? -px / cx : 1e9, cy > .001 ? (h - py) / cy : cy < -.001 ? -py / cy : 1e9));
  }
  /* Marks that would fall on top of each other are moved apart, in pixels: the arrows keep their place (they only part from each other)
     and the tags and actions give way by the shortest side. It depends on the zoom and on the size of the screen, never on where one
     looks, so nothing dances when turning. Each item: {yaw, pitch, w, h, link}; it gets {ox, oy}, right and down */
  var GAP = 6, PUSHMAX = 90;
  function spread(items, s) {                          /* s: pixels in a degree */
    items.forEach(function (m) { m.ox = m.oy = 0; });
    for (var pass = 0, moved = true; moved && pass < 60; pass++) {
      moved = false;
      for (var i = 0; i < items.length; i++) for (var j = i + 1; j < items.length; j++) {
        var p = items[i], q = items[j]; if (!p.w || !q.w) continue;
        var turn = ((q.yaw - p.yaw) % 360 + 540) % 360 - 180; if (Math.abs(turn) > 60) continue;
        var x = turn * Math.cos((p.pitch + q.pitch) / 2 * D2R) * s + q.ox - p.ox, y = (p.pitch - q.pitch) * s + q.oy - p.oy;
        var ex = (p.w + q.w) / 2 + GAP - Math.abs(x), ey = (p.h + q.h) / 2 + GAP - Math.abs(y); if (ex <= .5 || ey <= .5) continue;
        var kp = p.link === q.link ? .5 : p.link ? 0 : 1, kq = 1 - kp; moved = true;
        if (ex < ey) { ex *= x < 0 ? -1 : 1; p.ox -= ex * kp; q.ox += ex * kq; } else { ey *= y < 0 ? -1 : 1; p.oy -= ey * kp; q.oy += ey * kq; }
      }
    }
    items.forEach(function (m) { var d = Math.hypot(m.ox, m.oy); if (d > PUSHMAX) { m.ox *= PUSHMAX / d; m.oy *= PUSHMAX / d; } });
  }
  var spr = { of: null, key: "", s: 0 };
  function spreadMarks(w, h, th) {
    var key = w + "x" + h + document.body.classList.contains("notags") + marks.map(function (m) { return m.el.hidden ? "-" : m.a ? chosen(m.a) : ""; }), s = Math.max(w, h) / 2 / th * D2R;
    if (spr.of === marks && spr.key === key && spr.s === s) return;
    if (spr.of !== marks || spr.key !== key) marks.forEach(function (m) { m.el.style.display = ""; m.w = m.el.offsetWidth; m.h = m.el.offsetHeight; });
    spr.of = marks; spr.key = key; spr.s = s; spread(marks, s);
  }
  function cover() {                                   /* what the open text (or list) is over goes away until it closes */
    var o = overlay.querySelector(".tag.open,.action.open"), r = o && o.style.display !== "none" ? (o.querySelector(".tb") || o.lastChild).getBoundingClientRect() : null;
    marks.forEach(function (m) {
      var q = r && m.el !== o ? m.el.getBoundingClientRect() : null;
      m.under = !!(q && q.width && q.left < r.right && q.right > r.left && q.top < r.bottom && q.bottom > r.top); m.el.classList.toggle("under", m.under);
    });
  }
  function place(b) {                                  /* screen position of links and tags */
    var w = cv.clientWidth, h = cv.clientHeight, th = Math.tan(st.fov * D2R / 2), asp = w / h;
    var ro = rollOf(b), c = Math.cos(ro * D2R), s = Math.sin(ro * D2R), lw = Math.abs(c) * w + Math.abs(s) * h, lh = Math.abs(c) * h + Math.abs(s) * w;   /* the screen as the marks see it */
    var tw = Math.min(260, lw * .45), bar = c > .7 ? 56 : 8;                 /* (the bar is only above them when nothing is turned) */
    overlay.style.setProperty("--tw", tw + "px");      /* the width a tag's text may take: it must fit beside its icon */
    overlay.style.setProperty("--ro", ro.toFixed(2) + "deg"); overlay.style.setProperty("--lo", lh * .46 + "px");
    overlay.style.setProperty("--lh", lh * (lh < 500 ? .8 : .46) + "px");      /* (a low screen gives an open text almost all its height) */
    spreadMarks(w, h, th);
    marks.forEach(function (m) {
      var d = dir(m.yaw, m.pitch), z = dot(d, b.f);
      if (z <= 0.05) { m.el.style.display = "none"; return; }
      var sx = asp >= 1 ? th : th * asp, x = dot(d, b.r) / z / sx, y = dot(d, b.u) / z / (sx / asp);
      var px = (x + 1) / 2 * w + c * m.ox - s * m.oy, py = (1 - y) / 2 * h + s * m.ox + c * m.oy;
      m.el.style.display = ""; m.el.style.left = px + "px"; m.el.style.top = py + "px";
      if (m.a) m.el.classList.toggle("up", room(px, py, w, h, -s, c) < lh * .45);                /* the list of options opens where there is room */
      if (m.el.classList.contains("tag")) {
        m.el.classList.toggle("flip", room(px, py, w, h, c, s) < tw + 24);   /* the text goes to the other side near the right edge */
        if (m.el.classList.contains("open")) {           /* a tall text slides to stay on screen (under the bar, above the bottom edge) */
          var tt = m.el.lastChild, H = tt.offsetHeight;
          tt.style.setProperty("--sh", (Math.max(0, H / 2 + bar - room(px, py, w, h, s, -c)) - Math.max(0, H / 2 + 8 - room(px, py, w, h, -s, c))) + "px");
        }
      }
    });
    cover();
  }
  /* Cardboard: the link looked at for 1.4 s (or a tap) is followed */
  var gz = { id: null, t0: 0 }, reticle = $("reticle"), reticle2 = $("reticle2"), cap = $("cap"), cap2 = $("cap2");
  function gazed(b, cone) {
    var best = null, bd = cone || 10;
    (byId[st.cur].links || []).forEach(function (l) {
      var ang = Math.acos(Math.max(-1, Math.min(1, dot(dir(l.yaw, linkPitch(l)), b.f)))) / D2R;
      if (ang < bd) { bd = ang; best = l; }
    });
    return best;
  }
  function gaze(b) {
    var l = gazed(b), now = performance.now();
    if (l) aim("1");
    else if (vrNear >= 70 && (byId[st.cur].links || []).some(function (k) { return dot(dir(k.yaw, linkPitch(k)), b.f) > Math.cos(25 * D2R); })) aim(".45");
    if (!l || st.busy) { gz.id = null; ring(0, now < hintUntil ? L.vrhint : ""); if (now < hintUntil) dirty = true; return; }
    if (gz.id !== l.to) { gz.id = l.to; gz.t0 = now; }
    var k = Math.min(1, (now - gz.t0) / 1400); reticle.style.setProperty("--p", k); reticle2.style.setProperty("--p", k);
    cap.textContent = cap2.textContent = byId[l.to].name; dirty = true;
    if (k >= 1) { gz.id = null; travel(l); }
  }
  /* Gyroscope, whole screen: the same as Cardboard without the headset, and the finger keeps working. What rests under the centre for
     a moment is pressed: an arrow, a tag, a button of its text, an action. What one finds there on arriving, or has just pressed, waits
     until one looks away and back; with a finger down, or with a card or the map over the picture, nothing is pressed */
  var AUTO = 1400,             /* ms looking at it (a tag or a video, that cover the view, take TAG_DWELL as in Cardboard) */
      AUTOCONE = 6,            /* degrees round an arrow (less than in Cardboard: looking straight ahead must not walk) */
      AUTOPAD = 20,            /* pixels round the point of a tag and round an action */
      AUTOAWAY = 32;           /* degrees from its point at which a tag opened this way closes by itself */
  var ag = { key: null, t0: 0, mute: null, cur: null, tag: null, at: 0 };
  function autoTarget(b) {                             /* {k: what it is, run, text}, or null; {} is a text being read: the arrows behind it wait */
    if (st.busy || tr || sw || lb || big.open || Object.keys(ptrs).length) return null;
    var r = cv.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, e = document.elementFromPoint(x, y);
    if (!e || (e !== cv && !overlay.contains(e))) return null;
    var n = e === cv ? null : e.closest(".vgo,.vplay,.ao button,.ab"), bd = 1e9;
    if (!n && e !== cv && e.closest(".tt,.ao")) return {};
    if (!n) Array.prototype.forEach.call(overlay.querySelectorAll(".ti,.ab"), function (t) {
      var q = t.getBoundingClientRect(), d = Math.hypot(Math.max(q.left - x, 0, x - q.right), Math.max(q.top - y, 0, y - q.bottom));
      if (q.width && !t.parentNode.classList.contains("under") && d <= AUTOPAD && d < bd) { bd = d; n = t; }
    });
    if (n) {
      if (n.disabled || (n.className === "ti" && n.parentNode.classList.contains("open"))) return {};
      var tag = n.className === "ti", name = n.title || (tag ? "" : n.textContent);
      return { k: n, ms: tag || n.className === "vplay" ? TAG_DWELL : AUTO, text: name, run: function () { if (n.className === "ti") ag.tag = n.parentNode; n.click(); } };
    }
    var l = gazed(b, AUTOCONE); if (l && marks.some(function (m) { return m.under && m.to === l.to; })) return {};
    return l ? { k: "to:" + l.to, text: byId[l.to].name, run: function () { travel(l); } } : null;
  }
  function autoGaze(b) {
    var now = performance.now(), t = autoTarget(b), k = t && t.k || null;
    if (ag.tag) {                                      /* a tag that the look opened */
      var m = marks.filter(function (x) { return x.el === ag.tag; })[0];
      if (!m || !m.el.classList.contains("open")) ag.tag = null;
      else if (dot(dir(m.yaw, m.pitch), b.f) < Math.cos(AUTOAWAY * D2R)) { ag.tag = null; closeTags(); }
    }
    if (ag.cur !== st.cur) { if (st.busy) return autoRing(0, "", false); ag.cur = st.cur; ag.mute = k; }
    if (st.busy || sw || lb || big.open || Object.keys(ptrs).length) { ag.key = null; return autoRing(0, "", false); }     /* nothing is looked at meanwhile, so what was pressed keeps waiting */
    if (now - ag.at < 200) ag.mute = k;                /* what has just opened under the look is not pressed either */
    if (ag.mute && k !== ag.mute) ag.mute = null;
    if (!k || k === ag.mute) { ag.key = null; return autoRing(0, "", false); }
    if (k !== ag.key) { ag.key = k; ag.t0 = now; }
    var p = Math.min(1, (now - ag.t0) / (t.ms || AUTO)); autoRing(p, t.text, true);
    if (p >= 1) { ag.key = null; ag.mute = k; ag.at = now; t.run(); }
  }
  function autoRing(p, text, on) {
    reticle.style.setProperty("--p", p); reticle.style.opacity = on ? "1" : "0"; cap.textContent = text;
    cap.style.setProperty("--ro", roll.toFixed(2) + "deg");
  }
  function autoOff() { ag.key = ag.mute = ag.cur = ag.tag = null; reticle.style.opacity = ""; ring(0, ""); }
  function loop(now) { if (tr) stepTr(now || performance.now()); if (sw) stepSw(performance.now()); if (lb && lb.back) upright(lb); else if (dirty || gy.on || vel[0] || vel[1]) { dirty = false; inertia(); draw(); } requestAnimationFrame(loop); }

  /* ---------- Cardboard: size of the stereo picture, tags and the floor menu. Everything is DOM drawn twice (one box per eye);
     what is "clicked" is what stays under the centre of the eye (or a tap, the headset's button) ---------- */
  var TAG_DWELL = 2600,        /* ms looking at a label's point to open it: after the zoom is all the way in */
      CARDTURN = 42,           /* degrees to the right of its point that a label's text opens */
      CARDLEVEL = 8,           /* its pitch is that of the point, kept this close to the horizon */
      CARDPITCH = 4;           /* pitch of the settings and information cards */
  var VRK = 0.22, vrui = $("vrui"), eyes2 = [$("eyeL"), $("eyeR")], cards = [], vrs = 1;
  var vg = { key: null, t0: 0, mute: null }, vrCard = null, vrMenu = null, vrTags = [], vrActs = [], vrVid = null, menuArmed = false, hintUntil = 0, vrDot = false;
  try { vrDot = localStorage.getItem("visita-vrdot") === "1"; } catch (x) {}
  function setVrDot(on) { vrDot = !!on; try { localStorage.setItem("visita-vrdot", vrDot ? "1" : "0"); } catch (x) {} dirty = true; refresh(); }
  try { vrs = Math.max(.5, Math.min(1, parseFloat(localStorage.getItem("visita-vrsize")) || 1)); } catch (x) {}
  function setVrSize(v) { vrs = Math.round(Math.max(.5, Math.min(1, v)) * 100) / 100; try { localStorage.setItem("visita-vrsize", String(vrs)); } catch (x) {} dirty = true; if (vrMenu) fillMenu(); refresh(); }
  function el(tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }
  function pair(node, yaw, pitch) {                    /* the node goes to the left eye, its copy to the right one */
    var o = { a: node, b: node.cloneNode(true), yaw: yaw, pitch: pitch };
    eyes2[0].appendChild(o.a); eyes2[1].appendChild(o.b); cards.push(o); return o;
  }
  function mirror(o) { var c = o.a.cloneNode(true); eyes2[1].replaceChild(c, o.b); o.b = c; var s = o.a.querySelector(".vrbody"); if (s) c.querySelector(".vrbody").scrollTop = s.scrollTop; }
  function drop(o) { if (!o) return; [o.a, o.b].forEach(function (n) { if (n.parentNode) n.parentNode.removeChild(n); }); cards.splice(cards.indexOf(o), 1); }
  function vrClear() { zoomReset(); stopVideo(); cards.slice().forEach(drop); vrCard = vrMenu = null; vrTags = []; vrActs = []; vg.key = vg.mute = null; }
  function vrBuild() {                                 /* the tags of the current point */
    vrClear(); if (!st.cur) return;
    (byId[st.cur].tags || []).forEach(function (g, i) {
      var n = el("div", "vrtag"); n.innerHTML = g.icon && ICONS[g.icon] ? "<svg viewBox='0 0 24 24'><path fill-rule='evenodd' d='" + ICONS[g.icon] + "'/></svg>" : "";
      n.dataset.k = "tag:" + i; var o = pair(n, g.yaw, g.pitch); o.g = g; o.yaw0 = g.yaw; o.pitch0 = g.pitch; vrTags.push(o);
    });
    (byId[st.cur].actions || []).forEach(function (a, i) {
      var n = el("div", "vrtag vract"); n.innerHTML = "<svg viewBox='0 0 24 24'><path fill-rule='evenodd' d='" + (AICONS[a.icon] || AICONS.swap) + "'/></svg>";
      n.dataset.k = "act:" + i; var o = pair(n, a.yaw, a.pitch); o.act = a; o.yaw0 = a.yaw; o.pitch0 = a.pitch; vrActs.push(o);
    });
    actState();
  }
  function btn(key, text, cls) { var b = el("div", "vrbtn" + (cls ? " " + cls : ""), text); b.dataset.k = key; return b; }
  function openCard(o) {                               /* the whole text of a tag, fixed in the world where the tag is */
    if (vrCard) drop(vrCard);
    var box = el("div", "vrcard vrtext"), body = el("div", "vrbody tb"), g = o.g;
    if (typeof g.html === "string" && g.html.trim()) body.appendChild(cleanHtml(g.html)); else { body.className += " plain"; body.textContent = String(g.text || ""); }
    var files = [];                                     /* a video file can be drawn for both eyes; a YouTube or Vimeo player cannot be copied */
    Array.prototype.forEach.call(body.querySelectorAll(".vid"), function (v) {
      if (v.info.kind === "file") files.push(v.info); else v.appendChild(el("div", "vrnote", L.vrnovid));
    });
    var gos = el("div", "vrrow vrgos");                  /* its buttons to other points: out of the text, so they are always in sight */
    Array.prototype.forEach.call(body.querySelectorAll(".vgo"), function (b) {
      var x = b.disabled ? el("div", "vrbtn on", b.textContent) : btn("go:" + b.dataset.go, b.textContent), nx = b.nextSibling;
      gos.appendChild(x); if (nx && nx.nodeName === "BR") nx.parentNode.removeChild(nx); b.parentNode.removeChild(b);
    });
    var says = body.textContent.trim() || body.querySelector("img");
    if (!says && !files.length && !gos.firstChild) return;
    var row = el("div", "vrrow"); row.appendChild(btn("up", "\u25b2")); row.appendChild(btn("close", "\u2715")); row.appendChild(btn("down", "\u25bc"));
    files.forEach(function (f, i) { row.appendChild(btn("video:" + i, "\u25b6 " + L.vrvideo + (files.length > 1 ? " " + (i + 1) : ""))); });
    if (!says && !files.length) { row.innerHTML = ""; row.appendChild(btn("close", "\u2715")); } else box.appendChild(body);
    if (gos.firstChild) box.appendChild(gos);
    box.appendChild(row);
    vrCard = pair(box, o.yaw + CARDTURN, Math.max(-CARDLEVEL, Math.min(CARDLEVEL, o.pitch)));     /* beside the point, never over it */
    vrCard.tag = true; vrCard.from = o.a.dataset.k; vrCard.files = files;
  }
  function openOptions(o) {                             /* an action with more than two options: the list, beside its button */
    if (vrCard) drop(vrCard);
    var box = el("div", "vrcard vrset"), a = o.act;
    if (a.name) box.appendChild(el("b", "vrhead", a.name));
    var list = el("div", "vrlist"); a.options.forEach(function (x) { list.appendChild(btn("opt:" + x.id, x.name, x.id === chosen(a) ? "on" : "")); });
    box.appendChild(list); box.appendChild(btn("close", "\u2715"));
    vrCard = pair(box, o.yaw, Math.max(-CARDLEVEL, Math.min(CARDLEVEL, o.pitch))); vrCard.act = a; vrCard.from = o.a.dataset.k; vrCard.fresh = performance.now();
  }
  function openInfo() {                                /* the project's information card, read like a long tag, in front of where one looks */
    var yaw = vrMenu ? vrMenu.yaw - menuTurn(vrMenu, basis()) : st.yaw, p = byId[st.cur];
    stopVideo(); if (vrCard) drop(vrCard); if (vrMenu) { drop(vrMenu); vrMenu = null; }
    var box = el("div", "vrcard vrinfo"), body = el("div", "vrbody tb"), row = el("div", "vrrow");
    body.appendChild(el("h3", "", T.title));
    if (T.subtitle) body.appendChild(el("p", "vrsub", T.subtitle));
    if (T.info) body.appendChild(el("p", "pre", T.info));
    if (p.text) { body.appendChild(el("h4", "", L.view + " \u00b7 " + p.name)); body.appendChild(el("p", "pre", p.text)); }
    row.appendChild(btn("up", "\u25b2")); row.appendChild(btn("close", "\u2715")); row.appendChild(btn("down", "\u25bc"));
    box.appendChild(body); box.appendChild(row); vrCard = pair(box, yaw, CARDPITCH);
  }
  function openSettings() {                             /* the settings, at eye level, in front of where one looks and over everything */
    var yaw = vrMenu ? vrMenu.yaw - menuTurn(vrMenu, basis()) : st.yaw;
    stopVideo(); if (vrCard) drop(vrCard); if (vrMenu) { drop(vrMenu); vrMenu = null; }
    vrCard = pair(el("div", "vrcard vrset"), yaw, CARDPITCH); vrCard.settings = true; fillSettings();
  }
  function fillSettings() {
    var box = vrCard.a; box.innerHTML = "";
    function row() { var r = el("div", "vrrow"); box.appendChild(r); return r; }
    function toggle(key, on, text) { var b = btn(key, (on ? "\u25c9 " : "\u25cb ") + text, on ? "on" : ""); b.setAttribute("role", "switch"); b.setAttribute("aria-checked", on); return b; }
    var size = row(); size.appendChild(btn("smaller", "\u2212")); size.appendChild(el("span", "vrsize", L.vrsize + " " + Math.round(vrs * 100) + " %")); size.appendChild(btn("bigger", "+"));
    var sw = row(); sw.appendChild(toggle("dot", vrDot, L.vrdot)); sw.appendChild(toggle("zoom", zm.on, L.vrzoom));
    row().appendChild(toggle("soft", soft.on, L.vrsoft));
    var end = row(); end.appendChild(btn("exit", L.vrexit)); end.appendChild(btn("close", "\u2715"));
    mirror(vrCard); dirty = true;
  }
  function refresh() { if (vrCard && vrCard.settings) fillSettings(); }
  function openVideo(info, from) {                      /* one player (one sound), its picture painted once per eye */
    stopVideo(); if (vrCard) { drop(vrCard); vrCard = null; }
    var v = document.createElement("video"); v.setAttribute("playsinline", ""); v.preload = "auto"; v.className = "vrsource"; v.src = info.url;
    var box = el("div", "vrcard vrvideo"), bar = el("div", "vrcard vrbar"), row = el("div", "vrrow"), level = Math.max(-15, Math.min(15, st.pitch));
    row.appendChild(btn("play", "\u25b6")); row.appendChild(btn("back", "\u21ba 10 s")); row.appendChild(btn("vclose", "\u2715")); bar.appendChild(row);
    box.appendChild(el("canvas")); box.appendChild(el("div", "vrnote"));
    document.body.appendChild(v); var me = vrVid = { v: v, from: from, yaw: st.yaw, level: level, tip: performance.now() + 6000, card: pair(box, st.yaw, 0), bar: pair(bar, st.yaw, level - BARDOWN) };
    function says(label, note) {                        /* the play button and the line under it, in both eyes */
      if (vrVid !== me) return;
      me.note = note; vrNote();
      [me.bar.a, me.bar.b].forEach(function (n) { n.querySelector("[data-k=play]").textContent = label; });
    }
    v.addEventListener("playing", function () { says("\u275a\u275a", me.hush ? L.vrsound : ""); });
    v.addEventListener("pause", function () { says("\u25b6", ""); });
    v.addEventListener("error", function () { says("\u25b6", L.vfail); });
    v.addEventListener("ended", function () { if (vrVid === me) stopVideo(); });
    me.says = says; playVideo();
  }
  function playVideo() {                                /* some phones only start a film with sound from a touch */
    var me = vrVid, pr = me.v.play();
    if (pr && pr.catch) pr.catch(function (e) { 
      if (!e || e.name !== "NotAllowedError" || vrVid !== me) return;
      if (me.v.muted) { me.says("\u25b6", L.vrpress); return; }
      me.v.muted = me.hush = true; playVideo();         /* seen at once without sound; a touch gives it back */
    });
  }
  function vrNote() {                                   /* the line of the video: what it has to say, or for a moment where its buttons are */
    var me = vrVid, t = me.note || (performance.now() < me.tip ? L.vrlow : "");
    [me.card.a, me.card.b].forEach(function (n) { var x = n.querySelector(".vrnote"); if (x.textContent !== t) x.textContent = t; });
  }
  /* The video fills each eye and goes with the head, so the head can no longer point at its buttons. They wait below:
     lowering the head brings them, and they stay there to be looked at. Closing it, or its end, gives back the view there was */
  var BARDOWN = 30, BARSHOW = 14;                       /* degrees below where one looked: the buttons, and where they come out */
  function stopVideo() {
    var me = vrVid; if (!me) return; vrVid = null; drop(me.bar); faceAgain(me.yaw); me.v.pause(); me.v.removeAttribute("src"); me.v.load();
    if (me.v.parentNode) me.v.parentNode.removeChild(me.v); drop(me.card);
  }
  function paintVideo(ew, eh) {
    var v = vrVid.v, asp = v.videoWidth ? v.videoWidth / v.videoHeight : 16 / 9, w = Math.round(Math.min(ew, eh * asp)), h = Math.round(w / asp), k = Math.min(2, window.devicePixelRatio || 1), W = Math.round(w * k), H = Math.round(h * k);
    vrNote();
    [vrVid.card.a, vrVid.card.b].forEach(function (n) {
      var c = n.querySelector("canvas"); if (c.width !== W || c.height !== H) { c.width = W; c.height = H; c.style.width = w + "px"; c.style.height = h + "px"; }
      if (v.readyState >= 2) c.getContext("2d").drawImage(v, 0, 0, W, H);
    });
  }
  function zonesVr() {                                 /* what the menu can show: each map, or without maps the zones (or all the points) */
    if (MAPS.length) return MAPS.map(function (m) { return { name: m.name && m.name !== "\u00b7" ? m.name : T.title, map: m, points: T.points.filter(function (p) { return posOn(p, m); }), color: colorOf(m.floor) }; });
    if (FL.length) return FL.map(function (f) { return { name: f.name, points: T.points.filter(function (p) { return floorOf(p) === f.id; }), color: f.color }; });
    return [{ name: T.title, points: T.points }];
  }
  function openMenu(yaw) {
    var Z = zonesVr(), p = byId[st.cur], cur = 0;
    var here = Z.filter(function (z) { return z.points.indexOf(p) >= 0; });
    cur = Math.max(0, Z.indexOf(here.filter(function (z) { return !z.map || z.map.floor === floorOf(p); })[0] || here[0]));
    stopVideo(); if (vrCard) { drop(vrCard); vrCard = null; }
    vrMenu = pair(el("div", "vrcard vrmenu"), yaw, 0); vrMenu.zone = cur; vrMenu.page = 0; fillMenu();
  }
  function fillMenu() {
    var box = vrMenu.a, Z = zonesVr(), z = Z[vrMenu.zone] || Z[0]; box.innerHTML = "";
    if (Z.length > 1) {
      var tabs = el("div", "vrrow");
      Z.forEach(function (x, i) { var b = btn("zone:" + i, x.name, i === vrMenu.zone ? "on" : ""); if (x.color) b.style.borderColor = x.color; tabs.appendChild(b); });
      box.appendChild(tabs);
    }
    if (z.map) {
      var m = z.map, mb = el("div", "vrmap");
      z.points.forEach(function (q) {
        var xy = posOn(q, m), d = el("div", "vrdot" + (q.id === st.cur ? " on" : "")); d.dataset.k = "go:" + q.id; d.style.left = (xy[0] * 100) + "%"; d.style.top = (xy[1] * 100) + "%";
        var c = colorOf(floorOf(q)); if (c) d.style.setProperty("--dc", c); d.appendChild(el("span", "", q.name)); mb.appendChild(d);
      });
      box.appendChild(mb);
      getSrc(m.key, function (src) { if (src && vrMenu && vrMenu.a === box && mb.parentNode === box) { mb.style.backgroundImage = "url(" + src + ")"; mirror(vrMenu); } });
      mapDims(m, function (asp) { if (vrMenu && mb.parentNode === box) { mb.dataset.asp = asp; dirty = true; } });
    } else {                                           /* no map: the names, six at a time */
      var list = el("div", "vrlist"), n = 6, from = vrMenu.page * n;
      z.points.slice(from, from + n).forEach(function (q) { list.appendChild(btn("go:" + q.id, q.name, q.id === st.cur ? "on" : "")); });
      if (z.points.length > n) list.appendChild(btn("more", "\u2026"));
      box.appendChild(list);
    }
    var bar = el("div", "vrrow"); bar.appendChild(btn("opts", "\u2699 " + L.vropts)); bar.appendChild(btn("info", "\u24d8 " + L.info)); box.appendChild(bar);   /* under the map */
    mirror(vrMenu); dirty = true;
  }
  function vrAct(key) {
    var i = key.indexOf(":"), k = i < 0 ? key : key.slice(0, i), v = i < 0 ? "" : key.slice(i + 1);
    if (k === "tag") openCard(vrTags[+v]);
    else if (k === "act") { var ac = vrActs[+v]; vg.mute = key; if (ac.act.options.length > 2) openOptions(ac); else choose(ac.act.id, next(ac.act).id); }   /* once per look */
    else if (k === "opt") { var act = vrCard.act; vg.mute = vrCard.from; drop(vrCard); vrCard = null; choose(act.id, v); }
    else if (k === "info") openInfo();
    else if (k === "video") openVideo(vrCard.files[+v], vrCard.from);
    else if (k === "play") { if (vrVid.v.paused) playVideo(); else vrVid.v.pause(); }
    else if (k === "back") vrVid.v.currentTime = Math.max(0, vrVid.v.currentTime - 10);
    else if (k === "vclose") { vg.mute = vrVid.from; stopVideo(); }
    else if (k === "close") { vg.mute = vrCard && vrCard.from; drop(vrCard); vrCard = null; }
    else if (k === "up" || k === "down") { var s = vrCard.a.querySelector(".vrbody"); s.scrollTop += (k === "up" ? -.7 : .7) * s.clientHeight; mirror(vrCard); }
    else if (k === "smaller") setVrSize(vrs - .04);
    else if (k === "bigger") setVrSize(vrs + .04);
    else if (k === "opts") openSettings();
    else if (k === "dot") setVrDot(!vrDot);
    else if (k === "zoom") setVrZoom(!zm.on);
    else if (k === "soft") setSoft(!soft.on);
    else if (k === "exit") { vrOff(); if (document.fullscreenElement) document.exitFullscreen(); }
    else if (k === "zone") { vrMenu.zone = +v; vrMenu.page = 0; fillMenu(); }
    else if (k === "more") { var z = zonesVr()[vrMenu.zone]; vrMenu.page = (vrMenu.page + 1) % Math.ceil(z.points.length / 6); fillMenu(); }
    else if (k === "go") { drop(vrMenu); vrMenu = null; if (v !== st.cur) show(v); }
    dirty = true;
  }
  function vrSpread(s) {                               /* the same in Cardboard: the points are turned a little, away from each other and from the circles of the arrows */
    var all = vrTags.concat(vrActs).filter(function (o) { return !o.a.classList.contains("off"); }), n = VRDOTS;
    var items = all.map(function (o) { return { yaw: o.yaw0, pitch: o.pitch0, w: n, h: n, link: false }; });
    spread(items.concat((byId[st.cur].links || []).map(function (l) { return { yaw: l.yaw, pitch: linkPitch(l), w: n, h: n, link: true }; })), s);
    all.forEach(function (o, i) { o.pitch = o.pitch0 - items[i].oy / s; o.yaw = o.yaw0 + items[i].ox / s / Math.max(.2, Math.cos(o.pitch0 * D2R)); });
  }
  function vrLayout(b, sx, sy) {                        /* place the two eye boxes and what is in them */
    var w = cv.clientWidth, h = cv.clientHeight, ew = w * vrs / 2, eh = h * vrs;
    document.body.style.setProperty("--vrq", (ew / 2) + "px");
    if (st.cur && !zm.k) vrSpread(ew / 2 / sx * D2R);
    eyes2.forEach(function (e, i) { e.style.width = ew + "px"; e.style.height = eh + "px"; e.style.left = (w / 2 - ew + i * ew) + "px"; e.style.top = ((h - eh) / 2) + "px"; e.style.setProperty("--ew", ew + "px"); e.style.setProperty("--eh", eh + "px"); });
    if (menuArmed && !vrMenu && !vrVid && st.pitch < -52 && !st.busy) { menuArmed = false; openMenu(st.yaw); }
    if (st.pitch > -35) menuArmed = true;
    if (vrMenu && (st.pitch > -22 || Math.abs(menuTurn(vrMenu, b)) > 70)) { drop(vrMenu); vrMenu = null; }
    if (vrCard) {                                     /* looking away closes it, but only once it has been looked towards (it may open above the head's reach) */
      var seen = dot(dir(vrCard.yaw, vrCard.pitch), b.f);
      if (seen > Math.cos(48 * D2R)) vrCard.seen = true; else if (vrCard.seen && seen < Math.cos(75 * D2R)) { drop(vrCard); vrCard = null; }
    }
    vrui.classList.toggle("over", !!(vrMenu || vrCard || vrVid));
    cards.forEach(function (o) {
      if (o === vrMenu) { menuLayout(o, b, sx, ew, eh); return; }
      if (vrVid) {
        if (o === vrVid.card) { [o.a, o.b].forEach(function (n) { n.style.display = ""; n.style.left = n.style.top = "50%"; }); return; }
        if (o === vrVid.bar && st.pitch > vrVid.level - BARSHOW) { o.yaw = st.yaw; [o.a, o.b].forEach(function (n) { n.style.display = "none"; }); return; }
      }
      var d = dir(o.yaw, o.pitch), z = dot(d, b.f), shown = z > .2, qx = 0, qy = 0;
      if (shown) {                                      /* the inverse of the lens correction of the shader */
        var wx = dot(d, b.r) / z / sx, wy = dot(d, b.u) / z / sy, k = 1;
        qx = wx; qy = wy; for (var i = 0; i < 6; i++) { k = 1 + VRK * (qx * qx + qy * qy); qx = (qx + wx / k) / 2; qy = (qy + wy / k) / 2; }
      }
      [o.a, o.b].forEach(function (n) {
        n.style.display = shown ? "" : "none"; n.style.left = ((qx + 1) / 2 * ew) + "px"; n.style.top = ((1 - qy) / 2 * eh) + "px";
      });
    });
    if (vrVid) paintVideo(ew, eh);
  }
  /* The menu hangs below the horizon, and the head only goes down to the floor: fixed in the world, its lower rows could never be
     brought under the centre, and looking that low a turn of the head barely moves things sideways. So it follows the gaze in its own
     way: sideways by how much the head has turned, whatever the pitch; up and down with its top at MENUTOP and its bottom before
     MENULOW, never slower than the panorama itself. The turn is read from the eyes' right vector, steady even looking straight down */
  var MENUTOP = -36, MENULOW = -82;
  function menuTurn(o, b) { return ((o.yaw - Math.atan2(-b.r[1], b.r[0]) / D2R) % 360 + 540) % 360 - 180; }
  function menuLayout(o, b, sx, ew, eh) {
    var a = menuTurn(o, b), shown = Math.abs(a) < 70, wx = shown ? Math.tan(a * D2R) / sx : 0, q = wx;
    for (var i = 0; i < 6; i++) q = (q + wx / (1 + VRK * q * q)) / 2;
    var mb = o.a.querySelector(".vrmap"), asp = mb ? +mb.dataset.asp || 1.5 : 1.5, mw = Math.min(ew * .8, eh * .45 * asp);
    [o.a, o.b].forEach(function (n) {
      var m = n.querySelector(".vrmap"); if (m) { m.style.width = mw + "px"; m.style.height = (mw / asp) + "px"; }
      n.style.display = shown ? "" : "none";
    });
    var gain = Math.max(eh / 2 / Math.tan(VRFOV * D2R / 2) * D2R, o.a.offsetHeight / (MENUTOP - MENULOW)), top = eh / 2 - gain * (MENUTOP - st.pitch);
    [o.a, o.b].forEach(function (n) { n.style.left = ((q + 1) / 2 * ew) + "px"; n.style.top = top + "px"; });
  }
  var vrNear = 1e9;                                     /* pixels from the centre to the closest thing that can be clicked */
  function vrTarget() {                                 /* what is under the centre of the left eye */
    var r = eyes2[0].getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, best = null, bd = 1e9, top = vrVid ? vrVid.bar : vrMenu || vrCard;
    vrNear = 1e9;
    (top ? [top.a] : vrTags.concat(vrActs).map(function (o) { return o.a; })).forEach(function (root) {
      var list = root.dataset.k ? [root] : root.querySelectorAll("[data-k]");
      Array.prototype.forEach.call(list, function (n) {
        var q = n.getBoundingClientRect(), pad = n.classList.contains("vrdot") ? 10 : n.classList.contains("vrtag") ? 10 * zoomNow() : 0;    /* a label's point keeps being looked at as it is zoomed */
        if (q.width) vrNear = Math.min(vrNear, Math.hypot(Math.max(q.left - x, 0, x - q.right), Math.max(q.top - y, 0, y - q.bottom)));
        if (!q.width || x < q.left - pad || x > q.right + pad || y < q.top - pad || y > q.bottom + pad) return;
        var d = Math.hypot(x - (q.left + q.right) / 2, y - (q.top + q.bottom) / 2); if (d < bd) { bd = d; best = n.dataset.k; }
      });
    });
    return best;
  }
  function vrHot(key) {
    cards.forEach(function (o) { [o.a, o.b].forEach(function (root) {
      (root.dataset.k ? [root] : Array.prototype.slice.call(root.querySelectorAll("[data-k]"))).forEach(function (n) { n.classList.toggle("hot", n.dataset.k === key); });
    }); });
  }
  /* the dot is only there when there is something to click: see-through when it is close, solid when it is on it */
  function aim(o) { reticle.style.opacity = reticle2.style.opacity = vrDot && o === "0" ? "1" : o; }   /* the «centre dot» setting keeps it in sight, to line up the lenses */
  function ring(p, text) { reticle.style.setProperty("--p", p); reticle2.style.setProperty("--p", p); cap.textContent = cap2.textContent = text || ""; }
  var sc = { dir: 0, t0: 0, last: 0, at: 0, el: null };
  function vrScroll() {                                 /* the text of a card follows the head: its lower part moves it on, its upper part back, the middle stays still */
    if (!vrCard) return false;
    var a = vrCard.a.querySelector(".vrbody"); if (!a) return false;   /* the settings have no text to run through */
    var max = a.scrollHeight - a.clientHeight, now = performance.now(), dt = Math.min(.1, (now - sc.last) / 1000);
    sc.last = now; if (sc.el !== a) { sc.el = a; sc.dir = 0; }
    if (max <= 1) return false;
    var r = eyes2[0].getBoundingClientRect(), q = a.getBoundingClientRect(), x = r.left + r.width / 2, y = r.top + r.height / 2, z = q.height * .32, d = 0, k = 0;
    if (x >= q.left && x <= q.right && y >= q.top && y <= q.bottom) {
      if (y > q.bottom - z) { d = 1; k = (y - q.bottom + z) / z; } else if (y < q.top + z) { d = -1; k = (q.top + z - y) / z; }
    }
    if (d !== sc.dir) { sc.dir = d; sc.t0 = now; sc.at = a.scrollTop; }
    else if (d && now - sc.t0 > 350) {                  /* a moment's wait: crossing the text on the way to a button does not move it */
      sc.at = Math.max(0, Math.min(max, sc.at + d * (25 + 110 * k) * dt));
      [vrCard.a, vrCard.b].forEach(function (n) { n.querySelector(".vrbody").scrollTop = sc.at; });
    }
    [vrCard.a, vrCard.b].forEach(function (n) { var t = n.querySelector(".vrbody"); t.classList.toggle("above", a.scrollTop > 1); t.classList.toggle("below", a.scrollTop < max - 1); });
    return true;
  }
  function vrGaze(b) {                                  /* true: the menu, a card or a tag takes the look (the arrows wait) */
    var key = vrTarget(), now = performance.now();
    if (vrCard && vrCard.fresh) {                       /* a list opens where one is looking: the option that falls there is not chosen until one looks away and back */
      if (now - vrCard.fresh > 150) { vrCard.fresh = 0; vg.mute = key; } else key = null;
    }
    if (vg.mute && key !== vg.mute) vg.mute = null;
    if (key === vg.mute) key = null;
    vrHot(key);
    var reading = vrScroll();                           /* over a long text the dot stays, see-through: it is what drives it */
    aim(key ? "1" : vrNear < 70 || (reading && sc.dir) ? ".45" : "0");
    if (!key || st.busy) { vg.key = null; if (vrMenu || vrCard || vrVid) { ring(0, ""); gz.id = null; dirty = true; return true; } return false; }
    if (vg.key !== key) { vg.key = key; vg.t0 = now; }
    var k = Math.min(1, (now - vg.t0) / (key.indexOf("tag:") === 0 ? TAG_DWELL : 1200)), ac = key.indexOf("act:") === 0 ? vrActs[+key.slice(4)].act : null;
    ring(k, ac ? ac.options.length > 2 ? nameOf(ac, optionOf(ac)) : nameOf(ac, optionOf(ac)) + " \u2192 " + next(ac).name : ""); gz.id = null; dirty = true;
    if (k >= 1) { vg.t0 = now + (/^(tag:|video:|play$|opts$|dot$|zoom$|soft$|info$)/.test(key) ? 1e9 : 0);   /* these ones once per look */ vrAct(key); }
    return true;
  }
  function vrTap() {                                    /* the headset's button or a finger: what is looked at, at once */
    if (vrVid && vrVid.hush) { vrVid.hush = vrVid.v.muted = false; vrVid.says("\u275a\u275a", ""); playVideo(); return; }
    var key = vrTarget();
    if (key) { vrAct(key); vg.key = null; return; }
    if (vrVid) { vrAct("play"); return; }
    if (vrMenu || vrCard) return;
    var l = gazed(basis()); if (l) travel(l);
  }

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
  function closeTags() {
    overlay.querySelectorAll(".action.open").forEach(function (t) { t.classList.remove("open"); t.firstChild.setAttribute("aria-expanded", "false"); });
    overlay.querySelectorAll(".tag.open").forEach(function (t) {
      t.classList.remove("open"); t.firstChild.setAttribute("aria-expanded", "false");
    });
  }
  cv.addEventListener("pointerdown", function (e) {
    if (tr) return;                                    /* a journey in progress is not interrupted */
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
    if (gy.on) { dx = dx * Math.cos(roll * D2R) + dy * Math.sin(roll * D2R); dy = 0; gy.off -= dx * k; }      /* along the horizon, however the phone is held */
    else { st.yaw -= dx * k; st.pitch += dy * k; }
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
    if (lb) { if (e.key === "Escape") { closeLightbox(); e.preventDefault(); } return; }
    if (big.open) { if (e.key === "Escape") { closeBig(); e.preventDefault(); } return; }   /* the full-screen map owns the keyboard */
    var k = { ArrowLeft: [-5, 0], ArrowRight: [5, 0], ArrowUp: [0, 5], ArrowDown: [0, -5] }[e.key];
    if (isVR() && (e.key === "+" || e.key === "=" || e.key === "-")) { setVrSize(vrs + (e.key === "-" ? -.04 : .04)); return; }
    if (k) { st.yaw += k[0]; st.pitch += k[1]; clampv(); dirty = true; e.preventDefault(); return; }
    if (e.key === "+" || e.key === "=" || e.key === "PageUp") { st.fov -= 5; clampv(); dirty = true; }
    else if (e.key === "-" || e.key === "PageDown") { st.fov += 5; clampv(); dirty = true; }
    else if (e.key === "f" || e.key === "F") toggleFull();
    else if (e.key === "m" || e.key === "M") toggleCards();
    else if ((e.key === "t" || e.key === "T") && anyTags) tgb.click();
    else if (e.key === "Escape" && isVR()) vrOff();
  });

  /* ---------- points, links, tags, map ---------- */
  var overlay = $("marks");
  overlay.addEventListener("click", function (e) {     /* what a finger has pressed is not pressed again by the look */
    var n = e.target.closest(".vgo,.vplay,.ao button,.ab,.ti"); if (n) ag.mute = n;
  }, true);
  function mk(cls, html, yaw, pitch, onclick, title, to) {
    var el = document.createElement("button"); el.type = "button"; el.className = cls; el.innerHTML = html; if (title) el.title = title;
    el.addEventListener("click", function (e) { e.stopPropagation(); onclick(el); });
    overlay.appendChild(el); marks.push({ el: el, yaw: yaw, pitch: pitch, link: true, to: to });
  }
  function mkTag(g) {                                  /* a tag: round icon (button) + text box (plain text or cleaned html) */
    var el = document.createElement("div"); el.className = "tag";
    var ic = g.icon && ICONS[g.icon] ? "<svg viewBox='0 0 24 24'><path fill-rule='evenodd' d='" + ICONS[g.icon] + "'/></svg>" : "";
    var b = document.createElement("button"); b.type = "button"; b.className = "ti"; b.innerHTML = "<i>" + ic + "</i>";
    var plain = String(g.text || ""), label = plain.replace(/\s+/g, " ").trim(), first = plain.trim().split("\n")[0].trim();
    if (label) { b.title = first.length > 40 ? first.slice(0, 39).trim() + "\u2026" : first; b.setAttribute("aria-label", label); }
    b.setAttribute("aria-expanded", "false");
    var tt = document.createElement("div"), tb = document.createElement("div"); tt.className = "tt"; tb.className = "tb";
    if (typeof g.html === "string" && g.html.trim()) tb.appendChild(cleanHtml(g.html)); else { tb.className += " plain"; tb.textContent = plain; }
    if (!tb.textContent.trim()) tt.style.display = "none";
    tt.appendChild(tb); el.appendChild(b); el.appendChild(tt);
    b.addEventListener("click", function (e) {
      e.stopPropagation(); var was = el.classList.contains("open"); closeTags();
      if (!was) { el.classList.add("open"); b.setAttribute("aria-expanded", "true"); dirty = true; }
    });
    tt.addEventListener("click", function (e) {         /* the text is only there once its icon is pressed: a click on it does not close it */
      e.stopPropagation();
      if (e.target.tagName === "IMG") lightbox(e.target);
    });
    overlay.appendChild(el); marks.push({ el: el, yaw: g.yaw, pitch: g.pitch });
  }
  var lb = null;
  function lightbox(img) {                             /* a picture of a tag, large; a click, a tap or Esc puts it back */
    if (lb) return;
    lb = document.createElement("div"); lb.id = "imgov"; lb.setAttribute("role", "dialog"); lb.setAttribute("aria-modal", "true");
    var im = document.createElement("img"); im.src = img.getAttribute("src"); im.alt = img.alt || ""; lb.appendChild(im); document.body.appendChild(lb);
    lb.addEventListener("click", closeLightbox);
    requestAnimationFrame(function () { if (lb) lb.classList.add("on"); });
  }
  function closeLightbox() {
    var o = lb; if (!o) return; lb = null; o.classList.remove("on"); if (o.back) o.back();
    Array.prototype.forEach.call(o.querySelectorAll("video,iframe"), function (m) { if (m.pause) m.pause(); m.parentNode.removeChild(m); });
    setTimeout(function () { if (o.parentNode) o.parentNode.removeChild(o); }, reduced() ? 0 : 260);
  }
  function esc(s) { var d = document.createElement("div"); d.textContent = s; return d.innerHTML; }
  function setActive(id) {
    document.querySelectorAll(".dot,#plist button").forEach(function (d) { d.classList.toggle("on", d.dataset.id === id); });
  }
  function show(id, arrivalYaw, fast, keepMap) {
    if (st.busy) return; st.busy = true;
    var p = byId[id], fade = $("fade"), my = ++reqId, en = entry(p);
    function go() {
      if (!gl) { flat(en.img); finish(); return; }
      $("msg").textContent = L.loading;
      texture(en.img, function (t) {
        if (!t) { $("msg").textContent = L.loadfail; fade.style.opacity = 0; st.busy = false; return; }
        $("msg").textContent = ""; finish();
      });
    }
    function finish() {
      arrive(id, arrivalYaw, keepMap, en);
      fade.style.opacity = 0; setTimeout(function () { st.busy = false; }, fast ? 0 : 250);
    }
    if (fast) go(); else { fade.style.opacity = 1; setTimeout(go, 220); }
  }
  function arrive(id, arrivalYaw, keepMap, en) {           /* the point becomes the current one: view, marks, texts, map, address */
    var p = byId[id];
    if (arrivalYaw === undefined && typeof p.yaw === "number") arrivalYaw = p.yaw;   /* entered on its own (list, map, start): look where the point was saved looking */
    if (st.cur && st.cur !== id) setCard("nav", false);      /* a change of view puts the navigator away */
    en = en || entry(p); st.img = en.img; st.sel = en.sel;
    st.cur = id; if (arrivalYaw !== undefined) { st.yaw = arrivalYaw; st.pitch = 0; if (gy.on && gy.ev) gy.off = arrivalYaw - gyroYaw(); }
    overlay.innerHTML = ""; marks = [];
    (p.links || []).forEach(function (l) {
      var q = byId[l.to]; if (!q) return;
      mk("link", "<svg viewBox='0 0 24 24'><path d='M12 3l9 17-9-5-9 5z'/></svg><span>" + esc(q.name) + "</span>", l.yaw, linkPitch(l), function () { travel(l); }, L.goto + q.name, l.to);
    });
    (p.tags || []).forEach(mkTag);
    (p.actions || []).forEach(mkAct); actState();
    if (isVR()) vrBuild();
    $("pname").textContent = p.name; $("ptext").textContent = p.text || ""; $("vhead").hidden = !p.text;
    document.title = T.title + " · " + p.name;
    var nm = mapFor(p, keepMap); if (nm && nm !== curMap) drawMap(nm);
    setActive(id);
    try { history.replaceState(null, "", "#" + encodeURIComponent(id)); } catch (x) {}
    dirty = true;
    (p.links || []).forEach(function (l) { getSrc(l.to, function () {}); });   /* warm up the neighbours (folder mode) */
  }
  function flat(id) {                                  /* fallback without WebGL: the flat image */
    var f = $("flat"); f.hidden = false; f.innerHTML = ""; $("msg").textContent = L.nogl;
    getSrc(id, function (src) { if (src) { var im = new Image(); im.src = src; im.alt = (byId[id] || byId[st.cur] || {}).name || ""; f.appendChild(im); } });
  }
  /* ---------- the journey: turn to the arrow, then a "tunnel" (zoom blur + vignette) that melts the old panorama into the new one.
     One extra shader pass of 4 taps while it lasts, textures already uploaded, driven by requestAnimationFrame. VR, XR, gyroscope and no-WebGL keep the plain fade. ---------- */
  var tr = null, big = { open: false, closing: false, anim: [], rect: null, opener: null, timer: 0 };
  function ease3(u) { return u < .5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; }
  function sstep(a, b, x) { var k = Math.max(0, Math.min(1, (x - a) / (b - a))); return k * k * (3 - 2 * k); }
  function reduced() { return !!(window.matchMedia && matchMedia("(prefers-reduced-motion: reduce)").matches); }
  function canFx() { return !!(gl && st.cur && !gy.on && !isVR() && !xr.s && !st.busy); }
  function go(id, yaw, keepMap) { if (id !== st.cur && canFx()) fx(id, yaw, false, keepMap); else show(id, yaw, false, keepMap); }
  function fx(id, arrY, link, keepMap) {
    var p = byId[id], en = entry(p), rm = reduced(), now = performance.now();
    if (arrY === undefined && typeof p.yaw === "number") arrY = p.yaw;
    if (arrY === undefined) arrY = st.yaw;
    var dy = (((arrY - st.yaw) % 360) + 540) % 360 - 180, turnMs = 0;
    if (link && !rm && (Math.abs(dy) > 2 || Math.abs(st.pitch) > 2)) turnMs = Math.max(220, Math.min(650, 220 + 4 * Math.abs(dy)));
    var me = tr = { on: false, id: id, img: en.img, en: en, phase: turnMs ? "turn" : "wait", t0: now, dur: turnMs, y0: st.yaw, dy: dy, p0: st.pitch, yaw: arrY, keepMap: keepMap,
                    ready: null, x: 0, b: 0, v: 0, zo: 1, zn: 1, rm: rm };
    st.busy = true; dirty = true;
    texture(en.img, function (t) { me.ready = t ? 1 : 0; });          /* the destination loads while we turn */
  }
  function stepTr(now) {
    var c = tr; dirty = true;
    if (c.phase === "turn") {
      var u = Math.min(1, (now - c.t0) / c.dur), k = ease3(u);
      st.yaw = c.y0 + c.dy * k; st.pitch = c.p0 * (1 - k);
      if (u >= 1) { c.phase = "wait"; c.t0 = now; }
      return;
    }
    if (c.phase === "wait") {
      if (c.ready === null) { if (now - c.t0 > 450) $("msg").textContent = L.loading; return; }
      $("msg").textContent = "";
      if (!c.ready) { tr = null; st.busy = false; $("msg").textContent = L.loadfail; return; }
      touch(st.img); touch(c.img); c.phase = "tun"; c.t0 = now; c.on = true; overlay.classList.add("going");
    }
    var d = c.rm ? 220 : 820, uu = Math.min(1, (now - c.t0) / d);
    if (c.rm) c.x = sstep(0, 1, uu);
    else {
      var bell = Math.pow(Math.sin(Math.PI * uu), 1.4), kn = Math.max(0, (uu - .28) / .72);
      c.x = sstep(.36, .8, uu); c.zo = 1 - .45 * Math.pow(uu, 2.2); c.zn = 1 + .35 * Math.pow(1 - kn, 3); c.b = .16 * bell; c.v = .7 * bell;
    }
    if (uu >= 1) { tr = null; arrive(c.id, c.yaw, c.keepMap, c.en); overlay.classList.remove("going"); st.busy = false; }
  }
  function travel(l) {                                 /* turn towards the link, approach it, arrive looking forward */
    if (st.busy) return;
    if (canFx()) fx(l.to, l.yaw, true); else show(l.to, l.yaw);
  }
  var small = window.matchMedia("(max-width:720px),(max-height:480px)");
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
  function buildMap(box, m, isBig) {                  /* dots (clickable) and compass of a map, in the small box or the full-screen one */
    box.innerHTML = "";
    T.points.forEach(function (p) {
      var xy = posOn(p, m); if (!xy) return;
      var d = document.createElement("button"); d.type = "button"; d.className = "dot"; d.dataset.id = p.id; d.title = p.name; d.setAttribute("aria-label", p.name);
      d.style.left = (xy[0] * 100) + "%"; d.style.top = (xy[1] * 100) + "%";
      var c = colorOf(floorOf(p)); if (c) d.style.setProperty("--dc", c);
      if (isBig) {
        var s = document.createElement("span"); s.textContent = p.name; s.className = xy[0] > .75 ? "r" : xy[0] < .25 ? "l" : ""; d.appendChild(s);
        d.addEventListener("click", function () { pickBig(p); });
      } else d.addEventListener("click", function () { go(p.id, undefined, true); });
      box.appendChild(d);
    });
    if (typeof m.north === "number") {
      var c2 = document.createElement("div"); c2.className = "compass"; c2.textContent = "N"; c2.style.transform = "rotate(" + m.north + "deg)"; box.appendChild(c2);
    }
  }
  function drawMap(m) {
    curMap = m; mp.style.backgroundImage = "";
    getSrc(m.key, function (src) { if (src && curMap === m) mp.style.backgroundImage = "url(" + src + ")"; });
    buildMap(mp, m, false);
    Array.prototype.forEach.call(ftabs.children, function (b) { b.classList.toggle("on", MAPS[+b.dataset.m] === m); });
    if (big.open && !big.closing) renderBig();
    if (st.cur) setActive(st.cur);
  }
  if (MAPS.length) {
    MAPS.forEach(function (m, i) {
      var b = document.createElement("button"); b.type = "button"; b.dataset.m = i; b.textContent = m.name || T.title;
      var c = colorOf(m.floor); if (c) b.style.setProperty("--tc", c);
      b.addEventListener("click", function () { drawMap(m); }); ftabs.appendChild(b);
      var b2 = document.createElement("button"); b2.type = "button"; b2.dataset.m = i; b2.textContent = m.name || T.title; b2.setAttribute("role", "tab");
      if (c) b2.style.setProperty("--tc", c);
      b2.addEventListener("click", function () { drawMap(m); }); $("mtabs").appendChild(b2);
    });
    if (MAPS.length < 2) { ftabs.style.display = "none"; $("mtabs").style.display = "none"; }
    drawMap(MAPS[0]);
  } else { $("mapwrap").style.display = "none"; ftabs.style.display = "none"; }

  /* ---------- the map at full screen: it grows from the small map (transform/opacity only, on the GPU) and shrinks back into it ---------- */
  var dims = {};
  var mapov = $("mapov"), mbig = $("mapbig"), mstage = $("mapstage"), mtabs = $("mtabs"), mwrap = $("mapwrap");
  function mapDims(m, cb) {                            /* aspect of the map picture, so it is shown whole */
    if (dims[m.key]) return cb(dims[m.key]);
    getSrc(m.key, function (src) {
      if (!src) { dims[m.key] = 1.5; return cb(1.5); }
      var im = new Image(); im.onload = function () { dims[m.key] = (im.naturalWidth / im.naturalHeight) || 1.5; cb(dims[m.key]); };
      im.onerror = function () { dims[m.key] = 1.5; cb(1.5); }; im.src = src;
    });
  }
  function fitBig() {
    var cs = getComputedStyle(mstage), aw = mstage.clientWidth - parseFloat(cs.paddingLeft) - parseFloat(cs.paddingRight),
        ah = mstage.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom), asp = dims[curMap.key] || 1.5;
    var w = Math.max(40, Math.min(aw, ah * asp)); mbig.style.width = w + "px"; mbig.style.height = (w / asp) + "px";
    if (!big.anim.length) big.rect = mbig.getBoundingClientRect();
    mtabs.classList.toggle("ovf", mtabs.scrollWidth > mtabs.clientWidth + 2);
  }
  function renderBig() {
    var m = curMap;
    mbig.style.backgroundImage = "";
    getSrc(m.key, function (src) { if (src && curMap === m) mbig.style.backgroundImage = "url(" + src + ")"; });
    buildMap(mbig, m, true);
    Array.prototype.forEach.call(mtabs.children, function (b) {
      var on = MAPS[+b.dataset.m] === m; b.classList.toggle("on", on); b.setAttribute("aria-selected", on);
      if (on && mtabs.scrollWidth > mtabs.clientWidth) mtabs.scrollTo({ left: b.offsetLeft - (mtabs.clientWidth - b.offsetWidth) / 2, behavior: "auto" });
    });
    $("mapttl").textContent = MAPS.length < 2 && m.name && m.name !== "·" ? m.name : "";
    mapDims(m, function () { if (big.open && curMap === m) fitBig(); });
    if (st.cur) setActive(st.cur);
  }
  function srcRect() {                                 /* where the map shrinks to / grows from: the small map, else the bar button */
    var W = window.innerWidth, H = window.innerHeight, els = [mp, $("navbtn")];
    for (var i = 0; i < els.length; i++) {
      var e = els[i]; if (!e || e.offsetParent === null && getComputedStyle(e).position !== "fixed") continue;
      var r = e.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      if (r.width > 8 && r.height > 8 && cx > 0 && cx < W && cy > 0 && cy < H) return r;
    }
    return null;
  }
  function tf(from, to) {
    var sx = from.width / to.width, sy = from.height / to.height;
    if (Math.abs(sx / sy - 1) > .08) sx = sy = Math.min(sx, sy);
    return "translate(" + (from.left + from.width / 2 - to.left - to.width / 2) + "px," + (from.top + from.height / 2 - to.top - to.height / 2) + "px) scale(" + sx + "," + sy + ")";
  }
  function anim(el, kf, dur, ease, delay, fill) {
    if (!el.animate) return null;
    var a = el.animate(kf, { duration: dur, easing: ease, delay: delay || 0, fill: fill || "backwards" }); big.anim.push(a);
    a.onfinish = a.oncancel = function () { var i = big.anim.indexOf(a); if (i >= 0) big.anim.splice(i, 1); if (!big.anim.length && big.open && !big.closing) fitBig(); };
    return a;
  }
  function openBig(opener) {
    if (!MAPS.length || big.open || isVR() || !st.cur) return;
    if (!curMap) drawMap(mapFor(byId[st.cur], false) || MAPS[0]);                 /* the tab that is chosen, even if it is not the view's zone */
    big.open = true; big.closing = false; big.opener = opener || document.activeElement;
    mapov.hidden = false; mapov.classList.add("pre"); mapov.classList.remove("closing");
    renderBig();
    mapDims(curMap, function () {
      if (!big.open) return;
      fitBig(); var to = big.rect, from = srcRect(), rm = reduced(), D = rm ? 160 : 420, E = "cubic-bezier(.2,.8,.2,1)";
      mapov.classList.remove("pre");
      mtabs.scrollLeft = 0; renderBig();
      if (rm) anim(mbig, [{ opacity: 0 }, { opacity: 1 }], D, "ease-out");
      else if (from) anim(mbig, [{ transform: tf(from, to) }, { transform: "none" }], D, E);
      else anim(mbig, [{ transform: "scale(.88)", opacity: 0 }, { transform: "none", opacity: 1 }], D, E);
      anim($("mapbg"), [{ opacity: 0 }, { opacity: 1 }], D, "ease-out");
      if (!rm) anim($("maphead"), [{ opacity: 0, transform: "translateY(-10px)" }, { opacity: 1, transform: "none" }], D - 80, E, 80); else anim($("maphead"), [{ opacity: 0 }, { opacity: 1 }], D, "ease-out");
      if (from && !rm) mwrap.classList.add("lift");
      try { $("mapclose").focus({ preventScroll: true }); } catch (x) {}
    });
  }
  function closeBig() {
    if (!big.open || big.closing) return; big.closing = true; mapov.classList.add("closing");
    var rm = reduced(), D = rm ? 140 : 340, E = "cubic-bezier(.4,0,.2,1)", to = big.rect || mbig.getBoundingClientRect(), from = srcRect(), cur = {};
    [["m", mbig], ["b", $("mapbg")], ["h", $("maphead")]].forEach(function (e) { var s = getComputedStyle(e[1]); cur[e[0]] = { transform: s.transform, opacity: s.opacity }; });
    big.anim.slice().forEach(function (a) { a.onfinish = a.oncancel = null; a.cancel(); }); big.anim = [];
    if (from && !rm) mwrap.classList.add("lift");
    function end() {
      clearTimeout(big.timer); if (!big.closing) return;
      big.open = big.closing = false; mapov.hidden = true; mapov.classList.remove("closing"); mwrap.classList.remove("lift");
      big.anim.forEach(function (a) { a.onfinish = a.oncancel = null; a.cancel(); }); big.anim = []; mbig.innerHTML = "";
      var o = big.opener; big.opener = null; try { if (o && o.focus && o.offsetParent !== null) o.focus({ preventScroll: true }); } catch (x) {}
    }
    var last;
    if (rm) last = anim(mbig, [{ opacity: cur.m.opacity }, { opacity: 0 }], D, "ease-in", 0, "forwards");
    else if (from) last = anim(mbig, [{ transform: cur.m.transform }, { transform: tf(from, to) }], D, E, 0, "forwards");
    else last = anim(mbig, [{ transform: cur.m.transform, opacity: cur.m.opacity }, { transform: "scale(.88)", opacity: 0 }], D, E, 0, "forwards");
    anim($("mapbg"), [{ opacity: cur.b.opacity }, { opacity: 0 }], D, "ease-in", 0, "forwards");
    anim($("maphead"), [{ opacity: cur.h.opacity }, { opacity: 0 }], D * .6, "ease-in", 0, "forwards");
    if (last) last.onfinish = end;
    big.timer = setTimeout(end, D + 150);               /* also if animations are not delivered (hidden tab, old browser) */
  }
  function pickBig(p) {                                /* a point of the big map: it shrinks while the viewer travels there */
    closeBig(); if (p.id !== st.cur) go(p.id, undefined, true);
  }
  $("mapexp").addEventListener("click", function () { openBig(this); });
  $("mapclose").addEventListener("click", closeBig);
  mapov.addEventListener("click", function (e) { if (e.target === mapov || e.target.id === "mapbg" || e.target.id === "mapstage" || e.target.id === "maphead") closeBig(); });
  window.addEventListener("resize", function () { if (big.open && !big.closing && !big.anim.length) fitBig(); });
  var lastFloor = null;
  T.points.forEach(function (p) {
    var fl = floorOf(p), li = document.createElement("li"), b = document.createElement("button");
    if (FL.length && fl !== lastFloor) {
      lastFloor = fl; var h = document.createElement("li"); h.className = "fl";
      var f0 = floorBy(fl), c = colorOf(fl);
      if (c) { var dot = document.createElement("i"); dot.style.background = c; h.appendChild(dot); }
      h.appendChild(document.createTextNode(f0 ? f0.name : "·"));
      h.addEventListener("click", function () {      /* the name of a floor shows its map */
        var m = MAPS.filter(function (x) { return x.floor === fl; })[0]; if (m) drawMap(m);
      });
      $("plist").appendChild(h);
    }
    b.type = "button"; b.dataset.id = p.id; b.textContent = p.name; b.addEventListener("click", function () { go(p.id); });
    li.appendChild(b); $("plist").appendChild(li);
  });
  $("ptitle").textContent = T.title; $("psub").textContent = T.subtitle || ""; $("pinfo").textContent = T.info || "";
  function toggleFull() {
    var el = document.documentElement;
    if (document.fullscreenElement || document.webkitFullscreenElement) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
    else (el.requestFullscreen || el.webkitRequestFullscreen || function () {}).call(el);
  }
  $("full").addEventListener("click", toggleFull);
  if (!(document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen)) $("full").hidden = true;   /* iPhone */
  var anyTags = T.points.some(function (p) { return (p.tags || []).length; }), tgb = $("tagsbtn");
  function setTags(on) {                               /* show/hide all the tags; the choice is remembered in this browser */
    document.body.classList.toggle("notags", !on); tgb.classList.toggle("off", !on); tgb.setAttribute("aria-pressed", String(!on));
    if (!on) closeTags(); try { localStorage.setItem("visita-notags", on ? "" : "1"); } catch (x) {}
  }
  if (anyTags) {
    tgb.hidden = false; tgb.addEventListener("click", function () { setTags(document.body.classList.contains("notags")); });
    var hid = ""; try { hid = localStorage.getItem("visita-notags") || ""; } catch (x) {} if (hid) setTags(false);
  }
  /* the two cards: both open on a large screen; on a phone both folded, and only one at a time */
  function setCard(name, open) {
    var cl = document.body.classList; cl.toggle(name + "-off", !open);
    if (open && small.matches) cl.add((name === "nav" ? "info" : "nav") + "-off");
    setTimeout(function () { dirty = true; }, 50);
  }
  if (small.matches) document.body.classList.add("info-off", "nav-off");
  $("infobtn").addEventListener("click", function () { setCard("info", true); });
  $("navbtn").addEventListener("click", function () { setCard("nav", true); });
  Array.prototype.forEach.call(document.querySelectorAll(".cclose"), function (b) {
    b.addEventListener("click", function () { setCard(b.dataset.card, false); });
  });
  function toggleCards() {
    var cl = document.body.classList, open = cl.contains("info-off") && cl.contains("nav-off");
    setCard("info", open); setCard("nav", open);
  }

  /* ---------- gyroscope and Cardboard ---------- */
  var touchy = ("ontouchstart" in window) || (navigator.maxTouchPoints > 0);
  if (gl && touchy && (window.DeviceOrientationEvent || matchMedia("(pointer:coarse)").matches)) { $("gyro").hidden = false; $("vr").hidden = false; }
  var phone = touchy && matchMedia("(pointer:coarse)").matches && !/OculusBrowser|Quest|Pico|VisionOS/i.test(navigator.userAgent);   /* a phone has Cardboard, a headset has VR: one button, not both */
  function onOri(e) { if (e.alpha === null || e.beta === null) return; gy.ev = e; sensed(e, performance.now()); if (gy.pending) { gy.pending(); gy.pending = null; } }
  function gyroOn(done) {
    function go() {
      window.addEventListener("deviceorientation", onOri);
      gy.pending = function () { gy.off = st.yaw - gyroYaw(); gy.on = true; document.body.classList.add("gyro"); $("gyro").classList.add("act"); dirty = true; if (done) done(true); };
      setTimeout(function () { if (!gy.on) { window.removeEventListener("deviceorientation", onOri); gy.pending = null; $("msg").textContent = L.nogyro; if (done) done(false); } }, 1800);
    }
    var D = window.DeviceOrientationEvent;
    if (D && typeof D.requestPermission === "function") D.requestPermission().then(function (r) { if (r === "granted") go(); else $("msg").textContent = L.gyrodenied; });
    else go();
  }
  function gyroOff() { gy.on = false; document.body.classList.remove("gyro"); autoOff(); window.removeEventListener("deviceorientation", onOri); $("gyro").classList.remove("act"); dirty = true; }
  $("gyro").addEventListener("click", function () { if (gy.on) gyroOff(); else gyroOn(); });
  function vrOn() {
    function enter() {
      document.body.classList.add("vr"); autoOff(); closeTags(); closeLightbox(); vrui.hidden = false; vrBuild(); menuArmed = false; hintUntil = performance.now() + 6000; dirty = true; if (big.open) { big.closing = true; mapov.hidden = true; big.open = big.closing = false; mwrap.classList.remove("lift"); }
      var el = document.documentElement; if (el.requestFullscreen) el.requestFullscreen().catch(function () {});
      try { screen.orientation.lock("landscape").catch(function () {}); } catch (x) {}
      try { navigator.wakeLock.request("screen").catch(function () {}); } catch (x) {}
    }
    if (gy.on) enter(); else gyroOn(function (ok) { if (ok) enter(); });
  }
  function vrOff() { document.body.classList.remove("vr"); vrClear(); vrui.hidden = true; ring(0, ""); aim(""); try { screen.orientation.unlock(); } catch (x) {} dirty = true; }
  $("vr").addEventListener("click", function () { if (isVR()) vrOff(); else vrOn(); });
  document.addEventListener("fullscreenchange", function () { if (!document.fullscreenElement && isVR()) vrOff(); });
  cv.addEventListener("click", function () { if (isVR() && st.cur) vrTap(); });

  /* ---------- WebXR (Quest and similar): the button only appears if a headset is detected ---------- */
  var xr = { s: null, ref: null, layer: null, off: 0 };
  function qrot(q, v) {
    var x = q.x, y = q.y, z = q.z, w = q.w, tx = 2 * (y * v[2] - z * v[1]), ty = 2 * (z * v[0] - x * v[2]), tz = 2 * (x * v[1] - y * v[0]);
    return [v[0] + w * tx + (y * tz - z * ty), v[1] + w * ty + (z * tx - x * tz), v[2] + w * tz + (x * ty - y * tx)];
  }
  function xrToWorld(v) { return [v[0], -v[2], v[1]]; }            /* XR: x right, y up, -z forward  ->  east, north, up */
  function xrFrame(t, frame) {
    if (!xr.s) return; xr.s.requestAnimationFrame(xrFrame);
    var pose = frame.getViewerPose(xr.ref); if (!pose || !st.cur || !st.tex[st.img]) return;
    gl.bindFramebuffer(gl.FRAMEBUFFER, xr.layer.framebuffer); gl.bindTexture(gl.TEXTURE_2D, st.tex[st.img]);
    gl.uniform1i(U.t, 0); gl.uniform1f(U.A, 0); gl.uniform1f(U.K, 0); setLinkUniforms(true);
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
  if (gl && !phone && navigator.xr && navigator.xr.isSessionSupported) navigator.xr.isSessionSupported("immersive-vr").then(function (ok) {
    if (ok) { $("xrbtn").hidden = false; $("xrbtn").addEventListener("click", function () { if (xr.s) xr.s.end(); else xrOn(); }); }
  }).catch(function () {});

  window.TOURTEST = { gyroOn: gyroOn, vrOn: vrOn, vrOff: vrOff, onOri: onOri, gy: gy, show: show, go: go, choose: choose, closeLightbox: closeLightbox, clean: function (h) { var d = document.createElement("div"); d.appendChild(cleanHtml(h)); return d.innerHTML; }, openMap: openBig, closeMap: closeBig, big: big, vr: { size: setVrSize, dot: setVrDot, zoom: setVrZoom, soft: setSoft, tap: vrTap, act: vrAct, state: function () { return { size: vrs, zoomed: +zoomNow().toFixed(2), zoomOn: zm.on, soft: soft.on, dot: vrDot, opts: !!(vrCard && vrCard.settings), menu: !!vrMenu, card: !!vrCard, video: vrVid ? { paused: vrVid.v.paused, t: +vrVid.v.currentTime.toFixed(1) } : null, tags: vrTags.length, target: vrTarget() }; } } };
  var hash = ""; try { hash = decodeURIComponent(location.hash.slice(1)); } catch (x) {}
  var startId = byId[hash] ? hash : (byId[T.start] ? T.start : T.points[0].id);
  show(startId, byId[hash] || !T.start_yaw ? undefined : T.start_yaw, true);
  loop();
})();
