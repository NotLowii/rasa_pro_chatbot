FROM python:3.10-slim

ENV MPLCONFIGDIR=/tmp/matplotlib
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# --- UPDATED LINES HERE ---
# 1. Declare the build arguments (Railway passes your dashboard variables here)
ARG RASA_PRO_LICENSE
ARG OPENAI_API_KEY

# 2. Set them as environment variables so the RUN commands can see them
ENV RASA_PRO_LICENSE=$RASA_PRO_LICENSE
ENV OPENAI_API_KEY=$OPENAI_API_KEY
# -----------------------------

# 3. Install build tools
RUN apt-get update && apt-get install -y \
    git \
    build-essential \
    cmake \
    && rm -rf /var/lib/apt/lists/*

# 4. Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 5. Copy project
COPY . .

# 6. Train the model and give it a fixed name
# (This will now successfully read both your License and OpenAI keys!)
RUN rasa train --fixed-model-name capstone_model

# 7. Start the Rasa Server
CMD rasa run --enable-api --cors "*" --port $PORT --model models/capstone_model.tar.gz