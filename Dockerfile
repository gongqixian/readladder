FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml README.md ./
COPY readladder ./readladder
COPY samples ./samples
RUN pip install --no-cache-dir . && apt-get update && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*
EXPOSE 8770
CMD ["readladder", "serve", "--host", "0.0.0.0", "--port", "8770"]
