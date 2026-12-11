from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict

DEV_JWT_SECRET = "dev-only-insecure-jwt-secret-change-me-0123456789"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AllergyGuard API"
    environment: str = "development"

    database_url: str = "postgresql+psycopg://allergyguard:allergyguard@localhost:5432/allergyguard"

    jwt_secret: str = DEV_JWT_SECRET
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24

    cors_origins: str = "http://localhost:5173,http://localhost:4173,http://localhost:8080"

    seed_demo_data: bool = True

    # AI provider: OpenRouter (OpenAI-compatible Chat Completions API). Empty key = deterministic fallbacks.
    llm_provider: str = "openrouter"
    openrouter_enabled: bool = True
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"
    openrouter_model: str = "openrouter/free"
    openrouter_vision_model: str = ""
    openrouter_timeout_seconds: float = 12.0
    openrouter_explanation_timeout_seconds: float = 4.0
    openrouter_ocr_timeout_seconds: float = 6.0
    openrouter_vision_timeout_seconds: float = 12.0
    openrouter_max_input_chars: int = 8000
    openrouter_rate_limit_per_minute: int = 15
    openrouter_breaker_threshold: int = 3
    openrouter_breaker_cooldown_seconds: int = 60
    openrouter_site_url: str = ""
    openrouter_app_name: str = "AllergyGuard"
    openrouter_daily_limit: int = 45  # buffer below OpenRouter's 50 RPD free-tier cap
    openrouter_free_only: bool = True
    ocr_ai_confidence_threshold: float = 0.30
    use_llm_explanations_by_default: bool = False

    # Knowledge base changes need a second person to approve (four-eyes). Set false only for a
    # single-administrator deployment.
    knowledge_require_second_reviewer: bool = True

    # Ingredient normalization: RapidFuzz similarity (0-100) needed to accept a fuzzy match for a whole
    # ingredient name / a single word, the minimum length fuzzy matching applies to, and the lead the
    # best candidate needs over the second best (otherwise the match is ambiguous and not used).
    fuzzy_phrase_threshold: float = 90
    fuzzy_word_threshold: float = 88
    fuzzy_min_length: int = 5
    fuzzy_margin: float = 3

    # Semantic ingredient matching: optional SentenceTransformer (e.g. all-MiniLM-L6-v2) with
    # built-in NumPy TF-IDF n-gram fallback. Semantic similarity never overrides deterministic rules.
    semantic_enabled: bool = True
    semantic_backend: str = "auto"  # "auto" | "sentence_transformers" | "tfidf_ngram"
    semantic_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    semantic_threshold: float = 0.62
    semantic_candidate_threshold: float = 0.25
    semantic_margin: float = 0.03

    # Evidence freshness: older records still show allergens as present, but are not used to rule
    # allergens out. Restaurant recipes: days since staff last verified them. Product database
    # entries: days since the entry was last updated.
    restaurant_record_max_age_days: int = 365
    # Open Food Facts response cache (seconds; 0 disables). Failures are never cached.
    off_cache_ttl_seconds: int = 6 * 3600
    off_not_found_ttl_seconds: int = 600
    off_search_ttl_seconds: int = 3600
    # Work done after the response (unresolved-ingredient queue, review queue). "inline" runs it
    # before responding (tests, debugging).
    background_inline: bool = False
    background_workers: int = 2
    # At most this many photo-processing jobs (OCR, barcode, recognition) run at once per worker.
    # Photo jobs run at once; 0 = one per CPU core (measured: each OCR job then uses one core; see
    # docs/PERFORMANCE.md).
    max_concurrent_image_jobs: int = 0
    image_job_wait_seconds: int = 30
    # Failed-login throttling per email address and client.
    login_max_failures: int = 5
    login_lockout_minutes: int = 15
    product_record_max_age_days: int = 1095

    # Application-level rate limiting & trusted proxy handling
    rate_limit_enabled: bool = True
    rate_limit_analysis_per_minute: int = 30
    rate_limit_heavy_per_minute: int = 12
    rate_limit_lookup_per_minute: int = 60
    trusted_proxy_ips: str = ""

    # Optional Redis shared state (leave empty for single-worker in-process mode)
    redis_url: str = ""
    redis_key_prefix: str = "ag:"

    # External product pages (Stage 3). Manufacturer pages are fetched only from approved domains.
    # Zero-budget web discovery uses self-hosted SearXNG (no paid API key required).
    manufacturer_pages_enabled: bool = True
    web_search_enabled: bool = True
    web_search_provider: str = "searxng"  # "searxng" | "disabled" | ""
    searxng_base_url: str = ""  # e.g. http://searxng:8080 or http://localhost:8888
    web_search_timeout: float = 8.0
    web_search_max_results: int = 8
    web_search_cache_ttl_seconds: int = 3600
    web_page_max_bytes: int = 1_000_000
    web_timeout_seconds: float = 8.0

    # External sources (Open Food Facts, manufacturer pages, web search): a source that is down is
    # retried with exponential backoff, and after repeated failures its circuit opens: it is not
    # called for a cool-down period, so analyses don't wait on timeouts (app/sources/base.py).
    source_max_attempts: int = 2  # 1 = no retry
    source_backoff_seconds: float = 0.3  # before the 2nd attempt; doubles each time, plus jitter
    source_breaker_threshold: int = 5  # consecutive failed calls that open the circuit
    source_breaker_cooldown_seconds: int = 60

    # Packaged-food pipeline
    off_base_url: str = "https://world.openfoodfacts.org"
    off_user_agent: str = "AllergyGuard/0.1 (allergen information app)"
    off_timeout_seconds: float = 8.0
    max_upload_mb: int = 10
    max_total_upload_mb: int = 25
    tesseract_cmd: str = ""  # empty = use `tesseract` on PATH

    # Parallel packaged-food pipeline concurrency & timeouts
    barcode_concurrency_limit: int = 3
    ocr_concurrency_limit: int = 2
    product_lookup_concurrency_limit: int = 4
    vision_concurrency_limit: int = 2
    barcode_timeout_seconds: float = 5.0
    ocr_timeout_seconds: float = 15.0
    product_lookup_timeout_seconds: float = 10.0
    vision_timeout_seconds: float = 25.0

    # Vision provider strategy: "openrouter" | "local_http" | "disabled"
    # Local vision models (e.g. SmolVLM2-2.2B-Instruct or Qwen2.5-VL-3B-Instruct) run in an optional
    # external inference service so FastAPI workers never load heavy weights per process.
    vision_provider: str = "openrouter"
    local_vision_service_url: str = ""
    local_vision_model: str = "HuggingFaceTB/SmolVLM2-2.2B-Instruct"

    # Automatic ingredient image discovery & local cache
    image_discovery_enabled: bool = True
    image_provider_priority: str = "openverse,wikimedia"
    image_discovery_timeout: float = 10.0
    image_max_download_size_mb: int = 5
    image_cache_enabled: bool = True
    image_storage_dir: str = "storage/ingredient_images"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.environment == "production" and settings.jwt_secret == DEV_JWT_SECRET:
        raise RuntimeError("Set JWT_SECRET before running in production.")
    return settings
