from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import List


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # App
    APP_ENV: str = "development"
    APP_SECRET_KEY: str = "change-me-in-production"
    LOG_LEVEL: str = "INFO"

    # PostgreSQL
    DATABASE_URL: str = "postgresql+asyncpg://faultline:faultline@localhost:5432/faultline"
    DATABASE_POOL_SIZE: int = 20
    DATABASE_MAX_OVERFLOW: int = 10

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_VELOCITY_DB: int = 1

    # Kafka
    KAFKA_BROKERS: str = "localhost:9092"
    KAFKA_TOPIC_RAW: str = "tx.raw"
    KAFKA_TOPIC_ENRICHED: str = "tx.enriched"
    KAFKA_TOPIC_ALERTS: str = "tx.alerts"
    KAFKA_CONSUMER_GROUP: str = "faultline-scorer"
    KAFKA_SSL_ENABLED: bool = False

    # Neo4j
    NEO4J_URI: str = "bolt://localhost:7687"
    NEO4J_USER: str = "neo4j"
    NEO4J_PASSWORD: str = "faultline-dev"

    # ML Models
    MODEL_VERSION: str = "v1.0.0"
    MODEL_DIR: str = "models/"
    ISOLATION_FOREST_PATH: str = "models/isolation_forest.pkl"
    XGBOOST_PATH: str = "models/xgboost_fraud.pkl"
    SCALER_PATH: str = "models/scaler.pkl"

    # Scoring thresholds
    RISK_THRESHOLD_MEDIUM: int = 25
    RISK_THRESHOLD_HIGH: int = 50
    RISK_THRESHOLD_CRITICAL: int = 75

    # Ensemble weights (persisted into train_meta and used at runtime)
    ENSEMBLE_WEIGHT_RULE: float = 0.35
    ENSEMBLE_WEIGHT_ISO: float = 0.25
    ENSEMBLE_WEIGHT_XGB: float = 0.40

    # Model quality gate
    MODEL_MIN_ACCURACY: float = 0.75

    # Compliance
    CTR_CASH_THRESHOLD_INR: int = 1_000_000
    STR_SCORE_THRESHOLD: int = 75
    CCR_INTERNATIONAL_THRESHOLD_INR: int = 500_000
    FIU_IND_API_URL: str = "https://fiuindia.gov.in/api"
    FIU_IND_API_KEY: str = ""

    # Rule engine
    FATF_BLACKLIST_COUNTRIES: List[str] = ["KP", "IR", "MM", "YE", "SY"]
    SMURFING_DAILY_TX_THRESHOLD: int = 3
    NEAR_CTR_LOWER_BOUND_INR: int = 950_000

    # JWT
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    @field_validator("FATF_BLACKLIST_COUNTRIES", mode="before")
    @classmethod
    def parse_fatf(cls, v) -> List[str]:
        if isinstance(v, list):
            return v
        return [c.strip() for c in v.split(",")]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def parse_cors(cls, v) -> List[str]:
        if isinstance(v, list):
            return v
        return [o.strip() for o in v.split(",")]


settings = Settings()
