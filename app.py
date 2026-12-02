"""
app.py - a small website that turns uploaded files into PDFs.

Setup (one time):
    py -m pip install flask
Needs convert_to_pdf.py in the SAME folder as this file.

Run:
    py app.py
Then open http://localhost:5000 in your browser.
"""

import os
import tempfile
from io import BytesIO
from pathlib import Path

from flask import Flask, Response, jsonify, request, send_file
from werkzeug.utils import secure_filename

import convert_to_pdf as conv

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 50 * 1024 * 1024  # 50 MB upload limit

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>aylabPDF</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Instrument+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  :root {
    --ink: #0d1815;
    --cream: #f3ead9;
    --apricot: #ff9a52;
    --moss: #3f8a62;
    --glass: rgba(255, 255, 255, 0.075);
    --glass-edge: rgba(255, 255, 255, 0.2);
    --text: #f3ead9;
    --muted: rgba(243, 234, 217, 0.82);
  }
  * { box-sizing: border-box; }
  html, body { height: 100%; margin: 0; }
  body {
    font-family: "Instrument Sans", system-ui, -apple-system, "Segoe UI", sans-serif;
    color: var(--text);
    background: var(--ink);
    display: grid;
    place-items: center;
    padding: 24px;
    overflow-x: hidden;
  }

  /* Colour behind the glass. Without it, blur has nothing to blur. */
  .scene { position: fixed; inset: 0; z-index: -1; overflow: hidden; }
  .blob { position: absolute; border-radius: 50%; filter: blur(70px); opacity: 0.85; }
  .b1 { width: 46vmax; height: 46vmax; left: -12vmax; top: -14vmax;
        background: radial-gradient(circle at 35% 35%, var(--apricot), #c9552b 70%);
        animation: drift1 26s ease-in-out infinite alternate; }
  .b2 { width: 52vmax; height: 52vmax; right: -18vmax; bottom: -22vmax;
        background: radial-gradient(circle at 60% 40%, var(--moss), #14392b 72%);
        animation: drift2 32s ease-in-out infinite alternate; }
  .b3 { width: 24vmax; height: 24vmax; right: 14vmax; top: 6vmax;
        background: radial-gradient(circle, #e8c98f, transparent 70%);
        opacity: 0.5; animation: drift1 38s ease-in-out infinite alternate-reverse; }
  @keyframes drift1 { to { transform: translate(7vmax, 5vmax) scale(1.08); } }
  @keyframes drift2 { to { transform: translate(-6vmax, -4vmax) scale(1.06); } }

  .card {
    width: min(480px, 100%);
    padding: 36px 34px 28px;
    border-radius: 26px;
    background: var(--glass);
    border: 1px solid var(--glass-edge);
    border-top-color: rgba(255, 255, 255, 0.34);
    box-shadow:
      0 30px 60px -20px rgba(0, 0, 0, 0.55),
      inset 0 1px 0 rgba(255, 255, 255, 0.12);
    -webkit-backdrop-filter: blur(26px) saturate(150%);
    backdrop-filter: blur(26px) saturate(150%);
  }
  @supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) {
    .card { background: rgba(20, 36, 31, 0.9); }
  }

  h1 {
    font-family: "Fraunces", Georgia, serif;
    font-weight: 600;
    font-size: 2.3rem;
    line-height: 1.08;
    letter-spacing: -0.015em;
    margin: 0 0 10px;
  }
  .lede { margin: 0 0 26px; color: var(--muted); line-height: 1.5; font-size: 0.98rem; }

  .drop {
    display: block;
    position: relative;
    border: 1.5px dashed rgba(243, 234, 217, 0.34);
    border-radius: 18px;
    padding: 30px 20px;
    text-align: center;
    cursor: pointer;
    background: rgba(255, 255, 255, 0.04);
    transition: background .2s, border-color .2s, transform .2s;
  }
  .drop:hover, .drop.over, .drop:focus-within {
    background: rgba(255, 255, 255, 0.1);
    border-color: var(--apricot);
  }
  .drop.over { transform: scale(1.012); }
  .drop input { position: absolute; inset: 0; opacity: 0; cursor: pointer; width: 100%; height: 100%; }
  .drop svg { width: 30px; height: 30px; margin-bottom: 10px; stroke: var(--apricot); }
  .drop .main { font-weight: 600; font-size: 1.02rem; }
  .drop .sub { color: var(--muted); font-size: 0.86rem; margin-top: 4px; }

  .chosen {
    display: none;
    align-items: center;
    gap: 12px;
    margin-top: 14px;
    padding: 12px 14px;
    border-radius: 14px;
    background: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.12);
  }
  .chosen.show { display: flex; }
  .ext {
    flex: none;
    min-width: 46px;
    text-align: center;
    padding: 6px 8px;
    border-radius: 8px;
    font-size: 0.7rem;
    font-weight: 600;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    color: var(--ink);
    background: var(--cream);
  }
  .meta { min-width: 0; flex: 1; }
  .meta .name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; font-size: 0.93rem; }
  .meta .size { color: var(--muted); font-size: 0.8rem; margin-top: 2px; }
  .clear {
    flex: none; background: none; border: 0; color: var(--muted);
    font-size: 1.3rem; line-height: 1; cursor: pointer; padding: 4px 6px; border-radius: 6px;
  }
  .clear:hover { color: var(--text); }

  button.go {
    width: 100%;
    margin-top: 18px;
    padding: 14px 18px;
    border: 0;
    border-radius: 14px;
    font: inherit;
    font-weight: 600;
    font-size: 1rem;
    color: var(--ink);
    background: var(--cream);
    cursor: pointer;
    display: inline-flex; align-items: center; justify-content: center; gap: 10px;
    transition: transform .15s, background .2s, opacity .2s;
  }
  button.go:hover:not(:disabled) { background: #fff7e8; transform: translateY(-1px); }
  button.go:disabled { opacity: 0.6; cursor: not-allowed; background: rgba(243,234,217,0.55); }
  .spin {
    width: 16px; height: 16px; border-radius: 50%;
    border: 2px solid rgba(13, 24, 21, 0.25); border-top-color: var(--ink);
    animation: rot .7s linear infinite; display: none;
  }
  .busy .spin { display: inline-block; }
  @keyframes rot { to { transform: rotate(360deg); } }

  .status { min-height: 1.3em; margin: 14px 0 0; font-size: 0.9rem; text-align: center; color: var(--muted); }
  .status.ok { color: #9fe0b5; }
  .status.err { color: #ffb4a0; }
  .status.wait { color: var(--cream); }

  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin: -10px 0 22px; padding: 0; list-style: none; }
  .chips li { font-size: 0.7rem; font-weight: 600; letter-spacing: 0.05em; padding: 4px 9px;
              border-radius: 999px; border: 1px solid rgba(243,234,217,0.28); color: var(--text); }
  button.again { display: none; width: 100%; margin-top: 10px; padding: 11px 16px; border-radius: 12px;
                 font: inherit; font-weight: 600; color: var(--text); cursor: pointer;
                 background: transparent; border: 1px solid rgba(243,234,217,0.4); }
  button.again.show { display: block; }
  button.again:hover { background: rgba(255,255,255,0.1); }
  @media (max-width: 600px) { button.go, button.again { padding-top: 16px; padding-bottom: 16px; } }

  .foot { margin: 20px 0 0; padding-top: 16px; border-top: 1px solid rgba(255,255,255,0.1);
          font-size: 0.78rem; color: var(--muted); line-height: 1.5; }

  :focus-visible { outline: 2px solid var(--apricot); outline-offset: 3px; }
  @media (prefers-reduced-motion: reduce) {
    .blob { animation: none; }
    * { transition: none !important; }
  }
  @media (max-width: 420px) { .card { padding: 28px 22px 22px; } h1 { font-size: 2rem; } }
</style>
</head>
<body>
<div class="scene" aria-hidden="true"><div class="blob b1"></div><div class="blob b2"></div><div class="blob b3"></div></div>

<main class="card">
  <h1>Make it a PDF.</h1>
  <p class="lede">Drop in a Word, PowerPoint, Excel, image or text file and get a PDF back.</p>

  <ul class="chips" aria-label="Supported formats">
    <li>DOCX</li><li>PPTX</li><li>XLSX</li><li>ODT</li><li>RTF</li><li>HTML</li><li>TXT</li><li>CSV</li><li>JPG</li><li>PNG</li>
  </ul>

  <form id="form">
    <label class="drop" id="drop">
      <input type="file" id="file" name="file" accept=".doc,.docx,.ppt,.pptx,.xls,.xlsx,.odt,.odp,.ods,.rtf,.html,.htm,.txt,.md,.csv,.jpg,.jpeg,.png,.bmp,.gif,.tiff,.webp">
      <svg viewBox="0 0 24 24" fill="none" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
        <path d="M12 16V4m0 0L7.5 8.5M12 4l4.5 4.5M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/>
      </svg>
      <div class="main">Choose a file or drag it here</div>
      <div class="sub">Up to 50 MB</div>
    </label>

    <div class="chosen" id="chosen">
      <span class="ext" id="ext"></span>
      <div class="meta"><div class="name" id="name"></div><div class="size" id="size"></div></div>
      <button type="button" class="clear" id="clear" aria-label="Remove file">&times;</button>
    </div>

    <button class="go" id="go" type="submit" disabled><span class="spin"></span><span id="label">Convert to PDF</span></button>
    <p class="status" id="status" role="status" aria-live="polite"></p>
    <button type="button" class="again" id="again">Download again</button>
  </form>

  <p class="foot">Not stored, not shared. Your file is deleted from the server as soon as the PDF is ready.</p>
</main>

<script>
(function () {
  var form = document.getElementById("form");
  var drop = document.getElementById("drop");
  var input = document.getElementById("file");
  var chosen = document.getElementById("chosen");
  var go = document.getElementById("go");
  var label = document.getElementById("label");
  var statusEl = document.getElementById("status");
  var again = document.getElementById("again");
  var last = null, timers = [];
  var MAX = 50 * 1024 * 1024;
  var OK = /\.(docx?|pptx?|xlsx?|odt|odp|ods|rtf|html?|txt|md|csv|jpe?g|png|bmp|gif|tiff?|webp)$/i;

  function clearTimers() { timers.forEach(clearTimeout); timers = []; }
  function save(r) {
    var url = URL.createObjectURL(r.blob);
    var a = document.createElement("a");
    a.href = url; a.download = r.name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  again.addEventListener("click", function () { if (last) save(last); });

  function setStatus(text, kind) {
    statusEl.textContent = text || "";
    statusEl.className = "status" + (kind ? " " + kind : "");
  }

  function fmtSize(n) {
    if (n < 1024) return n + " B";
    if (n < 1048576) return (n / 1024).toFixed(0) + " KB";
    return (n / 1048576).toFixed(1) + " MB";
  }

  function refresh() {
    var f = input.files[0];
    setStatus("");
    if (!f) { chosen.classList.remove("show"); go.disabled = true; again.classList.remove("show"); return; }
    again.classList.remove("show"); last = null;
    if (/\.pdf$/i.test(f.name)) { go.disabled = true; setStatus("That file is already a PDF.", "err"); }
    else if (!OK.test(f.name)) { go.disabled = true; setStatus("This file type isn't supported. Try Word, PowerPoint, Excel, an image or a text file.", "err"); }
    else if (f.size > MAX) { go.disabled = true; setStatus("That file is over 50 MB.", "err"); }
    var dot = f.name.lastIndexOf(".");
    document.getElementById("ext").textContent = dot > -1 ? f.name.slice(dot + 1, dot + 6) : "file";
    document.getElementById("name").textContent = f.name;
    document.getElementById("size").textContent = fmtSize(f.size);
    chosen.classList.add("show");
    if (!statusEl.classList.contains("err")) { go.disabled = false; setStatus(""); }
  }

  input.addEventListener("change", refresh);
  document.getElementById("clear").addEventListener("click", function () {
    input.value = ""; refresh(); setStatus("");
  });

  ["dragenter", "dragover"].forEach(function (ev) {
    drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.add("over"); });
  });
  ["dragleave", "drop"].forEach(function (ev) {
    drop.addEventListener(ev, function (e) { e.preventDefault(); drop.classList.remove("over"); });
  });
  drop.addEventListener("drop", function (e) {
    if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; refresh(); }
  });

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    var f = input.files[0];
    if (!f) return;

    var data = new FormData();
    data.append("file", f);
    go.disabled = true; go.classList.add("busy"); label.textContent = "Converting\u2026";
    setStatus(""); again.classList.remove("show");
    timers.push(setTimeout(function () { setStatus("Still working. Office files can take a minute or more.", "wait"); }, 8000));
    timers.push(setTimeout(function () { setStatus("Almost there. If the server was asleep, the first conversion is slower.", "wait"); }, 30000));

    fetch("/convert", { method: "POST", body: data })
      .then(function (res) {
        if (!res.ok) {
          return res.json().catch(function () { return {}; }).then(function (j) {
            throw new Error(j.error || "Something went wrong.");
          });
        }
        var cd = res.headers.get("Content-Disposition") || "";
        var m = /filename\*?=(?:UTF-8'')?"?([^";]+)"?/i.exec(cd);
        var fname = m ? decodeURIComponent(m[1]) : f.name.replace(/\.[^.]+$/, "") + ".pdf";
        return res.blob().then(function (blob) { return { blob: blob, name: fname }; });
      })
      .then(function (r) {
        last = r; save(r);
        again.classList.add("show");
        setStatus("Done. " + r.name + " was saved to your downloads.", "ok");
      })
      .catch(function (err) {
        setStatus(err.message === "Failed to fetch" ? "Couldn't reach the server. Wait a moment and try again." : err.message, "err");
      })
      .finally(function () {
        clearTimers();
        go.classList.remove("busy"); label.textContent = "Convert to PDF"; go.disabled = !input.files[0] || statusEl.classList.contains("err");
      });
  });
})();
</script>
</body>
</html>
"""


def fail(message, code):
    return jsonify(error=message), code


@app.get("/")
def home():
    return Response(PAGE, mimetype="text/html")


@app.post("/convert")
def convert_upload():
    f = request.files.get("file")
    if not f or not f.filename:
        return fail("Please choose a file first.", 400)

    name = secure_filename(f.filename)
    if not name:
        return fail("That file name isn't valid. Try renaming the file.", 400)

    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / name
        f.save(src)
        try:
            result = conv.convert(src)
        except Exception as e:
            return fail(f"Conversion failed: {e}", 500)

        pdf = src.with_suffix(".pdf")
        if not pdf.exists():
            return fail(f"Can't convert this file type ({result}).", 400)

        data = pdf.read_bytes()  # read before the temp folder is deleted

    return send_file(BytesIO(data), mimetype="application/pdf",
                     as_attachment=True, download_name=pdf.name)


@app.errorhandler(413)
def too_big(_):
    return fail("That file is over 50 MB.", 413)


if __name__ == "__main__":
    app.run(host=os.environ.get("HOST", "127.0.0.1"),
            port=int(os.environ.get("PORT", 5000)), debug=False)
