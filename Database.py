import os

import mysql.connector
from dotenv import load_dotenv

# Ucitava .env iz foldera u kom se nalazi ovaj fajl (ne zavisi od radnog foldera)
load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env"))


def _require(name):
    value = os.environ.get(name)
    if value is None:
        raise RuntimeError(
            f"Nedostaje {name} u .env fajlu."
        )
    return value


def get_connection():
    return mysql.connector.connect(
        host=os.environ.get("DB_HOST", "localhost"),
        port=int(os.environ.get("DB_PORT", "3306")),
        user=_require("DB_USER"),
        password=_require("DB_PASSWORD"),
        database=_require("DB_NAME"),
        charset=os.environ.get("DB_CHARSET", "utf8"),
    )