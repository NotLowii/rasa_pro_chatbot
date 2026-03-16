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
# Make sure your requirements.txt still contains the Rasa Pro registry URL
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# 3. Copy project files
# IMPORTANT: Train locally (rasa train) and commit the generated .tar.gz 
# inside your models/ folder to Git.
COPY . .

# 4. Start the Rasa Server
# Added --host 0.0.0.0 so Render's internal proxy can route external traffic to the container
# Wrapped in sh -c so Render correctly injects its dynamic $PORT variable
CMD ["sh", "-c", "rasa run --enable-api --cors \"*\" --port ${PORT:-5005} --host 0.0.0.0 --model models/"]