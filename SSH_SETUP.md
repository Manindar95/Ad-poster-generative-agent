# Server SSH Setup & Deployment Guide
## KSK Poster Bot — Linux Shared Server

---

## 1. Connect to your server via SSH

```bash
ssh your_username@your_server_ip
```

If your host gave you a non-standard port (common on shared hosts):
```bash
ssh -p 2222 your_username@your_server_ip
```

**First time only — accept the fingerprint:**
```
The authenticity of host '....' can't be established.
Are you sure you want to continue connecting? yes
```

---

## 2. Set up SSH key (skip password prompts forever)

**On your Windows machine** (run in PowerShell or Git Bash):
```bash
# Generate key pair (press Enter 3x to accept defaults)
ssh-keygen -t ed25519 -C "ksk-bot"

# Copy your public key to the server
ssh-copy-id -i ~/.ssh/id_ed25519.pub your_username@your_server_ip
# (or with port: ssh-copy-id -p 2222 -i ~/.ssh/id_ed25519.pub ...)
```

After this, `ssh your_username@your_server_ip` works with no password.

---

## 3. Clone the repository on the server

```bash
# SSH into server
ssh your_username@your_server_ip

# Go to your home directory (or wherever you want the bot)
cd ~

# Clone the repo
git clone https://github.com/Manindar95/Ad-poster-generative-agent.git ksk-poster-agent
cd ksk-poster-agent
```

---

## 4. Install Python and dependencies

```bash
# Check Python version (need 3.10+)
python3 --version

# Install pip if missing
sudo apt update && sudo apt install -y python3-pip python3-venv

# Install Thai font (fixes Thai label rendering)
sudo apt install -y fonts-thai-tlwg

# Run the setup script
chmod +x setup.sh
./setup.sh

# This creates venv/ and installs all requirements
```

---

## 5. Configure environment

```bash
# Create .env from the example
cp .env.example .env
nano .env
```

Fill in your values:
```
DISCORD_TOKEN=your_bot_token_here
DISCORD_GUILD_ID=your_server_id_here
ALLOWED_CHANNEL_IDS=123456789,987654321
REQUIRED_ROLE=
RATE_LIMIT_SECONDS=15
```

Save: `Ctrl+O` → Enter → `Ctrl+X`

---

## 6. Test the bot manually first

```bash
source venv/bin/activate
python main.py
```

You should see:
```
KSK Poster Bot online — KSKBot#1234 (...)
```

Press `Ctrl+C` to stop. If it works, set up the background service.

---

## 7. Install as a systemd service (runs automatically, restarts on crash)

```bash
# Edit the service file — update the paths
nano ksk-poster-bot.service
```

Change these two lines to match your actual paths:
```
User=your_username
WorkingDirectory=/home/your_username/ksk-poster-agent
ExecStart=/home/your_username/ksk-poster-agent/venv/bin/python main.py
```

Then install and start:
```bash
# Copy to systemd
sudo cp ksk-poster-bot.service /etc/systemd/system/

# Enable + start
sudo systemctl daemon-reload
sudo systemctl enable ksk-poster-bot
sudo systemctl start ksk-poster-bot

# Check it's running
sudo systemctl status ksk-poster-bot
```

---

## 8. Useful commands after deployment

```bash
# View live logs
sudo journalctl -u ksk-poster-bot -f

# View log file
tail -f ~/ksk-poster-agent/logs/bot.log

# Restart after code changes
sudo systemctl restart ksk-poster-bot

# Stop the bot
sudo systemctl stop ksk-poster-bot
```

---

## 9. Pull updates from GitHub

```bash
cd ~/ksk-poster-agent
git pull origin main
sudo systemctl restart ksk-poster-bot
```

---

## 10. Add new product images without downtime

```bash
# Upload image from Windows to server (run this on Windows)
scp "C:/Users/Manindar M/Claude Workspace/KSK/assets/products/new_product.png" \
    your_username@your_server_ip:~/ksk-poster-agent/assets/products/

# Then on the server — no restart needed, images are loaded on demand
```

Or drag-and-drop via an SFTP client like **FileZilla** or **WinSCP**:
- Host: `your_server_ip`
- Port: `22` (or your custom port)
- Protocol: SFTP
- Navigate to `/home/your_username/ksk-poster-agent/assets/products/`

---

## Quick reference

| Task | Command |
|------|---------|
| Connect | `ssh your_username@your_server_ip` |
| View logs | `sudo journalctl -u ksk-poster-bot -f` |
| Restart bot | `sudo systemctl restart ksk-poster-bot` |
| Pull update | `cd ~/ksk-poster-agent && git pull && sudo systemctl restart ksk-poster-bot` |
| Upload image | `scp localfile.png user@server:~/ksk-poster-agent/assets/products/` |
