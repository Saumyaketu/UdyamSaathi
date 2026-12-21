"""Lightweight SQLite persistence for UdyamSaathi sessions, ledger, and catalog."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import date
from typing import Iterator

from app.config import settings
from app.schemas import CatalogProductOut, LedgerEntryOut, LedgerSummary


@contextmanager
def get_connection() -> Iterator[sqlite3.Connection]:
    conn = sqlite3.connect(settings.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    """Create SQLite tables if they do not exist."""
    with get_connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS unit_economics_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                language TEXT NOT NULL,
                business_type TEXT NOT NULL,
                city_or_region TEXT NOT NULL,
                capital_inr REAL NOT NULL,
                selling_price_inr REAL NOT NULL,
                variable_cost_inr REAL NOT NULL,
                break_even_units INTEGER,
                projected_monthly_profit_inr REAL NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS ledger_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name TEXT NOT NULL,
                category TEXT NOT NULL CHECK (category IN ('sale', 'expense', 'inventory')),
                quantity REAL NOT NULL,
                unit TEXT NOT NULL,
                amount_inr REAL NOT NULL,
                entry_date TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS catalog_products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title_vernacular TEXT NOT NULL,
                title_english TEXT NOT NULL,
                price_inr REAL NOT NULL,
                unit_label TEXT NOT NULL,
                description_vernacular TEXT NOT NULL,
                whatsapp_share_text TEXT NOT NULL,
                image_url TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            );
            """
        )
        # Lightweight migration for existing v0.1 DBs missing image_url
        cols = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(catalog_products)").fetchall()
        }
        if "image_url" not in cols:
            conn.execute("ALTER TABLE catalog_products ADD COLUMN image_url TEXT")


def save_unit_economics_snapshot(
    *,
    language: str,
    business_type: str,
    city_or_region: str,
    capital_inr: float,
    selling_price_inr: float,
    variable_cost_inr: float,
    break_even_units: int | None,
    projected_monthly_profit_inr: float,
) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO unit_economics_snapshots (
                language, business_type, city_or_region, capital_inr,
                selling_price_inr, variable_cost_inr, break_even_units,
                projected_monthly_profit_inr
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                language,
                business_type,
                city_or_region,
                capital_inr,
                selling_price_inr,
                variable_cost_inr,
                break_even_units,
                projected_monthly_profit_inr,
            ),
        )


def add_ledger_entries(entries: list[LedgerEntryOut]) -> list[LedgerEntryOut]:
    saved: list[LedgerEntryOut] = []
    today_iso = date.today().isoformat()
    with get_connection() as conn:
        for entry in entries:
            entry_dt = entry.entry_date or today_iso
            cur = conn.execute(
                """
                INSERT INTO ledger_entries (item_name, category, quantity, unit, amount_inr, entry_date)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    entry.item_name,
                    entry.category,
                    entry.quantity,
                    entry.unit,
                    entry.amount_inr,
                    entry_dt,
                ),
            )
            saved.append(
                entry.model_copy(update={"id": cur.lastrowid, "entry_date": entry_dt})
            )
    return saved


def add_catalog_products(products: list[CatalogProductOut]) -> list[CatalogProductOut]:
    saved: list[CatalogProductOut] = []
    with get_connection() as conn:
        for prod in products:
            cur = conn.execute(
                """
                INSERT INTO catalog_products (
                    title_vernacular, title_english, price_inr,
                    unit_label, description_vernacular, whatsapp_share_text, image_url
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    prod.title_vernacular,
                    prod.title_english,
                    prod.price_inr,
                    prod.unit_label,
                    prod.description_vernacular,
                    prod.whatsapp_share_text,
                    prod.image_url,
                ),
            )
            saved.append(prod.model_copy(update={"id": cur.lastrowid}))
    return saved


