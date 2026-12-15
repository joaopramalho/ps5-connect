"""Best-effort metadata from the authenticated account's played-title history."""
from .cloud import title_id


def enrich(ids, user):
    result = {key: {"title_id": key, "name": None, "image": None} for key in ids}
    remaining = set(ids)
    try:
        for offset in range(0, 800, 100):
            if not remaining:
                break
            rows = list(user.title_stats(limit=100, offset=offset, page_size=100))
            for row in rows:
                try:
                    key = title_id(row.title_id)
                except (AttributeError, ValueError, TypeError):
                    continue
                if key in remaining:
                    result[key]["name"] = row.name or None
                    result[key]["image"] = str(row.image_url) if row.image_url else None
                    remaining.remove(key)
            if len(rows) < 100:
                break
    except Exception:
        # Inventory remains useful when optional metadata is unavailable.
        pass
    return list(result.values())
