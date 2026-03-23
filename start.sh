#!/bin/bash
# Start ONLY the main Rasa Server. No actions. No OpenAI keys.
echo "Starting main Rasa Server..."
rasa run --enable-api --cors "*" --port $PORT --model models/20260323-091312-watery-soy.tar.gz