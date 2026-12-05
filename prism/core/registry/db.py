"""Database connection and transaction management."""
import sqlite3
import logging
from pathlib import Path
from contextlib import contextmanager
from typing import Optional
import uuid as uuid_module

from prism.core.registry.schema import SCHEMA, SCHEMA_VERSION

logger = logging.getLogger(__name__)


class RegistryDatabase:
    """SQLite database with transaction support."""

    def __init__(self, db_path: str = "Data/locators/locator_registry.db"):
        """Initialize database connection."""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.connection = None
        self._initialize_db()

    def _initialize_db(self):
        """Initialize database and schema."""
        with self.connect() as conn:
            # Enable foreign keys
            conn.execute("PRAGMA foreign_keys = ON")

            # Create schema
            conn.executescript(SCHEMA)

            # Initialize metadata
            conn.execute(
                "INSERT OR IGNORE INTO registry_metadata (key, value) VALUES (?, ?)",
                ("schema_version", str(SCHEMA_VERSION))
            )

            conn.commit()
            logger.info(f"Database initialized at {self.db_path}")

    def connect(self):
        """Get database connection context manager."""
        return DatabaseConnection(self.db_path)

    def begin_transaction(self, transaction_id: Optional[str] = None) -> str:
        """Begin a new transaction and return transaction ID."""
        if not transaction_id:
            transaction_id = str(uuid_module.uuid4())

        with self.connect() as conn:
            conn.execute(
                "INSERT INTO transaction_log (transaction_id, action, status) VALUES (?, ?, ?)",
                (transaction_id, "BEGIN", "pending")
            )
            conn.commit()

        logger.debug(f"Transaction started: {transaction_id}")
        return transaction_id

    def commit_transaction(self, transaction_id: str) -> bool:
        """Commit a transaction."""
        try:
            with self.connect() as conn:
                conn.execute(
                    "UPDATE transaction_log SET status = ?, completed_at = CURRENT_TIMESTAMP WHERE transaction_id = ?",
                    ("committed", transaction_id)
                )
                conn.commit()

            logger.debug(f"Transaction committed: {transaction_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to commit transaction {transaction_id}: {e}")
            return False

    def rollback_transaction(self, transaction_id: str) -> bool:
        """Rollback a transaction."""
        try:
            with self.connect() as conn:
                conn.execute(
                    "UPDATE transaction_log SET status = ?, completed_at = CURRENT_TIMESTAMP WHERE transaction_id = ?",
                    ("rolled_back", transaction_id)
                )
                conn.commit()

            logger.debug(f"Transaction rolled back: {transaction_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to rollback transaction {transaction_id}: {e}")
            return False

    def close(self):
        """Close database connection."""
        if self.connection:
            self.connection.close()
            self.connection = None


class DatabaseConnection:
    """Context manager for database connections."""

    def __init__(self, db_path: Path):
        self.db_path = db_path
        self.conn = None

    def __enter__(self):
        """Enter context: open connection."""
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        self.conn.execute("PRAGMA foreign_keys = ON")
        return self.conn

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Exit context: close connection."""
        if exc_type:
            # Rollback on exception
            if self.conn:
                self.conn.rollback()
                self.conn.close()
            return False

        # Commit if no exception
        if self.conn:
            self.conn.close()

        return True


@contextmanager
def transaction(db: RegistryDatabase, description: str = ""):
    """Context manager for ACID transactions."""
    trans_id = db.begin_transaction()

    try:
        yield trans_id
        db.commit_transaction(trans_id)
        logger.info(f"Transaction successful: {description or trans_id}")

    except Exception as e:
        db.rollback_transaction(trans_id)
        logger.error(f"Transaction failed ({description or trans_id}): {e}")
        raise
