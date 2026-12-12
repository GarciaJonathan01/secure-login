"""Delete expired templates from the explicitly configured database."""
from .infrastructure.database import UserRepositoryImpl


if __name__ == "__main__":
    print(f"Expired templates deleted: {UserRepositoryImpl().purge_expired_templates()}")
