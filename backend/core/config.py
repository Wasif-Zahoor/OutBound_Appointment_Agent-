from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    livekit_url: str
    livekit_api_key: str
    livekit_api_secret: str
    openai_api_key: str
    twilio_account_sid: str
    twilio_auth_token: str
    twilio_phone_number: str
    twilio_trunk_sid: str = ""
    livekit_sip_uri: str = ""
    livekit_sip_username: str = ""
    livekit_sip_password: str = ""
    host: str = "0.0.0.0"
    port: int = 5001
    interface_port: int = 5002

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
