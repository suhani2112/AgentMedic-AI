FROM python:3.12-slim
ENV OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
RUN useradd -m -u 1000 lab
WORKDIR /home/lab
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY field_report.json workspace.html agents.py studio.html latency_report.json training.html cloud.html dashboard.py live.html inspect.html analytics.html theme.css knowledge.py package_agent.py monitor.py app.py engine.py model.py index.html ./
USER lab
EXPOSE 7860
CMD ["sh","-c","exec uvicorn app:app --limit-concurrency 16 --host 0.0.0.0 --port ${PORT:-7860}"]
