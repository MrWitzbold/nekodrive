# 🐾 NekoDrive 98 🐾

> *"Your files. Your machine. Your rules. Nya~"*

A tiny password-protected, LAN-only personal file locker that lives inside your laptop and purrs when you upload files to it. 💾✨

NekoDrive 98 is a single-file Flask app that turns any folder on your computer into a cute little private cloud — no third-party services, no accounts, no ads, no sad corporations peeking at your cat photos. Just you, your LAN, and one very reliable neko butler. 🐱

```
  /\_/\
 ( o.o )   "welcome home, master~"
  > ^ <
```

---

## ✨ What does NekoDrive actually DO? ✨

NekoDrive is basically **Google Drive but smol, private, and made of pixels**. It's a web page that runs on your own computer and is only reachable from devices on your local network (Wi-Fi / Ethernet). It gives you:

- 📁 **A file explorer** — browse folders, see file sizes, and check when things were modified
- ⬆️ **Uploads** — drag a whole pile of files into any folder with a live progress bar
- 📂 **Folder creation** — make new folders with a cute little `+ NEW FOLDER` button
- ⬇️ **Downloads** — grab any file back, straight from the table
- 🗑️ **Delete** — yeet files or whole folders (with a confirmation, don't worry, neko is careful)
- 🔒 **A password gate** — nothing opens until you type the magic word
- 🚫 **Symlink refusal** — NekoDrive politely says "no" to sneaky symlinks that try to escape the vault
- 🌸 **A mascot** — there is a pixel cat-girl in the corner and she is *thriving*

It is **not** exposed to the internet, it is **not** an encryption vault, and it is **not** a replacement for backups. It's a cute LAN toy for trusted networks. Please do not port-forward it. Neko will be sad. 😿

---

## 🧠 How does it work under the hood? 🧠

NekoDrive is a **single Python file** (yes, really — `nekodrive.py`) that:

1. **Starts a Flask web server** on port `8765` by default, listening on all local network interfaces.
2. **Creates or loads your password** on first run:
   - Your password is hashed with `scrypt` (the same spicy hash used by serious tools) 🔥
   - The salt + hash are stored in `~/.config/nekodrive/auth.json`
   - A secret session key is stored in `~/.config/nekodrive/secret.key`
   - The password itself is **never** stored in plain text. Ever. Neko swears.
3. **Serves one HTML page** with a nostalgic 90s/2000s cyber-anime aesthetic (grid background, neon cyan, pixel mascot — the works).
4. **Uses a session cookie** to remember you're logged in — valid for 12 hours, then you log in again.
5. **Protects every form with a CSRF token** — sneaky cross-site attacks get bounced at the door.
6. **Locks files inside a storage folder** (default: `~/NekoDrive`) using a strict path sanitizer:
   - No `..` path traversal
   - No absolute paths
   - No null bytes
   - No symlinks (inside or pointing out)
   - Every resolved path must stay *inside* the vault. No exceptions.
7. **Uploads files safely** — filenames are cleaned, and duplicates get renamed like `cat.png`, `cat (1).png`, `cat (2).png` so nothing is ever overwritten by accident.

So in short: **one file, one port, one password, one folder, one very devoted mascot.** 🐈‍⬛

---

## 📋 Requirements 📋

You only need:

- 🐍 **Python 3.10 or newer** (the code uses modern type hints like `str | None`)
- 📦 **Flask** (installed inside a virtual environment)
- 🧠 **`getpass`** — built into Python, no install needed

That's it. No database, no Redis, no Docker, no drama. Neko lives a simple life. 🍵

---

## 🛠️ Installation — step by step 🛠️

Even if it's your first time using a virtual environment, follow along and neko will hold your paw. 🐾

### Step 1 — Get the file 📥

Save `nekodrive.py` somewhere you like, for example:

```bash
mkdir -p ~/projects/nekodrive
cd ~/projects/nekodrive
# put nekodrive.py here
```

### Step 2 — Check you have Python 🐍

```bash
python3 --version
```

You want to see something like `Python 3.10.x` or newer. If it says `3.9` or older, update Python first — NekoDrive needs the shiny new type hints.

On Debian/Ubuntu, install the basics:

```bash
sudo apt update
sudo apt install python3 python3-venv python3-pip
```

### Step 3 — Create a virtual environment 🌱

A **virtual environment** (`.venv`) is a little isolated bubble where NekoDrive's Python packages live. It means NekoDrive can't break your system Python, and your system Python can't break NekoDrive. Everyone gets along. 💖

From inside the folder where `nekodrive.py` lives:

```bash
python3 -m venv .venv
```

This creates a folder named `.venv`. You don't need to edit it — just know it exists, and it's the reason everything "just works".

### Step 4 — Activate the virtual environment ✨

This is the important bit! Activating tells your terminal "hey, use the Python *inside* `.venv` from now on".

**On Linux / macOS:**

```bash
source .venv/bin/activate
```

**On Windows (Command Prompt):**

```cmd
.venv\Scripts\activate.bat
```

**On Windows (PowerShell):**

```powershell
.venv\Scripts\Activate.ps1
```

You'll know it worked because your prompt will now look like:

```bash
(.venv) user@laptop:~/projects/nekodrive$
```

That little `(.venv)` at the start? That's neko's paw on your shoulder. 🐾 You're inside the bubble now.

> 💡 **Tip:** If you close the terminal, you'll need to run `source .venv/bin/activate` again next time. The bubble doesn't survive a new shell. If `source .venv/bin/activate` fails with "No such file or directory", you're probably not in the folder that contains `.venv` — `cd` back and try again. Neko believes in you.

### Step 5 — Install Flask inside the bubble 🫧

While `(.venv)` is showing in your prompt:

```bash
pip install Flask
```

That's it. That's the whole dependency list. Neko takes pride in minimal requirements. 🌸

To double-check:

```bash
pip list
```

You should see `Flask` (and its friends like `Werkzeug`, `Jinja2`, `itsdangerous`, `click`, `blinker`) in the list.

### Step 6 — Run NekoDrive 🚀

Still inside the activated `.venv`:

```bash
python nekodrive.py
```

On **first launch**, NekoDrive will politely ask you to make a password:

```
=== First-time NekoDrive setup ===
Create a password for devices on your local network (4+ characters recommended).
New NekoDrive password: ********
Repeat password: ********
Password saved in ~/.config/nekodrive/auth.json (hashed, not stored in plain text).
```

Then you'll see the cozy startup banner:

```
============================================================
  NEKODRIVE 98 // PRIVATE LAN FILE VAULT
============================================================
  Storage:  /home/you/NekoDrive
  Open on this laptop: http://127.0.0.1:8765
  Open on your network: http://192.168.1.42:8765
  Listening: 0.0.0.0:8765
  Stop server: Ctrl+C
============================================================
```

Open the **network URL** (`http://192.168.x.x:8765`) on any phone, tablet, or computer on the same Wi-Fi, log in with the password you just set, and boom — you have a private cute cloud. ☁️💕

To stop the server later, press **Ctrl+C** in that terminal. Neko will go to sleep. 😴

---

## 🎮 How to use NekoDrive 🎮

Once you're logged in, here's the grand tour:

### 🏠 The main page

- **Left sidebar** shows you the storage folder, free disk space, and your current directory. It also has a tiny status console. It's mostly for vibes. 🧚
- **Hero banner** has the mascot. Say hi. She's been waiting.
- **File explorer** is the big table in the middle. Directories appear first (alphabetical), then files (alphabetical). Neat and tidy. 📚

### 📁 Navigating folders

- Click a folder name to open it.
- The **breadcrumb trail** (`⌂ ROOT / pictures / cats`) lets you jump back to any parent folder.
- The **`↰ .. (parent directory)`** row at the top of any non-root folder goes up one level.
- The **"Root directory"** link in the sidebar always takes you home. 🏡

### ⬆️ Uploading files

1. Click **Choose File** in the *INCOMING TRANSMISSION* box.
2. Select one or more files. (Yes, multiple. Neko loves multiple.)
3. Click **UPLOAD FILES**.
4. Watch the cute progress bar fill up. 🌈
5. The page auto-refreshes when done.

If a file with the same name already exists, it gets renamed to `name (1).ext`, `name (2).ext`, and so on. No overwriting, ever. 🛡️

### 📂 Creating folders

1. Click **＋ NEW FOLDER** (or just click the folder name input at the top).
2. Type a name.
3. Click **CREATE**.

Rules for folder names:
- 1 to 80 characters
- No slashes `/` or backslashes `\`
- Cannot end with a dot or space
- Cannot be `.` or `..`

If a folder with that name already exists, you'll see a friendly flash message telling you so. 🐈

### ⬇️ Downloading files

Click **↓ GET** next to any file. It'll download straight to your device.

### 🗑️ Deleting

Click **× DEL** next to a file or folder. You'll get a confirmation dialog:

> *"Delete this item? (Yes, really, neko won't judge you.)"*

Folders are deleted **recursively** — everything inside them goes too. There's no trash bin. Neko does not recycle. Neko only removes. 🗑️✨

### 🚪 Logging out

The **LOG OUT ↗** button in the top right ends your session immediately. You'll be back at the login screen.

---

## 🎛️ Command-line options 🎛️

NekoDrive accepts a few flags:

| Flag | Default | What it does |
|------|---------|--------------|
| `--storage <path>` | `~/NekoDrive` | Where files live |
| `--host <ip>` | `0.0.0.0` | Which interface to bind to |
| `--port <number>` | `8765` | Which port to listen on |
| `--reset-password` | off | Wipes the password and prompts for a new one at startup |

Examples:

```bash
# Use a different folder on a USB drive
python nekodrive.py --storage /media/usb/NekoVault

# Use a different port
python nekodrive.py --port 9000

# Forgot your password? Start over (old password file deleted)
python nekodrive.py --reset-password
```

---

## 🔐 Security notes (read this, neko insists) 🔐

NekoDrive is **safe-ish on your home LAN**, but it is **not** a public-internet server. Please be a responsible neko keeper. 🐾

- ✅ **Do:** run it on your trusted home/office Wi-Fi
- ✅ **Do:** use a strong password (even if 4 chars is technically allowed, don't do that)
- ✅ **Do:** keep your OS and Python updated
- ❌ **Don't:** port-forward the server to the internet
- ❌ **Don't:** use it on a public coffee-shop Wi-Fi
- ❌ **Don't:** use it for super-sensitive files — it's HTTP, not HTTPS, and the files on disk are **not** encrypted

The vault folder (`~/NekoDrive` by default) is plain files on plain disk. If you want encryption at rest, put the vault on an encrypted filesystem (e.g. LUKS) or encrypt individual files yourself. Neko is cute, not a cryptographer. 🧸

Also: the password auth file `~/.config/nekodrive/auth.json` and the session secret `~/.config/nekodrive/secret.key` are locked down with `chmod 600`. Don't share them. Don't commit them. Don't post them on the internet. Thank you. 💖

---

## 📂 Where does NekoDrive store things? 📂

| Path | What's there |
|------|-------------|
| `~/NekoDrive/` | Your actual files (the vault) |
| `~/.config/nekodrive/auth.json` | Salted password hash (no plaintext!) |
| `~/.config/nekodrive/secret.key` | Flask session signing key |

Change the vault location with `--storage`.

Want to back up your vault? Just copy the folder. Want to move it? Move the folder and point `--storage` at the new spot. Neko doesn't hide anything. 🐾

---

## 🧯 Troubleshooting 🧯

**"NekoDrive needs Flask."**
You forgot to activate the venv! Run `source .venv/bin/activate` first (Windows: `.venv\Scripts\activate`), then `pip install Flask`.

**"No terminal available for first-time password setup."**
You ran NekoDrive in a context with no interactive terminal (like a systemd service or a pipe). Run it once manually in a real terminal to create the password, then set it up as a service if you like.

**"Address already in use."**
Port `8765` is taken. Use `--port 9000` (or any free port).

**"LAN IP not detected."**
Your Wi-Fi/Ethernet might be off. Check your connection. Or bind to `127.0.0.1` and only use it locally with `--host 127.0.0.1`.

**"I can't reach it from my phone."**
- Make sure the phone is on the same Wi-Fi.
- Some routers have "AP isolation" that blocks devices from talking to each other — disable it if you can.
- Check your firewall (`sudo ufw allow 8765` on Ubuntu).

**"Wrong password. Access denied." (but it wasn't!)**
If you're sure, run `python nekodrive.py --reset-password` and set a new one. Neko forgives. 💔➡️💖

---

## 🌸 The vibe 🌸

NekoDrive 98 is deliberately nostalgic — neon cyan, pixel art, 90s-anime-cyber aesthetic. It's not trying to be serious software. It's trying to make a boring task (moving files around a LAN) feel a little bit cozier.

So pour some tea 🍵, pat your cat 🐈, and enjoy your very own private drive.

```
  /\_/\
 ( ^.^ )   "arigato for using NekoDrive~"
  > ^ <     "please come again, nya!"
```

---

## 📜 License 📜

Do whatever you want with it, neko doesn't mind. Just don't be mean to cats. 🐾

---

*Made of pixels & caffeine. Local first. No third-party cloud.* ☕💖