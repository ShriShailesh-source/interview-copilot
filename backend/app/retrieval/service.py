from app.database.db import connect

def search(query: str, limit: int = 6, project_id: str | None = None) -> list[dict]:
    words = [w for w in query.split() if len(w) > 1]
    if not words:
        return []
    # Quote user terms to keep malformed FTS syntax from becoming an API error.
    match = ' OR '.join('"' + w.replace('"', '') + '"' for w in words[:16])
    with connect() as db:
        sql = '''SELECT c.id chunk_id,c.document_id,d.name document_name,c.content,c.page,d.project_id,bm25(chunks_fts) rank
                 FROM chunks_fts f JOIN chunks c ON c.id=f.chunk_id JOIN documents d ON d.id=c.document_id
                 WHERE chunks_fts MATCH ?'''
        args: list = [match]
        if project_id:
            sql += ' AND d.project_id=?'; args.append(project_id)
        sql += ' ORDER BY rank LIMIT ?'; args.append(max(1, min(limit, 20)))
        return [dict(r) for r in db.execute(sql, args).fetchall()]
