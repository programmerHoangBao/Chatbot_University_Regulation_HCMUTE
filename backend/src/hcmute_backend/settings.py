"""Backend settings shared by the API and document processing services."""

import os
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    NonNegativeInt,
    PositiveFloat,
    PositiveInt,
    SecretStr,
    field_validator,
    model_validator,
)
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

ENV_PREFIX = "HCMUTE_"
LEGACY_PROVIDER_SETTINGS = {
    "EMBEDDING_TYPE": "EMBEDDING_PROVIDER",
    "REWRITING_TYPE": "REWRITING_PROVIDER",
    "GENERATION_TYPE": "GENERATION_PROVIDER",
}
ModelId = Annotated[str, Field(min_length=1, pattern=r"^\S+$")]
ProviderName = Annotated[str, Field(min_length=1, pattern=r"^\S+$")]


class Settings(BaseModel):
    """Validated configuration for one application instance."""

    model_config = ConfigDict(
        alias_generator=lambda name: ENV_PREFIX + name.upper(),
        frozen=True,
        extra="forbid",
        hide_input_in_errors=True,
        str_strip_whitespace=True,
        allow_inf_nan=False,
    )

    database_url: SecretStr
    embedding_api_key: SecretStr | None = Field(default=None, alias="API_KEY_EMBEDDING")
    embedding_model_id: ModelId = Field(alias="EMBEDDING_MODEL")
    embedding_provider: ProviderName = Field(alias="EMBEDDING_PROVIDER")
    rewriting_api_key: SecretStr | None = Field(default=None, alias="API_KEY_REWRITING")
    rewriting_model_id: ModelId = Field(alias="REWRITING_MODEL")
    rewriting_provider: ProviderName = Field(alias="REWRITING_PROVIDER")
    generation_api_key: SecretStr | None = Field(default=None, alias="API_KEY_GENERATION")
    generation_model_id: ModelId = Field(alias="GENERATION_MODEL")
    generation_provider: ProviderName = Field(alias="GENERATION_PROVIDER")

    chunk_size_tokens: PositiveInt = 512
    chunk_overlap_tokens: NonNegativeInt = 64
    top_k: PositiveInt = 5
    database_connect_timeout_seconds: PositiveInt = 5
    model_timeout_seconds: PositiveFloat = 30.0
    casual_session_quota_tokens: PositiveInt = 10_000
    registered_session_quota_tokens: PositiveInt = 50_000

    @field_validator("embedding_api_key", "rewriting_api_key", "generation_api_key", mode="before")
    @classmethod
    def treat_blank_api_key_as_missing(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value()
        try:
            url = make_url(raw)
        except (ArgumentError, ValueError):
            raise ValueError("Expected a PostgreSQL connection URL") from None
        if url.drivername not in {"postgresql", "postgresql+psycopg"}:
            raise ValueError("Use postgresql:// or postgresql+psycopg://")
        if not url.host or not url.database or any(char.isspace() for char in raw):
            raise ValueError("Provide a host and database name and percent-encode spaces")
        if url.port is not None and not 1 <= url.port <= 65535:
            raise ValueError("Port must be between 1 and 65535")
        return value

    @model_validator(mode="after")
    def validate_overlap(self) -> "Settings":
        if self.chunk_overlap_tokens >= self.chunk_size_tokens:
            raise ValueError(
                "HCMUTE_CHUNK_OVERLAP_TOKENS must be less than HCMUTE_CHUNK_SIZE_TOKENS"
            )
        return self


def load_settings() -> Settings:
    """Read only application variables, leaving other process settings untouched."""
    setting_names = {field.alias for field in Settings.model_fields.values()}
    values = {
        key: value
        for key, value in os.environ.items()
        if key in setting_names or key.startswith(ENV_PREFIX)
    }
    for old_name, provider_name in LEGACY_PROVIDER_SETTINGS.items():
        if old_name in os.environ:
            values.setdefault(provider_name, os.environ[old_name])
    return Settings.model_validate(values)
