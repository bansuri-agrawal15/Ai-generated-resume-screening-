from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    mongodb_url: str
    database_name: str = "ai_resume_screening"
    frontend_origin: str = ""
    frontend_origins: str = "http://localhost:3000,http://localhost:5173"

    secret_key: str
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30

    # LLM configuration (backend-only)
    llm_api_key: str = ""
    gemini_api_key: str = ""
    llm_model: str = "gemini-4-hydrogen"
    llm_api_base: str = "https://generativelanguage.googleapis.com/v1beta"
    llm_timeout_seconds: float = 25.0

    # Optional Sentence Transformer semantic similarity
    enable_sentence_transformers: bool = False
    sentence_transformer_model: str = "all-MiniLM-L6-v2"

    # Optional spaCy NLP supplementation (off by default)
    enable_spacy_extraction: bool = False
    spacy_model: str = "en_core_web_sm"

    # Optional JD extraction suggestions (off by default; never alters scoring until saved)
    enable_jd_extraction: bool = False

    # Upload limits
    max_upload_size_mb: int = 5

    # Configurable explainable scoring weights
    weight_required_skills: float = 0.50
    weight_preferred_skills: float = 0.15
    weight_experience: float = 0.20
    weight_education: float = 0.05
    weight_semantic: float = 0.10

    # Configurable recommendation band thresholds (decision-support only)
    band_strong_min: float = 85.0
    band_good_min: float = 70.0
    band_moderate_min: float = 55.0

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def allowed_origins(self) -> list[str]:
        raw = [self.frontend_origin, *self.frontend_origins.split(",")]
        seen: set[str] = set()
        origins: list[str] = []
        for origin in raw:
            cleaned = origin.strip().rstrip("/")
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                origins.append(cleaned)
        return origins

    @property
    def resolved_llm_api_key(self) -> str:
        return (self.llm_api_key or self.gemini_api_key or "").strip()

    @property
    def scoring_weights(self) -> dict[str, float]:
        raw = {
            "required_skills": max(0.0, float(self.weight_required_skills)),
            "preferred_skills": max(0.0, float(self.weight_preferred_skills)),
            "experience": max(0.0, float(self.weight_experience)),
            "education": max(0.0, float(self.weight_education)),
            "semantic": max(0.0, float(self.weight_semantic)),
        }
        total = sum(raw.values())
        if total <= 0:
            return {
                "required_skills": 0.50,
                "preferred_skills": 0.15,
                "experience": 0.20,
                "education": 0.05,
                "semantic": 0.10,
            }
        return {k: v / total for k, v in raw.items()}


settings = Settings()
