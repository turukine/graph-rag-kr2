FROM python:3.12-slim
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends build-essential cmake ninja-build libgomp1 && rm -rf /var/lib/apt/lists/*
ENV CMAKE_BUILD_PARALLEL_LEVEL=2 BIND_ADDRESS=0.0.0.0 PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY *.py corpus.jsonl ./
RUN python index_movies.py
EXPOSE 8765
CMD ["python", "server.py"]
