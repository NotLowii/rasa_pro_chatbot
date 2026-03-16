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

# 3. Copy project
COPY . .

# 4. Train the model and give it a fixed name
RUN rasa train --fixed-model-name capstone_model

# 5. Start the Rasa Server
# We explicitly point to the model we just created
CMD rasa run --enable-api --cors "*" --port $PORT --model models/capstone_model.tar.gz