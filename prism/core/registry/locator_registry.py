"""Locator registry with versioning and ACID transactions."""
import logging
import json
import uuid as uuid_module
from dataclasses import dataclass
from typing import Optional, List, Dict
from datetime import datetime

from prism.core.registry.db import RegistryDatabase, transaction
from prism.core.registry.audit_trail import AuditTrail

logger = logging.getLogger(__name__)


@dataclass
class LocatorRecord:
    """Locator record."""
    id: int
    uuid: str
    name: str
    locator_type: str
    locator_value: str
    page_name: Optional[str]
    description: Optional[str]
    success_count: int
    failure_count: int
    success_rate: float
    version: int
    is_active: bool
    created_at: str
    updated_at: str


class LocatorRegistry:
    """Manage locators with versioning and audit trails."""

    def __init__(self, db_path: str = "Data/locators/locator_registry.db"):
        self.db = RegistryDatabase(db_path)
        self.audit = AuditTrail(self.db)

    def insert(
        self,
        name: str,
        locator_type: str,
        locator_value: str,
        page_name: Optional[str] = None,
        description: Optional[str] = None,
        changed_by: str = "system",
        reason: Optional[str] = None
    ) -> Optional[int]:
        """Insert a new locator with transaction."""
        locator_uuid = str(uuid_module.uuid4())

        try:
            with transaction(self.db, f"Insert locator {name}"):
                with self.db.connect() as conn:
                    cursor = conn.execute(
                        """INSERT INTO locators
                           (uuid, name, locator_type, locator_value, page_name, description, success_rate)
                           VALUES (?, ?, ?, ?, ?, ?, ?)""",
                        (locator_uuid, name, locator_type, locator_value, page_name, description, 0.5)
                    )

                    locator_id = cursor.lastrowid

                    # Create initial version
                    conn.execute(
                        """INSERT INTO locator_versions
                           (locator_id, version, locator_type, locator_value, changed_by, change_reason)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (locator_id, 1, locator_type, locator_value, changed_by, reason)
                    )

                    conn.commit()

                    # Log to audit trail
                    self.audit.log_insert(
                        locator_id,
                        json.dumps({"type": locator_type, "value": locator_value}),
                        changed_by=changed_by,
                        reason=reason
                    )

                    logger.info(f"Inserted locator: {name} (ID: {locator_id})")
                    return locator_id

        except Exception as e:
            logger.error(f"Failed to insert locator {name}: {e}")
            return None

    def update(
        self,
        locator_id: int,
        locator_type: Optional[str] = None,
        locator_value: Optional[str] = None,
        changed_by: str = "system",
        reason: Optional[str] = None
    ) -> bool:
        """Update locator with new version."""
        try:
            with transaction(self.db, f"Update locator {locator_id}"):
                with self.db.connect() as conn:
                    # Get current version
                    cursor = conn.execute(
                        "SELECT version, locator_type, locator_value FROM locators WHERE id = ?",
                        (locator_id,)
                    )
                    row = cursor.fetchone()

                    if not row:
                        logger.warning(f"Locator not found: {locator_id}")
                        return False

                    old_version = row["version"]
                    new_version = old_version + 1
                    old_type = row["locator_type"]
                    old_value = row["locator_value"]

                    # Update locator
                    new_type = locator_type or old_type
                    new_value = locator_value or old_value

                    conn.execute(
                        "UPDATE locators SET locator_type = ?, locator_value = ?, version = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                        (new_type, new_value, new_version, locator_id)
                    )

                    # Create new version
                    conn.execute(
                        """INSERT INTO locator_versions
                           (locator_id, version, locator_type, locator_value, changed_by, change_reason)
                           VALUES (?, ?, ?, ?, ?, ?)""",
                        (locator_id, new_version, new_type, new_value, changed_by, reason)
                    )

                    conn.commit()

                    # Log to audit trail
                    self.audit.log_update(
                        locator_id,
                        json.dumps({"type": old_type, "value": old_value}),
                        json.dumps({"type": new_type, "value": new_value}),
                        changed_by=changed_by,
                        reason=reason
                    )

                    logger.info(f"Updated locator {locator_id} to version {new_version}")
                    return True

        except Exception as e:
            logger.error(f"Failed to update locator {locator_id}: {e}")
            return False

    def record_success(self, locator_id: int) -> bool:
        """Record successful locator use."""
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(
                    "SELECT success_count, failure_count FROM locators WHERE id = ?",
                    (locator_id,)
                )
                row = cursor.fetchone()

                if not row:
                    return False

                success_count = row["success_count"] + 1
                failure_count = row["failure_count"]
                success_rate = success_count / (success_count + failure_count)

                conn.execute(
                    "UPDATE locators SET success_count = ?, success_rate = ? WHERE id = ?",
                    (success_count, success_rate, locator_id)
                )
                conn.commit()

                return True

        except Exception as e:
            logger.error(f"Failed to record success for locator {locator_id}: {e}")
            return False

    def record_failure(self, locator_id: int) -> bool:
        """Record failed locator use."""
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(
                    "SELECT success_count, failure_count FROM locators WHERE id = ?",
                    (locator_id,)
                )
                row = cursor.fetchone()

                if not row:
                    return False

                success_count = row["success_count"]
                failure_count = row["failure_count"] + 1
                success_rate = success_count / (success_count + failure_count)

                conn.execute(
                    "UPDATE locators SET failure_count = ?, success_rate = ? WHERE id = ?",
                    (failure_count, success_rate, locator_id)
                )
                conn.commit()

                return True

        except Exception as e:
            logger.error(f"Failed to record failure for locator {locator_id}: {e}")
            return False

    def get_by_id(self, locator_id: int) -> Optional[LocatorRecord]:
        """Get locator by ID."""
        try:
            with self.db.connect() as conn:
                cursor = conn.execute("SELECT * FROM locators WHERE id = ? AND is_active = 1", (locator_id,))
                row = cursor.fetchone()

                if not row:
                    return None

                return LocatorRecord(
                    id=row["id"],
                    uuid=row["uuid"],
                    name=row["name"],
                    locator_type=row["locator_type"],
                    locator_value=row["locator_value"],
                    page_name=row["page_name"],
                    description=row["description"],
                    success_count=row["success_count"],
                    failure_count=row["failure_count"],
                    success_rate=row["success_rate"],
                    version=row["version"],
                    is_active=row["is_active"],
                    created_at=row["created_at"],
                    updated_at=row["updated_at"]
                )

        except Exception as e:
            logger.error(f"Failed to get locator {locator_id}: {e}")
            return None

    def get_by_name(self, name: str) -> List[LocatorRecord]:
        """Get locators by name."""
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(
                    "SELECT * FROM locators WHERE name LIKE ? AND is_active = 1 ORDER BY success_rate DESC",
                    (f"%{name}%",)
                )
                rows = cursor.fetchall()

                return [
                    LocatorRecord(
                        id=row["id"],
                        uuid=row["uuid"],
                        name=row["name"],
                        locator_type=row["locator_type"],
                        locator_value=row["locator_value"],
                        page_name=row["page_name"],
                        description=row["description"],
                        success_count=row["success_count"],
                        failure_count=row["failure_count"],
                        success_rate=row["success_rate"],
                        version=row["version"],
                        is_active=row["is_active"],
                        created_at=row["created_at"],
                        updated_at=row["updated_at"]
                    )
                    for row in rows
                ]

        except Exception as e:
            logger.error(f"Failed to get locators by name {name}: {e}")
            return []

    def get_versions(self, locator_id: int) -> List[Dict]:
        """Get all versions of a locator."""
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(
                    "SELECT * FROM locator_versions WHERE locator_id = ? ORDER BY version DESC",
                    (locator_id,)
                )
                rows = cursor.fetchall()

                return [dict(row) for row in rows]

        except Exception as e:
            logger.error(f"Failed to get versions for locator {locator_id}: {e}")
            return []

    def get_stats(self) -> Dict:
        """Get registry statistics."""
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(
                    """SELECT
                       COUNT(*) as total,
                       SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) as active,
                       AVG(success_rate) as avg_success_rate,
                       MAX(success_rate) as max_success_rate,
                       MIN(success_rate) as min_success_rate
                       FROM locators"""
                )
                row = cursor.fetchone()

                return dict(row)

        except Exception as e:
            logger.error(f"Failed to get registry stats: {e}")
            return {}
