\# 🦉 Panzuro Anti-Cheat Discord Bot



Discord bot for Panzuro Anti-Cheat system with webhook support.



\## 🚀 Features



\- ✅ `/setup` - Configure login and alert channels

\- ✅ `/status` - Check league subscription and configuration

\- ✅ Webhook endpoint for anticheat notifications

\- ✅ Role verification endpoint

\- ✅ GitHub integration for license management



\## 📦 Deployment (Render.com)



\### 1. Environment Variables



Set these in Render dashboard:

```

BOT\_TOKEN=your\_discord\_bot\_token

GITHUB\_TOKEN=ghp\_your\_github\_personal\_access\_token

GITHUB\_RAW\_URL=https://raw.githubusercontent.com/strxlinho/licenses.json/main/licenses.json

GITHUB\_API\_URL=https://api.github.com/repos/strxlinho/licenses.json/contents/licenses.json

```



\### 2. Build Settings

```

Build Command: pip install -r requirements.txt

Start Command: python bot.py

```



\## 🔗 Endpoints



\- `POST /webhook` - Receive anticheat notifications

\- `POST /check\_role` - Verify user roles



\## 📝 License



Panzuro Anti-Cheat System

```



---



\## ✅ DOSYA YAPISINIZ

```

panzuro-bot/

├── bot.py                  # Ana bot dosyası

├── config.py               # Konfigürasyon (environment variables)

├── requirements.txt        # Python bağımlılıkları

├── .gitignore             # Git ignore dosyası

└── README.md              # Döküman

