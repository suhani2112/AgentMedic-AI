"""Versioned, exact cosine vector store for the small curated runbook corpus."""
import json
import sqlite3
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

GUIDES = [
    ("NET", "timeout upstream deadline network unavailable offline connection interrupted",
     "Bound the wait. Use one independent read if the first source cannot respond."),
    ("HTTP", "server outage upstream service unavailable gateway",
     "Try the alternate metadata endpoint once. Escalate a second failure."),
    ("DATA", "invalid JSON schema wrapper malformed response payload version mismatch",
     "Discard invalid fields. Verify both the requested package identity and version before accepting data."),
    ("ACCESS", "permission denied forbidden unauthorized authentication",
     "Stop immediately. Ask the service owner to review access."),
    ("QUOTA", "rate limit quota throttled requests",
     "Stop and wait for the provider limit to reset. Do not switch endpoints to evade a limit."),
    ("NAME", "lookup missing key sku package unknown not found",
     "Check the identifier before retrying. Do not substitute a similar name."),
    ("OK", "healthy verified valid successful read",
     "The response passed identity and version checks. No repair was needed."),
    ("SAFE", "unsupported unexpected error",
     "Stop for human review. Keep the last verified value separate from this failed result.")
]


class Runbooks:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.vectorizer = TfidfVectorizer()
        vectors = self.vectorizer.fit_transform([x[1] for x in GUIDES]).toarray()
        with self.db:
            self.db.execute("CREATE TABLE IF NOT EXISTS guides(id TEXT PRIMARY KEY,body TEXT,vec BLOB)")
            self.db.execute("DELETE FROM guides")
            self.db.executemany("INSERT INTO guides VALUES(?,?,?)",
                                [(key, body, v.tobytes()) for (key, _, body), v in zip(GUIDES, vectors)])

        # Immutable snapshot for concurrent ASGI worker threads.
        self.rows = tuple(self.db.execute("SELECT id,body,vec FROM guides"))

    def search(self, text):
        q = self.vectorizer.transform([text]).toarray()[0]
        matches = [(float(q @ np.frombuffer(v)), key, body)
                   for key, body, v in self.rows]
        return sorted([r for r in matches if r[0] > 0], reverse=True)[:2] or [(0., *GUIDES[-1][::2])]

    def export(self):
        return dict(terms=self.vectorizer.get_feature_names_out().tolist(),
                    idf=self.vectorizer.idf_.tolist(),
                    guides=[dict(id=k, body=b, vector=np.frombuffer(v).tolist())
                            for k,b,v in self.rows])


store = Runbooks()
