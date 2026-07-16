import os
from typing import Optional
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

from shared.proxy import ProxyManager

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

class ElevenlabsSettings(BaseSettings):
    KEY: str
    
    model_config = SettingsConfigDict(env_prefix="ELEVENLABS_")


class DatabaseSettings(BaseSettings):
    USER: str
    PASSWORD: str
    HOST: str
    DB: str
    PORT: str
    ENGINE: str
    
    @property
    def URL(self) -> str:
        return f"{self.ENGINE}://{self.USER}:{self.PASSWORD}@{self.HOST}:{self.PORT}/{self.DB}"
    
    model_config = SettingsConfigDict(env_prefix="DATABASE_")
class RedisSettings(BaseSettings):
    HOST: str
    PORT: int
    PASS: str
    USER: str

    model_config = SettingsConfigDict(env_prefix="REDIS_")

class BotSettings(BaseSettings):
    TOKEN: str
    NAME: str
    CHANNEL_ID: int
    model_config = SettingsConfigDict(env_prefix="BOT_")

class OtherSettings(BaseSettings):
    VIDEO_DIR: str
    AUDIO_DIR: str
    LOGO_DIR: str
    DOC_DIR: str

    model_config = SettingsConfigDict(env_prefix="OTHER_")


class Settings(BaseModel):
    BOT: BotSettings = BotSettings()
    DATABASE: DatabaseSettings = DatabaseSettings()
    VOICE: ElevenlabsSettings = ElevenlabsSettings()
    REDIS: RedisSettings = RedisSettings()
    OTHER: OtherSettings = OtherSettings()

settings = Settings()
database_url = settings.DATABASE.URL