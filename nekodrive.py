#!/usr/bin/env python3
"""NekoDrive — a password-protected, LAN-only personal file locker.

Requires Flask. See the startup instructions printed when Flask is missing.
The storage directory defaults to ~/NekoDrive.

Deleting something in the web UI never erases it outright: the item (or the
whole folder tree) is first copied into ~/deleted_neko on the host, and only
then removed from the vault.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import os
import secrets
import shutil
import socket
import sys
import unicodedata
from datetime import datetime
from functools import wraps
from pathlib import Path
from typing import Any
from urllib.parse import quote

try:
    from flask import (
        Flask,
        abort,
        flash,
        get_flashed_messages,
        jsonify,
        redirect,
        render_template_string,
        request,
        send_file,
        session,
        url_for,
    )
except ImportError:
    print(
        "NekoDrive needs Flask. On Debian/Ubuntu, run these commands from the folder\n"
        "where nekodrive.py is saved:\n\n"
        "  sudo apt install python3-venv\n"
        "  python3 -m venv .venv\n"
        "  .venv/bin/pip install Flask\n"
        "  .venv/bin/python nekodrive.py\n"
    )
    raise SystemExit(1)

APP_NAME = "NekoDrive 98"
APP_DIR = Path.home() / ".config" / "nekodrive"
AUTH_FILE = APP_DIR / "auth.json"
SECRET_FILE = APP_DIR / "secret.key"
DELETED_DIR = Path.home() / "deleted_neko"

UPLOADS_DIR = APP_DIR / "uploads"
CHUNK_SIZE = 8 * 1024 * 1024  # 8 MB per chunk

BASE_CSS = r"""
:root{color-scheme:dark;--bg:#080b19;--panel:#11172b;--panel2:#151d35;--line:#303b61;--cyan:#7beeff;--pink:#ff79c6;--violet:#a78bfa;--muted:#929dbd;--text:#e8edff;--green:#8dffbd;--yellow:#ffdf8c;--danger:#ff7892}
*{box-sizing:border-box}html{min-height:100%;background:var(--bg)}body{margin:0;color:var(--text);font:14px/1.5 "Trebuchet MS",Verdana,sans-serif;background:radial-gradient(ellipse at 15% 0%,#17234b 0,transparent 42%),radial-gradient(ellipse at 90% 20%,#29153d 0,transparent 38%),var(--bg);min-height:100vh}
body:before{content:"";position:fixed;inset:0;pointer-events:none;opacity:.15;background-image:linear-gradient(#7beeff14 1px,transparent 1px),linear-gradient(90deg,#7beeff14 1px,transparent 1px);background-size:28px 28px;mask-image:linear-gradient(to bottom,black,transparent 85%)}
a{color:var(--cyan);text-decoration:none}a:hover{color:#fff;text-shadow:0 0 10px var(--cyan)}button,.button{font:inherit;border:1px solid var(--cyan);background:#132a40;color:var(--cyan);padding:9px 13px;border-radius:4px;cursor:pointer;box-shadow:inset 0 0 14px #55dfff12,0 0 12px #55dfff0b;display:inline-flex;align-items:center;justify-content:center;gap:7px}button:hover,.button:hover{background:#1b4055;color:#fff;box-shadow:0 0 14px #55dfff33}button.pink,.button.pink{border-color:var(--pink);color:#ffb7df;background:#381a39}button.danger{border-color:#a94c68;color:#ff9db0;background:#351a2b}button:disabled{opacity:.5;cursor:wait}
.shell{max-width:1180px;margin:0 auto;padding:22px 20px 50px;position:relative}.topbar{display:flex;align-items:center;justify-content:space-between;gap:18px;border:1px solid var(--line);background:#0c1224eF;padding:12px 16px;box-shadow:0 8px 30px #0005}.brand{display:flex;align-items:center;gap:12px}.brandmark{width:38px;height:38px;display:grid;place-items:center;border:1px solid var(--pink);color:var(--pink);font-size:22px;background:#301b3a;box-shadow:0 0 16px #ff79c633}.brandname{font-weight:900;letter-spacing:2px;font-size:17px}.brandname small{display:block;color:var(--muted);font-size:9px;letter-spacing:3px;font-weight:400}.topright{display:flex;align-items:center;gap:12px;color:var(--muted);font:11px monospace;text-align:right}.online{color:var(--green)}.led{display:inline-block;width:7px;height:7px;background:var(--green);border-radius:50%;box-shadow:0 0 9px var(--green);margin-right:5px}
.hero{display:flex;align-items:center;justify-content:space-between;gap:22px;margin:22px 0 18px;padding:18px 22px;border:1px solid #544b83;background:linear-gradient(110deg,#161e3aee,#251633e8);position:relative;overflow:hidden}.hero:after{content:"NETWORK STORAGE // EST. 1999";position:absolute;right:18px;bottom:7px;color:#ffffff19;font:10px monospace;letter-spacing:3px}.eyebrow{color:var(--pink);font:11px monospace;letter-spacing:2px}.hero h1{font-size:clamp(23px,4vw,34px);line-height:1.1;margin:6px 0;color:#fff;letter-spacing:1px}.hero p{margin:0;color:#aeb9dc;max-width:560px}.hero .accent{color:var(--cyan)}.mascot{width:116px;min-width:116px;height:116px;filter:drop-shadow(0 0 13px #ff79c644)}
.layout{display:grid;grid-template-columns:235px minmax(0,1fr);gap:16px}.panel{border:1px solid var(--line);background:linear-gradient(145deg,#121a30f5,#0e1427f5);box-shadow:0 12px 30px #0003}.side{padding:16px;height:max-content}.section-label{color:var(--muted);font:10px monospace;letter-spacing:2px;margin:0 0 10px}.side-nav{display:grid;gap:7px;margin-bottom:20px}.side-nav a{padding:9px 10px;border:1px solid transparent;color:#c8d2f1}.side-nav a:hover,.side-nav a.active{border-color:#415b82;background:#142944;color:var(--cyan)}.side-stat{border-top:1px dashed var(--line);padding-top:14px;margin-top:14px;color:var(--muted);font-size:12px}.side-stat strong{display:block;color:var(--text);font-size:13px;font-weight:500;overflow-wrap:anywhere}.side-note{font:10px/1.6 monospace;color:#8190b5;margin-top:15px}.content{min-width:0}.toolbar{padding:13px 15px;display:flex;align-items:center;justify-content:space-between;gap:12px;border-bottom:1px solid var(--line);flex-wrap:wrap}.crumbs{display:flex;gap:7px;align-items:center;flex-wrap:wrap;font:12px monospace}.crumbs span{color:#657294}.actions{display:flex;gap:8px;flex-wrap:wrap}.uploadbox{margin:14px;padding:15px;border:1px dashed #526b91;background:#111c32}.uploadtop{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}.uploadtitle{font-weight:bold;color:var(--cyan)}.uploadhint{color:var(--muted);font-size:11px}.filepick{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:12px}.filepick input{max-width:100%;font-size:12px;color:var(--muted)}input[type=text],input[type=password]{width:100%;background:#080e20;border:1px solid #3a4a70;color:#fff;padding:11px 12px;border-radius:3px;outline:none}input:focus{border-color:var(--cyan);box-shadow:0 0 0 2px #7beeff18}.progress{height:5px;background:#26314d;margin-top:12px;display:none}.progress>div{height:100%;width:0;background:linear-gradient(90deg,var(--violet),var(--cyan));box-shadow:0 0 12px var(--cyan);transition:width .15s}.status{color:var(--muted);font:11px monospace;margin-top:7px;min-height:16px}.tablewrap{padding:0 14px 14px;overflow-x:auto}.filetable{width:100%;border-collapse:collapse;min-width:480px}.filetable th{text-align:left;color:#8795b9;font:10px monospace;letter-spacing:1.5px;padding:12px 9px;border-bottom:1px solid var(--line)}.filetable td{padding:12px 9px;border-bottom:1px solid #27314d;font-size:13px}.filetable tr:hover td{background:#1a2641a8}.filecell{display:flex;align-items:center;gap:10px;min-width:170px}.fileicon{width:30px;height:30px;display:grid;place-items:center;background:#202a49;border:1px solid #3b4b75;border-radius:3px;font-size:16px}.filename{font-weight:600;overflow-wrap:anywhere}.subname{font:10px monospace;color:var(--muted)}.muted{color:var(--muted)}.rowactions{display:flex;justify-content:flex-end;gap:6px}.mini{padding:5px 8px;font-size:11px}.empty{padding:42px 15px;text-align:center;color:var(--muted)}.empty .big{font-size:34px;margin-bottom:8px}.notice{margin:12px 14px 0;padding:9px 12px;border:1px solid #496a68;background:#102b2c;color:#a8ffde;font-size:12px}.notice.error{border-color:#764356;background:#301b2b;color:#ffafc1}.footer{text-align:center;color:#667293;font:10px monospace;letter-spacing:1px;padding:20px 0}.loginbox{max-width:470px;margin:8vh auto 0;padding:25px}.loginbox h1{margin:3px 0 5px}.loginbox p{color:var(--muted)}.loginform{display:grid;gap:10px;margin-top:22px}.loginmascot{display:flex;align-items:center;gap:18px}.loginmascot .mascot{width:90px;height:90px;min-width:90px}.flash{padding:9px 12px;margin-top:12px;border:1px solid #78445c;background:#311b2e;color:#ffb4d0;font-size:12px}.modalhint{color:var(--muted);font-size:11px}
@media(max-width:760px){.shell{padding:12px 10px 30px}.layout{grid-template-columns:1fr}.side{display:none}.hero{padding:15px}.mascot{width:82px;min-width:82px;height:82px}.topright .iplabel{display:none}.toolbar{align-items:flex-start}.filetable th:nth-child(3),.filetable td:nth-child(3){display:none}}
"""

MASCOT = r'''<svg class="mascot" viewBox="0 0 120 120" role="img" aria-label="Pixel-inspired anime cat-girl mascot">
<defs><linearGradient id="hair" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#ff9bdb"/><stop offset="1" stop-color="#9c75ff"/></linearGradient><linearGradient id="shirt" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#75eaff"/><stop offset="1" stop-color="#6474dc"/></linearGradient></defs>
<path d="M19 34 11 8 39 22 51 10 64 23 91 7 88 37" fill="#262c59" stroke="#ff9bdb" stroke-width="3"/>
<path d="M28 39 Q24 17 57 16 Q94 16 94 52 L91 85 Q79 104 57 101 Q32 100 23 79Z" fill="url(#hair)" stroke="#ffc4eb" stroke-width="2"/>
<path d="M34 45 Q37 27 59 28 Q82 28 88 48 L83 72 Q75 83 58 83 Q40 81 33 68Z" fill="#ffe0dc"/>
<path d="M32 48 Q29 23 55 19 Q77 16 91 37 L86 52 Q76 37 61 38 Q45 38 32 57Z" fill="#b77cf5"/>
<path d="M37 62 Q46 54 54 63 M64 63 Q73 54 81 62" fill="none" stroke="#392c66" stroke-width="3" stroke-linecap="round"/><circle cx="47" cy="63" r="3" fill="#7beeff"/><circle cx="72" cy="63" r="3" fill="#7beeff"/>
<path d="M55 73 Q60 78 65 73" fill="none" stroke="#d45d9e" stroke-width="2" stroke-linecap="round"/><path d="M29 54 Q17 72 25 103 L41 94 42 78 M85 52 Q103 73 94 102 L77 93 77 77" fill="#9b73ed" stroke="#ffc0e7" stroke-width="2"/>
<path d="M34 93 Q59 81 84 94 L97 120 20 120Z" fill="url(#shirt)" stroke="#91edff" stroke-width="2"/><path d="m48 92 12 13 12-13" fill="none" stroke="#fff" stroke-width="2"/><path d="M13 111h94" stroke="#ff79c6" stroke-width="2"/>
<path d="M14 17h16 M90 14h14 M8 94h12 M99 88h13" stroke="#7beeff" stroke-width="2"/><path d="m100 28 3 6 6 3-6 3-3 6-3-6-6-3 6-3Z" fill="#7beeff"/>
</svg>'''

BASE_TEMPLATE = r'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#080b19"><title>{{ title }} · NekoDrive 98</title><style>{{ css|safe }}</style></head>
<body><div class="shell">
<header class="topbar"><div class="brand"><div class="brandmark">猫</div><div class="brandname">NEKODRIVE <small>PERSONAL LAN STORAGE // v1.0</small></div></div><div class="topright"><span><i class="led"></i><span class="online">SYSTEM ONLINE</span></span><span class="iplabel">LOCAL NETWORK · {{ ip }}</span>{% if logged_in %}<form method="post" action="{{ url_for('logout') }}"><input type="hidden" name="csrf" value="{{ csrf }}"><button class="mini" type="submit">LOG OUT ↗</button></form>{% endif %}</div></header>
{% if hero %}<section class="hero"><div><div class="eyebrow">✦ YOUR FILES. YOUR MACHINE. YOUR RULES. ✦</div><h1>Welcome to <span class="accent">NekoDrive</span></h1><p>A tiny private cloud living inside this laptop. Upload, sort, and collect your digital universe.</p></div>{{ mascot|safe }}</section>{% endif %}
{% for message in messages %}<div class="notice">{{ message }}</div>{% endfor %}{% for message in errors %}<div class="notice error">{{ message }}</div>{% endfor %}
{{ body|safe }}<footer class="footer">NEKODRIVE 98 // LOCAL FIRST // NO THIRD-PARTY CLOUD // MADE OF PIXELS & CAFFEINE</footer></div></body></html>'''

INDEX_BODY = r'''
<div class="layout"><aside class="panel side"><p class="section-label">NAVIGATION // 01</p><nav class="side-nav"><a class="active" href="{{ url_for('index') }}">▣ &nbsp; My Drive</a><a href="{{ url_for('index', path='') }}">⌂ &nbsp; Root directory</a></nav><p class="section-label">LOCAL VAULT // 02</p><div class="side-stat">STORAGE FOLDER<strong>{{ storage_display }}</strong></div><div class="side-stat">RECYCLE BIN<strong>{{ deleted_display }}</strong></div><div class="side-stat">DISK SPACE AVAILABLE<strong>{{ free_space }}</strong></div><div class="side-stat">CURRENT DIRECTORY<strong>{{ current_display }}</strong></div><div class="side-note">[ STATUS: ALL SYSTEMS NOMINAL ]<br>[ ACCESS: PRIVATE LAN ]<br>[ ENCRYPTION: PASSWORD GATE ]<br>[ DELETES: BACKED UP FIRST ]</div></aside>
<main class="panel content"><div class="toolbar"><div><div class="section-label" style="margin-bottom:5px">FILE EXPLORER // 03</div><div class="crumbs"><a href="{{ url_for('index') }}">⌂ ROOT</a>{% for crumb in crumbs %}<span>/</span><a href="{{ url_for('index', path=crumb['rel']) }}">{{ crumb['name'] }}</a>{% endfor %}</div></div><div class="actions"><button class="pink" type="button" onclick="document.getElementById('folderName').focus()">＋ NEW FOLDER</button></div></div>
<form class="uploadbox" id="uploadForm" method="post" enctype="multipart/form-data"><input type="hidden" name="csrf" value="{{ csrf }}"><input type="hidden" name="path" value="{{ current_path }}"><div class="uploadtop"><span class="uploadtitle">⇧ INCOMING TRANSMISSION</span><span class="uploadhint">Destination: /{{ current_display }}</span></div><div class="filepick"><input type="file" name="files" id="fileInput" multiple required><button type="submit" id="uploadButton">UPLOAD FILES</button></div><div class="progress" id="progress"><div id="progressBar"></div></div><div class="status" id="uploadStatus">Select one or more files to send them to this folder.</div></form>
<div style="padding:0 14px 12px"><form method="post" action="{{ url_for('mkdir') }}" style="display:flex;gap:8px;align-items:center;max-width:520px"><input type="hidden" name="csrf" value="{{ csrf }}"><input type="hidden" name="path" value="{{ current_path }}"><input id="folderName" type="text" name="folder" placeholder="new-folder-name" maxlength="80" required aria-label="New folder name"><button class="pink" type="submit">CREATE</button></form></div>
<div class="tablewrap"><table class="filetable"><thead><tr><th>NAME</th><th>SIZE</th><th>MODIFIED</th><th style="text-align:right">ACTIONS</th></tr></thead><tbody>
{% if parent_path is not none %}<tr><td colspan="4"><a href="{{ url_for('index', path=parent_path) }}">↰ &nbsp; .. (parent directory)</a></td></tr>{% endif %}
{% for item in items %}<tr><td><div class="filecell"><div class="fileicon">{{ '📁' if item.is_dir else '▤' }}</div><div><div class="filename">{% if item.is_dir %}<a href="{{ url_for('index', path=item.rel) }}">{{ item.name }}</a>{% else %}{{ item.name }}{% endif %}</div><div class="subname">{{ 'DIRECTORY' if item.is_dir else 'FILE' }}</div></div></div></td><td class="muted">{{ item.size }}</td><td class="muted">{{ item.modified }}</td><td><div class="rowactions">{% if not item.is_dir %}<a class="button mini" href="{{ url_for('download', path=item.rel) }}">↓ GET</a>{% endif %}<form method="post" action="{{ url_for('delete') }}" onsubmit="return confirm('Move this {% if item.is_dir %}folder, including everything inside it,{% else %}file{% endif %} to deleted_neko?')"><input type="hidden" name="csrf" value="{{ csrf }}"><input type="hidden" name="path" value="{{ item.rel }}"><button class="danger mini" type="submit">× DEL</button></form></div></td></tr>{% endfor %}
{% if not items %}<tr><td colspan="4"><div class="empty"><div class="big">✧</div>This directory is empty.<br><span class="subname">UPLOAD SOMETHING OR CREATE A NEW FOLDER TO BEGIN.</span></div></td></tr>{% endif %}
</tbody></table></div></main></div>
<script>
const CHUNK_SIZE = 8 * 1024 * 1024;
const MAX_RETRIES = 6;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

function uploadChunkXHR(fd, onChunkProgress) {
    return new Promise((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open('POST', '/upload/chunk');
        xhr.timeout = 600000; // 10 minutes per chunk
        xhr.upload.onprogress = (e) => {
            if (e.lengthComputable && onChunkProgress) onChunkProgress(e.loaded, e.total);
        };
        xhr.onload = () => {
            let data = {};
            try { data = JSON.parse(xhr.responseText); }
            catch {
                reject(new Error(xhr.status === 200
                    ? 'Session may have expired — reload and try again.'
                    : 'HTTP ' + xhr.status));
                return;
            }
            if (xhr.status >= 200 && xhr.status < 300 && data.ok) resolve(data);
            else reject(new Error(data.error || ('HTTP ' + xhr.status)));
        };
        xhr.onerror = () => reject(new Error('Network error'));
        xhr.ontimeout = () => reject(new Error('Chunk timed out'));
        xhr.send(fd);
    });
}

async function postJson(url, fd) {
    let attempt = 0;
    while (true) {
        attempt++;
        try {
            const r = await fetch(url, { method: 'POST', body: fd });
            const text = await r.text();
            let data = {};
            try { data = JSON.parse(text); }
            catch { throw Object.assign(new Error('Unexpected response — you may have been logged out.'), { noRetry: true }); }
            if (r.ok && data.ok) return data;
            const err = new Error(data.error || ('HTTP ' + r.status));
            if (r.status >= 400 && r.status < 500 && r.status !== 408 && r.status !== 429) {
                err.noRetry = true;
            }
            throw err;
        } catch (e) {
            if (e.noRetry || attempt >= MAX_RETRIES) throw e;
            await sleep(Math.min(2000 * attempt, 15000));
        }
    }
}

async function uploadOneFile(file, path, csrf, onProgress) {
    const initFd = new FormData();
    initFd.append('csrf', csrf);
    initFd.append('path', path);
    initFd.append('filename', file.name);
    initFd.append('size', String(file.size));
    const init = await postJson('/upload/init', initFd);
    const { upload_id, received, total_chunks, chunk_size } = init;
    const have = new Set(received);

    const chunkLen = (i) => Math.min((i + 1) * chunk_size, file.size) - i * chunk_size;
    let uploadedBytes = 0;
    for (const i of have) uploadedBytes += chunkLen(i);
    onProgress(uploadedBytes, have.size ? 'resuming' : 'starting');

    for (let i = 0; i < total_chunks; i++) {
        if (have.has(i)) continue;
        const start = i * chunk_size;
        const end = Math.min(start + chunk_size, file.size);
        const blob = file.slice(start, end);
        const baseBytes = uploadedBytes;
        let attempt = 0;
        while (true) {
            attempt++;
            try {
                const fd = new FormData();
                fd.append('csrf', csrf);
                fd.append('upload_id', upload_id);
                fd.append('index', String(i));
                fd.append('chunk', blob, 'chunk');
                await uploadChunkXHR(fd, (loaded) => {
                    onProgress(baseBytes + loaded, 'chunk ' + (i + 1) + '/' + total_chunks);
                });
                break;
            } catch (e) {
                if (attempt >= MAX_RETRIES) {
                    throw new Error('Chunk ' + (i + 1) + '/' + total_chunks + ' failed: ' + e.message);
                }
                await sleep(Math.min(2000 * attempt, 15000));
            }
        }
        uploadedBytes += (end - start);
        onProgress(uploadedBytes, 'chunk ' + (i + 1) + '/' + total_chunks);
    }

    const completeFd = new FormData();
    completeFd.append('csrf', csrf);
    completeFd.append('upload_id', upload_id);
    const done = await postJson('/upload/complete', completeFd);
    onProgress(file.size, 'done');
    return done;
}

const uploadForm = document.getElementById('uploadForm');
uploadForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    const input = document.getElementById('fileInput');
    if (!input.files.length) return;
    const files = Array.from(input.files);
    const button = document.getElementById('uploadButton');
    const status = document.getElementById('uploadStatus');
    const bar = document.getElementById('progressBar');
    const progress = document.getElementById('progress');

    button.disabled = true;
    progress.style.display = 'block';
    bar.style.width = '0%';

    const csrf = uploadForm.querySelector('input[name=csrf]').value;
    const path = uploadForm.querySelector('input[name=path]').value;
    const totalBytes = files.reduce((a, f) => a + f.size, 0) || 1;
    const bytesBefore = (idx) => files.slice(0, idx).reduce((a, f) => a + f.size, 0);

    try {
        for (let i = 0; i < files.length; i++) {
            const file = files[i];
            status.textContent = file.name + ' (' + (i + 1) + '/' + files.length + ') — preparing...';
            const before = bytesBefore(i);
            await uploadOneFile(file, path, csrf, (fileBytes, phase) => {
                const overall = (before + fileBytes) / totalBytes;
                bar.style.width = Math.round(overall * 100) + '%';
                status.textContent = file.name + ' — ' + phase + ' — ' + Math.round(overall * 100) + '%';
            });
        }
        status.textContent = 'Upload complete (' + files.length + ' file(s)).';
        setTimeout(() => location.reload(), 700);
    } catch (err) {
        status.textContent = 'Upload failed: ' + err.message +
            ' — click UPLOAD FILES again with the same file selected to resume.';
        button.disabled = false;
    }
});
</script>'''

LOGIN_BODY = r'''
<div class="panel loginbox"><div class="loginmascot">{{ mascot|safe }}<div><div class="eyebrow">UNAUTHORIZED ACCESS? NOPE.</div><h1>Welcome back.</h1><div class="modalhint">AUTHENTICATION REQUIRED // PRIVATE NODE</div></div></div><p>This little server is only for your local network. Enter your NekoDrive password to open the vault.</p><form class="loginform" method="post" action="{{ url_for('login') }}"><input type="hidden" name="csrf" value="{{ csrf }}"><label for="password" class="section-label">ACCESS KEY</label><input id="password" type="password" name="password" placeholder="enter your password" autocomplete="current-password" required autofocus><button type="submit">CONNECT TO NEKODRIVE ↗</button></form><p class="modalhint">If this is your first launch, the password was created in the laptop's terminal.</p></div>
'''


def human_size(size: int) -> str:
    units = ("B", "KB", "MB", "GB", "TB")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} TB"


def local_ip() -> str:
    """Find the source IP selected for the default route, without sending data."""
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("192.0.2.1", 80))  # TEST-NET address; UDP connect sends no packet.
        value = sock.getsockname()[0]
        return value if not value.startswith("127.") else "127.0.0.1"
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


def create_or_load_auth(reset: bool = False) -> tuple[str, str]:
    APP_DIR.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(APP_DIR, 0o700)
    except OSError:
        pass
    if reset and AUTH_FILE.exists():
        AUTH_FILE.unlink()
    if AUTH_FILE.exists():
        data = json.loads(AUTH_FILE.read_text(encoding="utf-8"))
        salt, stored_hash = data["salt"], data["hash"]
    else:
        print("\n=== First-time NekoDrive setup ===")
        print("Create a password for devices on your local network (4+ characters recommended).")
        if not sys.stdin.isatty():
            raise SystemExit("No terminal available for first-time password setup. Run this script interactively.")
        import getpass
        while True:
            password = getpass.getpass("New NekoDrive password: ")
            confirm = getpass.getpass("Repeat password: ")
            if len(password) < 4:
                print("Please use at least 4 characters.")
            elif password != confirm:
                print("Those passwords did not match. Try again.")
            else:
                break
        salt_bytes = secrets.token_bytes(16)
        digest = hashlib.scrypt(password.encode("utf-8"), salt=salt_bytes, n=2**14, r=8, p=1)
        salt, stored_hash = salt_bytes.hex(), digest.hex()
        AUTH_FILE.write_text(json.dumps({"salt": salt, "hash": stored_hash}), encoding="utf-8")
        try:
            os.chmod(AUTH_FILE, 0o600)
        except OSError:
            pass
        print("Password saved in ~/.config/nekodrive/auth.json (hashed, not stored in plain text).\n")
    if SECRET_FILE.exists():
        secret = SECRET_FILE.read_text(encoding="ascii").strip()
    else:
        secret = secrets.token_urlsafe(48)
        SECRET_FILE.write_text(secret, encoding="ascii")
        try:
            os.chmod(SECRET_FILE, 0o600)
        except OSError:
            pass
    return secret, f"{salt}:{stored_hash}"


def check_password(candidate: str, stored: str) -> bool:
    try:
        salt_hex, hash_hex = stored.split(":", 1)
        digest = hashlib.scrypt(candidate.encode("utf-8"), salt=bytes.fromhex(salt_hex), n=2**14, r=8, p=1)
        return hmac.compare_digest(digest.hex(), hash_hex)
    except (ValueError, TypeError):
        return False


def clean_relpath(raw: str | None) -> str:
    raw = (raw or "").replace("\\", "/")
    if "\x00" in raw or raw.startswith("/"):
        raise ValueError("Invalid path.")
    pieces = [part for part in raw.split("/") if part not in ("",)]
    if any(part in (".", "..") for part in pieces):
        raise ValueError("Invalid path.")
    return "/".join(pieces)


def safe_path(root: Path, rel: str | None = "") -> Path:
    rel = clean_relpath(rel)
    candidate = root.joinpath(*rel.split("/")) if rel else root
    # Refuse symlinks at every level, even links that point back inside the vault.
    cursor = root
    for part in rel.split("/") if rel else []:
        cursor = cursor / part
        if cursor.is_symlink():
            raise ValueError("Symbolic links are not supported in the vault.")
    resolved = candidate.resolve(strict=False)
    if resolved != root and root not in resolved.parents:
        raise ValueError("That path is outside the storage folder.")
    return resolved


def safe_new_name(raw: str) -> str:
    name = unicodedata.normalize("NFC", raw).strip()
    if not name or name in (".", ".."):
        raise ValueError("Enter a folder name.")
    if len(name) > 80 or any(ord(ch) < 32 or ch in '/\\\0' for ch in name):
        raise ValueError("Folder names must be 1–80 characters and cannot contain slashes.")
    if name.endswith((".", " ")):
        raise ValueError("A folder name cannot end with a dot or space.")
    return name


def safe_upload_name(raw: str) -> str:
    name = unicodedata.normalize("NFC", (raw or "").replace("\\", "/").rsplit("/", 1)[-1]).strip()
    name = "".join(ch for ch in name if ord(ch) >= 32 and ch not in ("/", "\\", "\x7f"))
    if name in ("", ".", ".."):
        return "uploaded-file"
    return name[:240]


def nonconflicting_path(folder: Path, name: str) -> Path:
    target = folder / name
    if not target.exists():
        return target
    stem, suffix = os.path.splitext(name)
    counter = 1
    while True:
        candidate = folder / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def upload_id_for(rel_path: str, filename: str, size: int) -> str:
    """Deterministic id so a re-selected file resumes from existing chunks."""
    key = f"{rel_path}\x00{filename}\x00{size}".encode("utf-8")
    return hashlib.sha256(key).hexdigest()[:32]


def cleanup_stale_uploads(max_age_hours: int = 48) -> None:
    """Remove abandoned partial uploads older than max_age_hours."""
    if not UPLOADS_DIR.is_dir():
        return
    cutoff = datetime.now().timestamp() - max_age_hours * 3600
    for entry in UPLOADS_DIR.iterdir():
        try:
            if entry.is_dir() and entry.stat().st_mtime < cutoff:
                shutil.rmtree(entry, ignore_errors=True)
        except OSError:
            pass


def copy_to_recycle(target: Path, recycle_dir: Path) -> Path:
    """Copy a file or folder into the recycle folder, never overwriting anything.

    Returns the path of the copy. Raises OSError/ValueError on failure; the
    caller must only remove the original after this returns successfully.
    """
    recycle_dir.mkdir(parents=True, exist_ok=True)
    dest = nonconflicting_path(recycle_dir, target.name)
    resolved_target = target.resolve()
    # Refuse to copy a directory into itself (happens if the vault overlaps
    # the recycle folder and someone deletes deleted_neko itself).
    if resolved_target == dest.resolve() or resolved_target in dest.resolve().parents:
        raise ValueError("That item contains the deleted_neko folder; refusing to copy it into itself.")
    if target.is_dir():
        try:
            shutil.copytree(target, dest, symlinks=True, copy_function=shutil.copy2)
        except OSError:
            shutil.rmtree(dest, ignore_errors=True)
            raise
    else:
        shutil.copy2(target, dest)
    return dest


def make_app(root: Path, secret_key: str, stored_password: str, shown_ip: str, deleted_dir: Path) -> Flask:
    app = Flask(__name__)
    app.secret_key = secret_key
    app.config.update(
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=False,  # LAN HTTP; do not expose this server to the public internet.
        PERMANENT_SESSION_LIFETIME=__import__("datetime").timedelta(hours=12),
        MAX_CONTENT_LENGTH=None,
    )
    root.mkdir(parents=True, exist_ok=True)

    def csrf_token() -> str:
        if "csrf" not in session:
            session["csrf"] = secrets.token_urlsafe(24)
        return session["csrf"]

    def require_csrf() -> None:
        sent = request.form.get("csrf", "")
        if not sent or not hmac.compare_digest(sent, session.get("csrf", "")):
            abort(400, "Invalid form token. Reload the page and try again.")

    def login_required(func):
        @wraps(func)
        def wrapped(*args, **kwargs):
            if not session.get("logged_in"):
                return redirect(url_for("login", next=request.path))
            return func(*args, **kwargs)
        return wrapped

    def render_page(body: str, title: str, hero: bool = False, **context):
        messages = get_flashed_messages() + context.pop("messages", [])
        errors = context.pop("errors", [])
        token = csrf_token()
        body_html = render_template_string(body, mascot=MASCOT, csrf=token, **context)
        return render_template_string(
            BASE_TEMPLATE,
            title=title,
            css=BASE_CSS,
            body=body_html,
            hero=hero,
            mascot=MASCOT,
            ip=shown_ip,
            logged_in=bool(session.get("logged_in")),
            csrf=token,
            messages=messages,
            errors=errors,
        )

    @app.get("/login")
    def login():
        if session.get("logged_in"):
            return redirect(url_for("index"))
        return render_page(LOGIN_BODY, "Login")

    @app.post("/login")
    def do_login():
        require_csrf()
        if check_password(request.form.get("password", ""), stored_password):
            session.clear()
            session["logged_in"] = True
            session.permanent = True
            session["csrf"] = secrets.token_urlsafe(24)
            target = request.args.get("next", "")
            if not target.startswith("/") or target.startswith("//"):
                target = url_for("index")
            return redirect(target)
        return render_page(LOGIN_BODY, "Login", errors=["Wrong password. Access denied."]), 401

    @app.post("/logout")
    @login_required
    def logout():
        require_csrf()
        session.clear()
        return redirect(url_for("login"))

    @app.get("/")
    @login_required
    def index():
        try:
            rel = clean_relpath(request.args.get("path", ""))
            folder = safe_path(root, rel)
            if not folder.exists() or not folder.is_dir():
                abort(404)
            items: list[dict[str, Any]] = []
            for entry in folder.iterdir():
                if entry.is_symlink():
                    continue
                stat = entry.stat()
                is_dir = entry.is_dir()
                items.append({
                    "name": entry.name,
                    "rel": entry.relative_to(root).as_posix(),
                    "is_dir": is_dir,
                    "size": "—" if is_dir else human_size(stat.st_size),
                    "modified": datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                    "sort": (0 if is_dir else 1, entry.name.casefold()),
                })
            items.sort(key=lambda item: item["sort"])
            for item in items:
                item.pop("sort", None)
            crumbs = []
            running = []
            for part in rel.split("/") if rel else []:
                running.append(part)
                crumbs.append({"name": part, "rel": "/".join(running)})
            parent_path = "/".join(rel.split("/")[:-1]) if "/" in rel else ("" if rel else None)
            usage = shutil.disk_usage(root)
            return render_page(
                INDEX_BODY,
                "My Drive",
                hero=True,
                items=items,
                crumbs=crumbs,
                current_path=rel,
                current_display=rel or "ROOT /",
                parent_path=parent_path,
                storage_display=str(root),
                deleted_display=str(deleted_dir),
                free_space=human_size(usage.free),
            )
        except ValueError as exc:
            abort(400, str(exc))

    @app.post("/mkdir")
    @login_required
    def mkdir():
        require_csrf()
        try:
            rel = clean_relpath(request.form.get("path", ""))
            parent = safe_path(root, rel)
            if not parent.is_dir():
                abort(404)
            name = safe_new_name(request.form.get("folder", ""))
            target = parent / name
            if target.exists():
                flash("A folder or file with that name already exists.")
            else:
                target.mkdir()
                flash(f"Folder created: {name}")
        except ValueError as exc:
            flash(str(exc))
        return redirect(url_for("index", path=request.form.get("path", "")))

    @app.post("/upload/init")
    @login_required
    def upload_init():
        require_csrf()
        try:
            rel = clean_relpath(request.form.get("path", ""))
            folder = safe_path(root, rel)
            if not folder.is_dir():
                return jsonify(ok=False, error="The destination folder no longer exists."), 404
            name = safe_upload_name(request.form.get("filename", ""))
            try:
                size = int(request.form.get("size", "0"))
            except (ValueError, TypeError):
                return jsonify(ok=False, error="Invalid file size."), 400
            if size < 0 or size > 1024 ** 4:  # 1 TB hard cap
                return jsonify(ok=False, error="File size out of range."), 400
            uid = upload_id_for(rel, name, size)
            partial = UPLOADS_DIR / uid
            partial.mkdir(parents=True, exist_ok=True)
            meta_path = partial / "meta.json"
            if not meta_path.exists():
                meta_path.write_text(json.dumps({
                    "path": rel, "name": name, "size": size,
                    "chunk_size": CHUNK_SIZE,
                    "created": datetime.now().isoformat(),
                }), encoding="utf-8")
            received = []
            for p in partial.iterdir():
                if p.name.startswith("chunk_") and p.is_file():
                    try:
                        received.append(int(p.name[6:]))
                    except ValueError:
                        pass
            received.sort()
            total_chunks = (size + CHUNK_SIZE - 1) // CHUNK_SIZE if size > 0 else 0
            return jsonify(
                ok=True, upload_id=uid, received=received,
                total_chunks=total_chunks, chunk_size=CHUNK_SIZE,
            )
        except ValueError as exc:
            return jsonify(ok=False, error=str(exc)), 400

    @app.post("/upload/chunk")
    @login_required
    def upload_chunk():
        require_csrf()
        uid = request.form.get("upload_id", "")
        if len(uid) != 32 or any(c not in "0123456789abcdef" for c in uid):
            return jsonify(ok=False, error="Invalid upload id."), 400
        try:
            index = int(request.form.get("index", "-1"))
        except (ValueError, TypeError):
            return jsonify(ok=False, error="Invalid chunk index."), 400
        partial = UPLOADS_DIR / uid
        meta_path = partial / "meta.json"
        if not meta_path.is_file():
            return jsonify(ok=False, error="Unknown upload session."), 404
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return jsonify(ok=False, error="Corrupt upload session."), 500
        total_chunks = (meta["size"] + CHUNK_SIZE - 1) // CHUNK_SIZE if meta["size"] > 0 else 0
        if not (0 <= index < total_chunks):
            return jsonify(ok=False, error="Chunk index out of range."), 400
        incoming = request.files.get("chunk")
        if incoming is None:
            return jsonify(ok=False, error="No chunk data received."), 400
        # Write atomically: unique temp file then rename, so a crash mid-save
        # never leaves a half-written chunk that passes the size check.
        tmp_dest = partial / f"chunk_{index:08d}.tmp-{secrets.token_hex(4)}"
        try:
            incoming.save(tmp_dest)
            expected = CHUNK_SIZE if index < total_chunks - 1 else (
                meta["size"] - CHUNK_SIZE * (total_chunks - 1)
            )
            if tmp_dest.stat().st_size != expected:
                tmp_dest.unlink(missing_ok=True)
                return jsonify(ok=False, error="Chunk size mismatch; will retry."), 400
            os.replace(tmp_dest, partial / f"chunk_{index:08d}")
        except OSError as exc:
            tmp_dest.unlink(missing_ok=True)
            return jsonify(ok=False, error=f"Could not store chunk: {exc}"), 500
        return jsonify(ok=True)

    @app.post("/upload/complete")
    @login_required
    def upload_complete():
        require_csrf()
        uid = request.form.get("upload_id", "")
        if len(uid) != 32 or any(c not in "0123456789abcdef" for c in uid):
            return jsonify(ok=False, error="Invalid upload id."), 400
        partial = UPLOADS_DIR / uid
        meta_path = partial / "meta.json"
        if not meta_path.is_file():
            return jsonify(ok=False, error="Unknown upload session."), 404
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return jsonify(ok=False, error="Corrupt upload session."), 500
        try:
            rel = clean_relpath(meta.get("path", ""))
            folder = safe_path(root, rel)
            if not folder.is_dir():
                return jsonify(ok=False, error="Destination folder no longer exists."), 404
        except ValueError as exc:
            return jsonify(ok=False, error=str(exc)), 400
        total_chunks = (meta["size"] + CHUNK_SIZE - 1) // CHUNK_SIZE if meta["size"] > 0 else 0
        missing = [i for i in range(total_chunks) if not (partial / f"chunk_{i:08d}").is_file()]
        if missing:
            return jsonify(
                ok=False,
                error=f"Upload incomplete: {len(missing)} chunk(s) missing.",
            ), 400
        name = safe_upload_name(meta.get("name", "uploaded-file"))
        final_target = nonconflicting_path(folder, name)
        tmp_target = folder / f".{name}.ndtmp-{secrets.token_hex(4)}"
        try:
            # Stream-stitch chunks and delete each as it's consumed, so peak
            # disk usage stays at ~1x the file size instead of 2x.
            with open(tmp_target, "wb") as out:
                for i in range(total_chunks):
                    chunk_path = partial / f"chunk_{i:08d}"
                    with open(chunk_path, "rb") as src:
                        shutil.copyfileobj(src, out, length=1024 * 1024)
                    chunk_path.unlink()
            if tmp_target.stat().st_size != meta["size"]:
                raise ValueError("Assembled file size does not match expected size.")
            os.replace(tmp_target, final_target)
        except (OSError, ValueError) as exc:
            tmp_target.unlink(missing_ok=True)
            return jsonify(ok=False, error=f"Could not finalize upload: {exc}"), 500
        shutil.rmtree(partial, ignore_errors=True)
        return jsonify(
            ok=True,
            filename=final_target.name,
            message=f"Uploaded {final_target.name}",
        )

    @app.get("/download")
    @login_required
    def download():
        try:
            file_path = safe_path(root, request.args.get("path", ""))
            if not file_path.is_file():
                abort(404)
            return send_file(file_path, as_attachment=True, download_name=file_path.name, conditional=True)
        except ValueError as exc:
            abort(400, str(exc))

    @app.post("/delete")
    @login_required
    def delete():
        require_csrf()
        try:
            rel = clean_relpath(request.form.get("path", ""))
        except ValueError as exc:
            flash(str(exc))
            return redirect(url_for("index"))
        parent = rel.rsplit("/", 1)[0] if "/" in rel else ""
        try:
            if not rel:
                abort(400, "The storage root cannot be deleted.")
            target = safe_path(root, rel)
            if not target.exists():
                flash("That item no longer exists.")
            elif not (target.is_file() or target.is_dir()):
                flash("That item cannot be deleted.")
            else:
                was_dir = target.is_dir()
                try:
                    recycled = copy_to_recycle(target, deleted_dir)
                except (OSError, ValueError) as exc:
                    flash(f"Could not back the item up to deleted_neko, so nothing was removed. ({exc})")
                else:
                    try:
                        if was_dir:
                            shutil.rmtree(target)
                        else:
                            target.unlink()
                    except OSError as exc:
                        flash(f"A backup was saved as deleted_neko/{recycled.name}, but the original could not be removed. ({exc})")
                    else:
                        kind = "Folder" if was_dir else "File"
                        flash(f"{kind} moved to deleted_neko: {recycled.name}")
        except ValueError as exc:
            flash(str(exc))
        return redirect(url_for("index", path=parent))

    @app.errorhandler(413)
    def too_large(_error):
        return "Upload too large for the server configuration.", 413

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description="Host a private Google-Drive-like file vault on your LAN.")
    parser.add_argument("--storage", default=str(Path.home() / "NekoDrive"), help="folder used as the vault (default: ~/NekoDrive)")
    parser.add_argument("--host", default="0.0.0.0", help="interface to listen on (default: all network interfaces)")
    parser.add_argument("--port", type=int, default=8765, help="HTTP port (default: 8765)")
    parser.add_argument("--reset-password", action="store_true", help="create a new password at startup")
    args = parser.parse_args()

    root = Path(args.storage).expanduser().resolve()
    deleted_dir = DELETED_DIR.expanduser()
    if not 1 <= args.port <= 65535:
        parser.error("--port must be between 1 and 65535")
    secret, stored_password = create_or_load_auth(reset=args.reset_password)
    ip = local_ip()
    try:
        deleted_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"Warning: could not create the recycle folder {deleted_dir}: {exc}")

    try:
        UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"Warning: could not create the uploads folder {UPLOADS_DIR}: {exc}")
    cleanup_stale_uploads()
    app = make_app(root, secret, stored_password, ip, deleted_dir)

    print("\n" + "=" * 60)
    print("  NEKODRIVE 98 // PRIVATE LAN FILE VAULT")
    print("=" * 60)
    print(f"  Storage:  {root}")
    print(f"  Recycle:  {deleted_dir} (deleted items are copied here first)")
    print(f"  Open on this laptop: http://127.0.0.1:{args.port}")
    if ip != "127.0.0.1":
        print(f"  Open on your network: http://{ip}:{args.port}")
    else:
        print("  LAN IP not detected. Check that Wi-Fi/Ethernet is connected.")
    print("  Listening: " + args.host + ":" + str(args.port))
    print("  Stop server: Ctrl+C")
    print("=" * 60 + "\n")
    print("Security note: keep this on your trusted LAN; do not port-forward it to the internet.")
    print("Deleting an item copies it to the recycle folder; it is not securely erased from disk.")
    app.run(host=args.host, port=args.port, debug=False, threaded=True)


if __name__ == "__main__":
    main()