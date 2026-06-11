from dotenv import load_dotenv
import os, pathlib

load_dotenv()
key = os.getenv('OPENAI_API_KEY')
print('OPENAI_API_KEY_SET' if key else 'OPENAI_API_KEY_NOT_SET')
print('.env_exists' if pathlib.Path('.env').exists() else '.env_missing')
