"""Database schema for locator registry."""

# Schema version for migrations
SCHEMA_VERSION = 1

# SQL schema definition
SCHEMA = """
-- Locators table with versioning
CREATE TABLE IF NOT EXISTS locators (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    uuid TEXT UNIQUE NOT NULL,
    name TEXT NOT NULL,
    locator_type TEXT NOT NULL,
    locator_value TEXT NOT NULL,
    page_name TEXT,
    description TEXT,
    success_count INTEGER DEFAULT 0,
    failure_count INTEGER DEFAULT 1,
    success_rate REAL DEFAULT 0.5,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    is_active BOOLEAN DEFAULT 1,
    version INTEGER DEFAULT 1
);

-- Locator versions table (audit trail for changes)
CREATE TABLE IF NOT EXISTS locator_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    locator_id INTEGER NOT NULL,
    version INTEGER NOT NULL,
    locator_type TEXT NOT NULL,
    locator_value TEXT NOT NULL,
    changed_by TEXT,
    change_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (locator_id) REFERENCES locators(id) ON DELETE CASCADE,
    UNIQUE(locator_id, version)
);

-- Audit trail table
CREATE TABLE IF NOT EXISTS audit_trail (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    locator_id INTEGER,
    action TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT,
    changed_by TEXT,
    reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (locator_id) REFERENCES locators(id) ON DELETE SET NULL
);

-- Transactions log table
CREATE TABLE IF NOT EXISTS transaction_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id TEXT UNIQUE NOT NULL,
    action TEXT NOT NULL,
    locator_id INTEGER,
    status TEXT DEFAULT 'pending',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (locator_id) REFERENCES locators(id) ON DELETE SET NULL
);

-- Registry metadata
CREATE TABLE IF NOT EXISTS registry_metadata (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX IF NOT EXISTS idx_locators_name ON locators(name);
CREATE INDEX IF NOT EXISTS idx_locators_type ON locators(locator_type);
CREATE INDEX IF NOT EXISTS idx_locators_page ON locators(page_name);
CREATE INDEX IF NOT EXISTS idx_locators_active ON locators(is_active);
CREATE INDEX IF NOT EXISTS idx_locator_versions_id ON locator_versions(locator_id);
CREATE INDEX IF NOT EXISTS idx_audit_trail_id ON audit_trail(locator_id);
CREATE INDEX IF NOT EXISTS idx_audit_trail_action ON audit_trail(action);
CREATE INDEX IF NOT EXISTS idx_transaction_log_id ON transaction_log(transaction_id);
CREATE INDEX IF NOT EXISTS idx_transaction_log_status ON transaction_log(status);
"""

# Migration SQL (if schema changes)
MIGRATIONS = {
    1: SCHEMA,
}
