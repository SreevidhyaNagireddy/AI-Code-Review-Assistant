import os
import requests
from utils import get_default_model

api_base = os.getenv('OPENAI_API_BASE', 'https://api.openai.com')
url = f"{api_base}/v1/models"
headers = {"Authorization": f"Bearer {os.getenv('OPENAI_API_KEY','')}", "Content-Type": "application/json"}
try:
    r = requests.get(url, headers=headers, timeout=10)
    print(r.status_code)
    # Print short body for diagnosis
    text = r.text
    print(text[:1000])
except Exception as e:
    print('ERROR', e)
