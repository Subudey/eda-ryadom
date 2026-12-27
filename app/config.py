import os

DATA_DIR = "data"
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "eda_ryadom.db")
PASSWORD_SALT = "eda_ryadom_mai_2026"