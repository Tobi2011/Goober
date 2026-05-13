"""Typed settings loaded from .env file."""
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Ports
    sysadmin_port: int = 8000
    kitchen_port: int = 8001
    allowed_hosts: str = "192.168.1.0/24,127.0.0.1,localhost"

    # Sysadmin auth
    dashboard_username: str = "tobi"
    dashboard_password_hash: str = ""
    secret_key: str = ""
    session_expire_hours: int = 24

    # Kitchen auth
    kitchen_pin_hash: str = ""
    kitchen_api_key: str = ""
    kitchen_session_days: int = 7

    # Services
    ollama_host: str = "http://localhost:11434"
    ollama_model_sysadmin: str = "qwen2.5:14b-instruct-q4_K_M"
    ollama_model_kitchen: str = "qwen2.5:14b-instruct-q4_K_M"
    searxng_url: str = "http://localhost:8888"
    db_path: str = "/home/gooby/repos/goober-platform/data/goober.db"

    # Kitchen workspace
    kitchen_workspace: str = "/home/gooby/repos/goober-platform/kitchen/workspace"

    # Monitoring
    monitored_subnet: str = "192.168.1.0/24"

    class Config:
        env_file = "/home/gooby/repos/goober-platform/.env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
