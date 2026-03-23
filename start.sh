#!/bin/bash

export OPENAI_API_KEY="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"
# 1. Start the Action Server in the background
echo "Starting Action Server..."
rasa run actions --port 5055 &

# 2. Start the main Rasa Server
# Point it EXACTLY to the model file you uploaded from your computer
echo "Starting main Rasa Server..."
rasa run --enable-api --cors "*" --port $PORT --model models/20260323-091312-watery-soy.tar.gz