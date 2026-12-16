"""Настройки сервиса заказов."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    service_name: str = "orders"

    # Адрес сервиса клиентов
    accounts_url: str = "http://localhost:8001"

    # Время ожидания ответа сервиса клиентов
    accounts_timeout_seconds: float = Field(default=2.0, gt=0, le=2.5)

    # Подключение к базе данных
    database_url: str = "sqlite:///./orders.db"


settings = Settings()
