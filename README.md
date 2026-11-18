# TechnoNext Network Monitor

A terminal-styled **Streamlit** dashboard to ping and monitor a list of network nodes (IP addresses), with a simple encrypted IP store and hashed user login.

## Features
- Live ping monitoring of multiple nodes (online/offline metrics, rolling logs)
- User login with **pbkdf2-sha256 password hashing**
- IP list stored encrypted with Fernet
- CSV export of history

## Setup
```bash
pip install -r requirements.txt

# 1) generate a Fernet key
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"

# 2) set secrets (never commit these)
export MONITOR_FERNET_KEY="<paste the key above>"
export MONITOR_MASTER_KEY="<your-own-master-password>"

# 3) run
streamlit run ip_tracker.py
```
Default login: `admin` / `admin123` — **change it after first login.**

## Security notes
- `secret.key`, `.env`, `users.txt`, `ip_list.txt` are **git-ignored** — secrets and data never go into the repo.
- Passwords are hashed (not reversible). The master key is read from the environment, not hard-coded.
- Ping input is validated and runs with `shell=False` to prevent command injection.

> ⚠️ If a key was ever committed in the past, treat it as compromised and generate a new one.
