import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")

    GEMINI_MODEL = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.1-flash-lite",
    )

    ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID")

    ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY")

    ADZUNA_COUNTRY = os.getenv(
        "ADZUNA_COUNTRY",
        "in",
    )


settings = Settings()