from app.core.config import get_settings
from app.db.migrate import migrate
from app.db.session import SessionLocal, engine
from app.seed.indian_seed import seed_indian_platform
from app.seed.knowledge_seed import seed_knowledge
from app.seed.seed import seed_allergens, seed_demo

import app.models  # noqa: F401  (register all models on Base.metadata)


def init_db() -> None:
    migrate(engine)  # Alembic: create, upgrade, or adopt a database made before migrations existed
    with SessionLocal() as db:
        seed_allergens(db)
        seed_knowledge(db)
        seed_indian_platform(db)
        settings = get_settings()
        if settings.seed_demo_data and settings.environment != "production":
            seed_demo(db)
