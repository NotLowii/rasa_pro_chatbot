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

# 3. Copy project (This now includes your 'models' folder since we edited .dockerignore)
COPY . .

# 4. REMOVED the 'rasa train' line to avoid the license error
# Your local model will be used instead.

# 5. Start the Rasa Server & Action Server using our start script
# This ensures your AI and your Laravel-connected Python code both run.
CMD ["bash", "start.sh"]