#!/bin/bash

# 1. Train the model first (Catches the new FAQs from Laravel/GitHub)
echo "Training new model with latest FAQ updates..."
rasa train

# 2. Start the Action Server in the background
echo "Starting Action Server..."
rasa run actions --port 5055 &

# 3. Start the main Rasa Server
echo "Starting main Rasa Server..."
rasa run -m models --enable-api --cors "*" --port $PORT