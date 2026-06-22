"""Project configuration. Values can be overridden with environment variables."""
import os

from dotenv import load_dotenv

# Load a local .env file if present (optional convenience; safe if the file is missing).
load_dotenv()

# Connection string for the local MongoDB server.
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")

# Name of the database we store everything in.
DB_NAME = os.getenv("DB_NAME", "football")
