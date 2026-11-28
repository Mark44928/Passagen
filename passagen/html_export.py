"""HTML export — a static page that exactly mirrors the vault entries."""

from __future__ import annotations

import html


def export_html(entries: list[dict], title: str = "Passagen vault") -> str:
    rows = []
    for e in entries:
        rows.append(
            "<tr><td>{}</td><td>{}</td><td>{}</td><td>{}</td><td>{}</td></tr>".format(
                html.escape(e.get("title", "")),
                html.escape(e.get("username", "")),
                html.escape(e.get("password", "")),
                html.escape(e.get("url", "")),
                html.escape(e.get("notes", "")),
            )
        )
    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        f"<title>{html.escape(title)}</title>\n"
        "<style>body{font-family:system-ui,sans-serif;background:#0C1F17;color:#C9E4CE;padding:2rem}"
        "table{border-collapse:collapse;width:100%}td,th{border:1px solid #1b3a2a;padding:.5rem;text-align:left}"
        "th{background:#122A1F;color:#7BD88F}h1{color:#7BD88F}</style>\n</head>\n<body>\n"
        f"<h1>{html.escape(title)}</h1>\n"
        f"<p>{len(entries)} entries · exported {__import__('datetime').datetime.now().isoformat(timespec='seconds')}</p>\n"
        "<table><tr><th>Title</th><th>Username</th><th>Password</th><th>URL</th><th>Notes</th></tr>\n"
        + "\n".join(rows)
        + "\n</table>\n</body>\n</html>\n"
    )