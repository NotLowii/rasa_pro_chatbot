#!/bin/bash

export OPENAI_API_KEY="sk-YOUR-ACTUAL-OPENAI-KEY-PASTE-IT-HERE"
# 1. Start the Action Server in the background
echo "Starting Action Server..."
rasa run actions --port 5055 &

# 2. Start the main Rasa Server
# Point it EXACTLY to the model file you uploaded from your computer
echo "Starting main Rasa Server..."
rasa run --enable-api --cors "*" --port $PORT --model models/20260323-091312-watery-soy.tar.gz