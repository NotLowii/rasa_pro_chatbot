# ACC Care AI Chatbot

ACC Care is a Rasa-based mental health support chatbot for Abuyog Community College students. It is designed to provide empathetic peer-support style responses, answer questions about the ACC Care app, guide students toward PHQ-9 and GAD-7 assessments, and connect students with ACC Guidance Office support when needed.

## Features

- Answers questions about the ACC Care app purpose, benefits, and creator.
- Provides short, supportive responses for mental health and emotional well-being concerns.
- Redirects students to the in-app Assessment button for official PHQ-9 and GAD-7 tests.
- Fetches recent assessment results from a Laravel backend and gives recommendation-based guidance.
- Uses OpenAI-powered rephrasing through Rasa Pro for warmer multilingual responses.
- Includes safety messaging for self-harm, suicide, or threats of harm.
- Supports admin-managed FAQ knowledge for guidance office hours and assessment location.

## Tech Stack

- Python 3.10
- Rasa Pro
- Rasa SDK
- OpenAI API
- Requests
- Docker

## Project Structure

```text
.
|-- actions.py                 # Main custom Rasa action logic
|-- actions/                   # Secondary action module placeholder
|-- config.yml                 # Rasa pipeline and policies
|-- credentials.yml            # Channel credentials
|-- domain.yml                 # Intents, actions, and bot responses
|-- endpoints.yml              # Action server, tracker, NLG, and model group config
|-- Dockerfile                 # Container build and run configuration
|-- requirements.txt           # Python dependencies
`-- data/
    |-- admin_knowledge.yml    # Admin FAQ examples and responses
    |-- flows.yml             # Rasa Pro flows
    |-- nlu.yml               # NLU training examples
    |-- patterns.yml          # Conversation pattern flows
    |-- rules.yml             # Rule-based conversation paths
    `-- prompts/system.j2     # System prompt for assistant behavior
```

## Requirements

- Python 3.10
- Rasa Pro license
- OpenAI API key
- Optional: Docker, if deploying as a container

## Environment Variables

Create a `.env` file or configure these variables in your hosting platform:

```env
RASA_PRO_LICENSE=your_rasa_pro_license
OPENAI_API_KEY=your_openai_api_key
ACTION_SERVER_URL=http://localhost:5055/webhook
LARAVEL_BOT_BASE_URL=https://mhloucare.site/api/bot
OPENAI_ACTIONS_MODEL=gpt-3.5-turbo
```

Notes:

- `ACTION_SERVER_URL` is used by `endpoints.yml` to connect Rasa to the custom action server.
- `LARAVEL_BOT_BASE_URL` is used by `action_provide_recommendation` to fetch assessment results.
- `OPENAI_ACTIONS_MODEL` is optional. If it is not set, the custom action defaults to `gpt-3.5-turbo`.

## Local Setup

1. Create and activate a virtual environment:

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

2. Install dependencies:

```powershell
pip install --upgrade pip
pip install -r requirements.txt
```

3. Train the assistant:

```powershell
rasa train
```

4. Start the action server in one terminal:

```powershell
rasa run actions --actions actions
```

5. Start the Rasa server in another terminal:

```powershell
rasa run --enable-api --cors "*" --port 5005
```

6. Test in the shell:

```powershell
rasa shell
```

## Docker Usage

Build the image:

```powershell
docker build `
  --build-arg RASA_PRO_LICENSE=your_rasa_pro_license `
  --build-arg OPENAI_API_KEY=your_openai_api_key `
  -t acc-care-chatbot .
```

Run the container:

```powershell
docker run --env-file .env -p 5005:5005 acc-care-chatbot
```

The Dockerfile trains a fixed model named `capstone_model` during build and starts the Rasa API server using:

```powershell
rasa run --enable-api --cors "*" --port $PORT --model models/capstone_model.tar.gz
```

For local Docker runs, set `PORT=5005` in your environment or hosting configuration.

## Important Bot Behavior

The assistant is intentionally limited to:

- Mental health and emotional well-being support
- PHQ-9 and GAD-7 assessment guidance
- ACC Guidance Office information
- ACC Care app information

For out-of-domain questions, the bot should politely refuse and redirect to supported topics. For self-harm, suicide, or violence concerns, it gives an immediate safety warning with emergency and crisis hotline information.

## Guidance Office Information

Abuyog Community College Guidance Office:

- Address: Brgy. Guintagbucan, Abuyog, Philippines, 6510
- Adviser: JOEL D. COMALING, Dev.Ed.D.
- Office days: Monday to Thursday
- Office hours: 7:00 AM to 6:00 PM

## Assessment Recommendation Flow

The `action_provide_recommendation` custom action:

1. Reads the sender ID, metadata, or slots to identify the student.
2. Fetches the student's latest assessment from the Laravel backend.
3. Optionally fetches assessment history to detect recent trends.
4. Selects advice based on severity level.
5. Uses OpenAI, when configured, to rewrite the advice in the same language as the user's message.
6. Falls back to plain recommendation text if OpenAI is unavailable.

## Training Data

Core NLU examples are stored in `data/nlu.yml`. Admin-managed FAQ examples and responses are stored in `data/admin_knowledge.yml`. Rules and flows are stored in `data/rules.yml`, `data/flows.yml`, and `data/patterns.yml`.

After editing training data, retrain the assistant:

```powershell
rasa train
```

## Disclaimer

ACC Care is an AI support assistant, not a doctor or licensed counselor. It should not provide diagnoses or medical treatment. Students in immediate danger should call emergency services or contact the appropriate crisis hotline right away.
