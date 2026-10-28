import frappe
from perfproof.compat import get_frappe_major_version


def get_redis_connection():
    """Retrieve Redis cache connection across Frappe v14, v15, and v16."""
    cache = getattr(frappe, "cache", None)
    if callable(cache):
        return cache()
    return cache


def get_lock_waits_query() -> str:
    """Return appropriate lock waits SQL query based on database engine and version."""
    return """
        SELECT r.trx_mysql_thread_id AS waiting_conn,
               r.trx_query           AS waiting_sql,
               b.trx_mysql_thread_id AS blocking_conn,
               b.trx_query           AS blocking_sql,
               l.lock_table, l.lock_index, l.lock_mode,
               TIMESTAMPDIFF(MICROSECOND, r.trx_wait_started, NOW(6)) / 1000 AS wait_ms
        FROM information_schema.INNODB_LOCK_WAITS w
        JOIN information_schema.INNODB_TRX r ON r.trx_id = w.requesting_trx_id
        JOIN information_schema.INNODB_TRX b ON b.trx_id = w.blocking_trx_id
        JOIN information_schema.INNODB_LOCKS l ON l.lock_id = w.requested_lock_id;
    """

