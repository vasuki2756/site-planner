from pydantic_settings import BaseSettings
import os

class Settings(BaseSettings):
    app_name: str = "Site Micro Planner Backend"
    
    # API Keys
    weatherapi_key: str = os.getenv("WEATHERAPI_KEY", "")
    huggingface_api_key: str = os.getenv("HUGGINGFACE_API_KEY", "")
    
    # Database URL
    database_url: str = os.getenv(
        "DATABASE_URL",
        "sqlite:///./site_micro_planner.db"
    )
    
    # Firebase Admin SDK credentials path
    google_application_credentials: str = os.getenv("GOOGLE_APPLICATION_CREDENTIALS", "")
    firebase_storage_bucket: str = os.getenv("FIREBASE_STORAGE_BUCKET", "")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "ignore"

settings = Settings()