"""Application code root.

Layout:
    core/      — GTK app + window, lifecycle, async runner
    models/    — Tortoise ORM models (persisted state)
    services/  — high-level orchestration (db, mail sync, account manager)
    sdk/       — low-level protocol clients (IMAP, SMTP, OAuth)
    utils/     — small cross-cutting helpers (paths, formatting, etc.)
"""
