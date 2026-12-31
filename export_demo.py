from pathlib import Path
from dashboard import dashboard

out = Path("site")
out.mkdir(exist_ok=True)
html = dashboard()
(out / "index.html").write_text(html)
(out / "README.md").write_text("""---
title: AgentMedic AI
emoji: 🩺
colorFrom: indigo
colorTo: green
sdk: static
app_file: index.html
---
Live browser metadata checks, local model inference and recorded graph traces. [Source](https://github.com/suhani2112/AgentMedic-AI)
""")
