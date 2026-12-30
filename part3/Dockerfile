# The researcher in a container. bubblewrap makes the inner locked box for AI-written tools.
FROM python:3.13-slim
RUN apt-get update && apt-get install -y --no-install-recommends bubblewrap && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py run_tests.sh ./
COPY tools tools
COPY tests tests
RUN useradd --create-home researcher && mkdir -p data runs && chown -R researcher /app
USER researcher
ENV PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 PYTHON=python
ENTRYPOINT ["python"]
CMD ["agent.py"]
