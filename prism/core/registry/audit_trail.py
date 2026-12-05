"""Audit trail logging for registry changes."""
import logging
from dataclasses import dataclass
from typing import Optional, List
from datetime import datetime

from prism.core.registry.db import RegistryDatabase

logger = logging.getLogger(__name__)


@dataclass
class AuditEntry:
    """Audit trail entry."""
    id: int
    locator_id: int
    action: str  # INSERT, UPDATE, DELETE
    old_value: Optional[str]
    new_value: Optional[str]
    changed_by: str
    reason: Optional[str]
    created_at: str


class AuditTrail:
    """Audit trail logging for locator changes."""

    def __init__(self, db: RegistryDatabase):
        self.db = db

    def log(
        self,
        locator_id: int,
        action: str,
        old_value: Optional[str] = None,
        new_value: Optional[str] = None,
        changed_by: str = "system",
        reason: Optional[str] = None
    ) -> bool:
        """Log a change to the audit trail."""
        try:
            with self.db.connect() as conn:
                conn.execute(
                    """INSERT INTO audit_trail
                       (locator_id, action, old_value, new_value, changed_by, reason)
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    (locator_id, action, old_value, new_value, changed_by, reason)
                )
                conn.commit()

            logger.debug(f"Audit logged: {action} on locator {locator_id}")
            return True

        except Exception as e:
            logger.error(f"Failed to log audit entry: {e}")
            return False

    def log_insert(
        self,
        locator_id: int,
        new_value: str,
        changed_by: str = "system",
        reason: Optional[str] = None
    ) -> bool:
        """Log a locator insertion."""
        return self.log(
            locator_id,
            "INSERT",
            old_value=None,
            new_value=new_value,
            changed_by=changed_by,
            reason=reason
        )

    def log_update(
        self,
        locator_id: int,
        old_value: str,
        new_value: str,
        changed_by: str = "system",
        reason: Optional[str] = None
    ) -> bool:
        """Log a locator update."""
        return self.log(
            locator_id,
            "UPDATE",
            old_value=old_value,
            new_value=new_value,
            changed_by=changed_by,
            reason=reason
        )

    def log_delete(
        self,
        locator_id: int,
        old_value: str,
        changed_by: str = "system",
        reason: Optional[str] = None
    ) -> bool:
        """Log a locator deletion."""
        return self.log(
            locator_id,
            "DELETE",
            old_value=old_value,
            new_value=None,
            changed_by=changed_by,
            reason=reason
        )

    def get_entries(
        self,
        locator_id: Optional[int] = None,
        action: Optional[str] = None,
        limit: int = 100
    ) -> List[AuditEntry]:
        """Get audit trail entries."""
        try:
            with self.db.connect() as conn:
                query = "SELECT * FROM audit_trail WHERE 1=1"
                params = []

                if locator_id:
                    query += " AND locator_id = ?"
                    params.append(locator_id)

                if action:
                    query += " AND action = ?"
                    params.append(action)

                query += " ORDER BY created_at DESC LIMIT ?"
                params.append(limit)

                cursor = conn.execute(query, params)
                rows = cursor.fetchall()

                entries = [
                    AuditEntry(
                        id=row["id"],
                        locator_id=row["locator_id"],
                        action=row["action"],
                        old_value=row["old_value"],
                        new_value=row["new_value"],
                        changed_by=row["changed_by"],
                        reason=row["reason"],
                        created_at=row["created_at"]
                    )
                    for row in rows
                ]

                return entries

        except Exception as e:
            logger.error(f"Failed to fetch audit entries: {e}")
            return []

    def get_history(self, locator_id: int) -> List[AuditEntry]:
        """Get complete history for a locator."""
        return self.get_entries(locator_id=locator_id, limit=1000)

    def print_report(self, locator_id: Optional[int] = None, limit: int = 50):
        """Print audit trail report."""
        entries = self.get_entries(locator_id=locator_id, limit=limit)

        print("\n" + "=" * 80)
        print("AUDIT TRAIL REPORT")
        print("=" * 80)

        if not entries:
            print("No audit entries found.")
            return

        for entry in entries:
            print(f"\n[{entry.created_at}] {entry.action} (ID: {entry.locator_id})")
            print(f"  By: {entry.changed_by}")
            if entry.reason:
                print(f"  Reason: {entry.reason}")
            if entry.old_value:
                print(f"  Old: {entry.old_value}")
            if entry.new_value:
                print(f"  New: {entry.new_value}")

        print("\n" + "=" * 80)
