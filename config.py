import os

# Environment variables'dan oku (Render.com için)
BOT_TOKEN = os.getenv('BOT_TOKEN')
GITHUB_TOKEN = os.getenv('GITHUB_TOKEN')
GITHUB_RAW_URL = os.getenv('GITHUB_RAW_URL')
GITHUB_API_URL = os.getenv('GITHUB_API_URL')

# Debug için kontrol
if __name__ == "__main__":
    if not BOT_TOKEN:
        print("⚠️ BOT_TOKEN bulunamadı!")
    else:
        print("✅ BOT_TOKEN bulundu")
    
    if not GITHUB_TOKEN:
        print("⚠️ GITHUB_TOKEN bulunamadı!")
    else:
        print("✅ GITHUB_TOKEN bulundu")
    
    if not GITHUB_RAW_URL:
        print("⚠️ GITHUB_RAW_URL bulunamadı!")
    else:
        print("✅ GITHUB_RAW_URL bulundu")
    
    if not GITHUB_API_URL:
        print("⚠️ GITHUB_API_URL bulunamadı!")
    else:
        print("✅ GITHUB_API_URL bulundu")