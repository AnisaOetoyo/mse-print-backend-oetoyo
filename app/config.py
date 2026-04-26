from pydantic import BaseModel
import os


class Settings(BaseModel):
    app_name: str = "PT. MSE Print Backend"
    database_url: str = os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://postgres:password@localhost:5432/mse_print_db",
    )


settings = Settings()
