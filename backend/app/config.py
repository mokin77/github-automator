"""Application settings loaded from environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
	"""Strongly typed runtime configuration."""

	model_config = SettingsConfigDict(
		env_prefix="GHAUTO_",
		env_file=".env",
		env_file_encoding="utf-8",
		extra="ignore",
	)

	app_name: str = "GitHub Automator API"
	app_env: str = "dev"
	debug: bool = False

	database_url: str = Field(default="postgresql://user:password@localhost:5432/github_automator")

	# OAuth values are optional during local bootstrap; endpoints fail cleanly if missing.
	github_client_id: str | None = None
	github_client_secret: str | None = None
	github_org: str | None = None
	github_oauth_scopes: str = "read:org,repo"
	github_oauth_redirect_uri: str | None = None

	# GitHub App Authentication (for background jobs)
	github_app_id: int | None = None
	github_app_installation_id: int | None = None
	github_app_private_key_path: str = "github_app_private_key.pem"

	# Comma-separated list of usernames who always get admin role.
	admin_usernames: str = ""

	# Session and browser integration.
	session_secret_key: str = "change-me-in-production"
	frontend_origin: str = "http://localhost:5173"


settings = Settings()