def update_catalog_product_image(product_id: int, image_url: str) -> CatalogProductOut | None:
    with get_connection() as conn:
        conn.execute(
            "UPDATE catalog_products SET image_url = ? WHERE id = ?",
            (image_url, product_id),
        )
        row = conn.execute(
            """
            SELECT id, title_vernacular, title_english, price_inr, unit_label,
                   description_vernacular, whatsapp_share_text, image_url
            FROM catalog_products
            WHERE id = ?
            """,
            (product_id,),
        ).fetchone()
    return CatalogProductOut(**dict(row)) if row else None


def _compute_ledger_summary(conn: sqlite3.Connection) -> LedgerSummary:
    agg = conn.execute(
        """
        SELECT
            COALESCE(SUM(CASE WHEN category = 'sale' THEN amount_inr ELSE 0 END), 0) AS total_sales,
            COALESCE(SUM(CASE WHEN category = 'expense' THEN amount_inr ELSE 0 END), 0) AS total_expenses,
            COUNT(*) AS cnt
        FROM ledger_entries
        """
    ).fetchone()
    sales = float(agg["total_sales"])
    expenses = float(agg["total_expenses"])
    return LedgerSummary(
        total_sales_inr=round(sales, 2),
        total_expenses_inr=round(expenses, 2),
        net_cashflow_inr=round(sales - expenses, 2),
        total_items_count=int(agg["cnt"]),
    )


def get_ledger_entries(limit: int = 50) -> tuple[list[LedgerEntryOut], LedgerSummary]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, item_name, category, quantity, unit, amount_inr, entry_date, created_at
            FROM ledger_entries
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        summary = _compute_ledger_summary(conn)

    entries = [LedgerEntryOut(**dict(row)) for row in rows]
    return entries, summary


def get_all_ledger_entries() -> list[LedgerEntryOut]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, item_name, category, quantity, unit, amount_inr, entry_date, created_at
            FROM ledger_entries
            ORDER BY entry_date DESC, id DESC
            """
        ).fetchall()
    return [LedgerEntryOut(**dict(row)) for row in rows]


def update_ledger_entry(
    entry_id: int, updates: dict[str, object]
) -> tuple[LedgerEntryOut | None, LedgerSummary]:
    allowed_fields = {"item_name", "category", "quantity", "unit", "amount_inr", "entry_date"}
    filtered = {k: v for k, v in updates.items() if k in allowed_fields and v is not None}
    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM ledger_entries WHERE id = ?", (entry_id,)
        ).fetchone()
        if not existing:
            return None, _compute_ledger_summary(conn)
        if filtered:
            set_clause = ", ".join(f"{col} = ?" for col in filtered)
            conn.execute(
                f"UPDATE ledger_entries SET {set_clause} WHERE id = ?",
                (*filtered.values(), entry_id),
            )
        row = conn.execute(
            """
            SELECT id, item_name, category, quantity, unit, amount_inr, entry_date, created_at
            FROM ledger_entries
            WHERE id = ?
            """,
            (entry_id,),
        ).fetchone()
        summary = _compute_ledger_summary(conn)
    return (LedgerEntryOut(**dict(row)) if row else None), summary


def delete_ledger_entry(entry_id: int) -> tuple[bool, LedgerSummary]:
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM ledger_entries WHERE id = ?", (entry_id,))
        summary = _compute_ledger_summary(conn)
    return cur.rowcount > 0, summary


def get_catalog_products(limit: int = 20) -> list[CatalogProductOut]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT id, title_vernacular, title_english, price_inr, unit_label,
                   description_vernacular, whatsapp_share_text, image_url
            FROM catalog_products
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
    return [CatalogProductOut(**dict(row)) for row in rows]


def clear_ledger_and_catalog() -> None:
    """Utility to reset demo ledger/catalog rows."""
    with get_connection() as conn:
        conn.execute("DELETE FROM ledger_entries")
        conn.execute("DELETE FROM catalog_products")


def clear_unit_economics_snapshots() -> None:
    """Utility to remove test snapshots."""
    with get_connection() as conn:
        conn.execute("DELETE FROM unit_economics_snapshots")
