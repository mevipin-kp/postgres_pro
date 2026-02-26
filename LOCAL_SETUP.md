# Running Postgres Pro Locally on macOS (Apple Silicon)

> **Your environment:** macOS 15.5 · Apple Silicon (arm64) · Python 3.13 · Git ✅  
> **Missing:** Homebrew, PostgreSQL, wkhtmltopdf, Odoo itself

Yes — it is absolutely possible to run this module locally on your Mac. Because `postgres_pro` is an **Odoo add-on module**, you first need a working Odoo 19 instance, then drop the module in and install it. The guide below covers everything from scratch.

---

## Overview of what you need

| Requirement | Why |
|---|---|
| **Homebrew** | Package manager — easiest way to install everything else on macOS |
| **Python 3.10 or 3.11** | Odoo 19 is not compatible with Python 3.13 yet — you need 3.10 or 3.11 |
| **PostgreSQL 15 or 16** | Odoo's only supported database backend |
| **wkhtmltopdf** | Required by Odoo to generate PDFs (used by this module) |
| **Odoo 19 source** | The platform the module runs on |
| **Node.js ≥ 18** | Required by Odoo's asset pipeline |

---

## Step 1 — Install Homebrew

Homebrew is the standard package manager for macOS.

```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

After installation, add it to your shell path (Apple Silicon):

```bash
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zprofile
eval "$(/opt/homebrew/bin/brew shellenv)"
```

Verify:

```bash
brew --version
```

---

## Step 2 — Install Python 3.11

Python 3.13 (your current default) is **not supported** by Odoo 19. Install 3.11 via Homebrew:

```bash
brew install python@3.11
```

Check it works:

```bash
python3.11 --version
# Python 3.11.x
```

---

## Step 3 — Install PostgreSQL

```bash
brew install postgresql@16
```

Add it to your PATH:

```bash
echo 'export PATH="/opt/homebrew/opt/postgresql@16/bin:$PATH"' >> ~/.zprofile
source ~/.zprofile
```

Start the PostgreSQL service:

```bash
brew services start postgresql@16
```

Create the Odoo database user:

```bash
createuser -s odoo
```

Verify the connection:

```bash
psql -U odoo -c "SELECT version();" postgres
```

---

## Step 4 — Install Node.js

```bash
brew install node@18
echo 'export PATH="/opt/homebrew/opt/node@18/bin:$PATH"' >> ~/.zprofile
source ~/.zprofile
node --version    # v18.x
npm --version
```

---

## Step 5 — Install wkhtmltopdf

wkhtmltopdf is required to generate PDFs. The Odoo-patched build is recommended:

```bash
brew install --cask wkhtmltopdf
```

Verify:

```bash
wkhtmltopdf --version
```

If the cask fails on Apple Silicon, use the Homebrew formula alternative:

```bash
brew install wkhtmltopdf
```

---

## Step 6 — Get Odoo 19 Source

Create a working directory and clone Odoo:

```bash
mkdir -p ~/odoo19 && cd ~/odoo19
git clone --depth=1 --branch 19.0 https://github.com/odoo/odoo.git odoo-server
```

> ⚠️ The full repository is large (~500 MB). The `--depth=1` flag keeps it minimal.

---

## Step 7 — Create a Python Virtual Environment

```bash
cd ~/odoo19
python3.11 -m venv venv
source venv/bin/activate
```

Your prompt should now show `(venv)`.

Install Odoo's Python dependencies:

```bash
pip install --upgrade pip wheel setuptools
pip install -r odoo-server/requirements.txt
```

> Some packages may need system libraries. If you hit build errors, install them:
> ```bash
> brew install libxml2 libxslt libjpeg openssl
> ```
> Then re-run the pip install.

---

## Step 8 — Link the `postgres_pro` Module

Odoo discovers modules through an **addons path**. You can either copy or symlink your module:

```bash
# Option A — Symlink (recommended for development, changes reflect immediately)
ln -s /Users/vipinkp/PycharmProjects/postgres_pro ~/odoo19/odoo-server/addons/postgres_pro

