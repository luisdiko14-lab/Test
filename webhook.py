import time
import requests

WEBHOOK_URL = "https://discord.com/api/webhooks/1451181216941346909/PfxWxsRlC8GpUXzg3eJhtPtLdqjQCMtRY6NfEE5mMh4Xr7aPTbA9p_t2PX7kz3TKndsJ"

MESSAGE = {
    "content": "🟢 **Luis bot caught an error in the script `app.py and sysConfig.py`!**\n🔄 Luis bot updated the code!"
}

MAX_SENDS = 10
DELAY = 1            

def send():
    for i in range(MAX_SENDS):
        r = requests.post(WEBHOOK_URL, json=MESSAGE)
        print(f"[JOIN] Sent {i+10}/{MAX_SENDS} | Status:", r.status_code)
        time.sleep(DELAY)

if __name__ == "__main__":
    send()
