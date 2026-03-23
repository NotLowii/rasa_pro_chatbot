FROM python:3.10-slim

ENV MPLCONFIGDIR=/tmp/matplotlib
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# 1. Install build tools
RUN apt-get update && apt-get install -y \
    git \
    build-essential \
    cmake \
    && rm -rf /var/lib/apt/lists/*

# 2. Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 3. Copy project files
COPY . .

# 4. Auto-Train the model during Railway's build phase
# We give it a fixed name ("capstone_model") so the server knows exactly what to load.
RUN rasa train --fixed-model-name capstone_model

# 5. Start ONLY the main Rasa Server
# This bypasses start.sh entirely and prevents the Action Server from eating up your memory!
CMD rasa run --enable-api --cors "*" --port $PORT --model models/capstone_model.tar.gz