# Option B — Copy
cp -r /Users/vipinkp/PycharmProjects/postgres_pro ~/odoo19/odoo-server/addons/
```

---

## Step 9 — Create the Odoo Configuration File

```bash
cat > ~/odoo19/odoo.conf << 'EOF'
[options]
addons_path = /Users/vipinkp/odoo19/odoo-server/addons
db_host = localhost
db_port = 5432
db_user = odoo
db_password = False
http_port = 8069
logfile = /Users/vipinkp/odoo19/odoo.log
EOF
```

> Replace `/Users/vipinkp` with your actual home directory if different.

---

## Step 10 — Create an Odoo Database & Start the Server

### Create the database

```bash
createdb -U odoo odoo19_dev
```

### Initialise Odoo with the base module

```bash
cd ~/odoo19
source venv/bin/activate

python odoo-server/odoo-bin \
  -c odoo.conf \
  -d odoo19_dev \
  -i base \
  --stop-after-init
```

This may take a few minutes on first run.

### Start the server

```bash
python odoo-server/odoo-bin -c odoo.conf -d odoo19_dev
```

---

## Step 11 — Install the Module

1. Open your browser at: **http://localhost:8069**
2. Log in with: `admin` / `admin` (default)
3. Go to **Settings → Activate Developer Mode** (add `?debug=1` to the URL)
4. Go to **Apps** → click **Update Apps List**
5. Search for **"Postgres Pro"**
6. Click **Install**

After installation, a **Postgres Pro** icon appears on the home screen.

---

## Step 12 — Using the Module

1. Click the **Postgres Pro** app icon.
2. Click **New** to create a query record.
3. Type any SQL in the query field, e.g.:
   ```sql
   SELECT version();
   ```
4. Click **Execute** — the result table appears below.
5. Optionally, click **Print PDF** to export the results.

The module also comes with 14 sample queries pre-loaded — they appear in the list view on first install.

---

## Quick-start Shell Script

Save the following as `~/odoo19/start.sh` for convenience:

```bash
#!/bin/zsh
source ~/odoo19/venv/bin/activate
python ~/odoo19/odoo-server/odoo-bin -c ~/odoo19/odoo.conf -d odoo19_dev
```

Then make it executable:

```bash
chmod +x ~/odoo19/start.sh
```

Run it any time with:

```bash
~/odoo19/start.sh
```

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `psycopg2` build fails | `brew install postgresql@16` (provides headers), then `pip install psycopg2-binary` |
| `ldap` / `sasl` errors | `brew install openldap cyrus-sasl` |
| `PIL`/`Pillow` errors | `brew install libjpeg zlib` then `pip install Pillow` |
| PDF not generated | Ensure `wkhtmltopdf` is in PATH: `which wkhtmltopdf` |
| Port 8069 already in use | Change `http_port` in `odoo.conf` to e.g. `8070` |
| Module not appearing in Apps | Check the `addons_path` in `odoo.conf` points to the right folder; then update Apps List |
| Python 3.13 errors | Make sure the venv uses Python 3.11: `python3.11 -m venv venv` |

---

## Alternative: Docker (Easier, Zero Conflicts)

If the above feels complex, Docker is the fastest path — no Python version conflicts, no PostgreSQL setup:

```bash
# Install Docker Desktop for Mac from https://www.docker.com/products/docker-desktop/

# Then run Odoo 19 + PostgreSQL with one command:
docker run -d -e POSTGRES_USER=odoo -e POSTGRES_PASSWORD=odoo \
  -e POSTGRES_DB=postgres --name db postgres:16

docker run -d -p 8069:8069 \
  --link db:db \
  -v /Users/vipinkp/PycharmProjects/postgres_pro:/mnt/extra-addons/postgres_pro \
  -e HOST=db -e USER=odoo -e PASSWORD=odoo \
  --name odoo odoo:19
```

Then open **http://localhost:8069**, create a database, go to Apps, and install **Postgres Pro**.

---

## Summary

| Approach | Difficulty | Time to set up |
|---|---|---|
| **Native (Homebrew + Python 3.11)** | Medium | ~30–45 min |
| **Docker** | Easy | ~10 min (after Docker Desktop install) |

Both approaches will run `postgres_pro` fully on your Mac, including PDF export.

