from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # MySQL
    database_url: str = "mysql+pymysql://dashboard:dashboard@db:3306/release_dashboard"

    # GitHub
    github_token: str = ""
    github_api_url: str = "https://api.github.com"

    # Modo mock: nao chama o GitHub, usa dados fake (para dev/visualizacao)
    use_mock: bool = False

    # App
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
