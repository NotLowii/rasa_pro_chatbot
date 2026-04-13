import os
import requests
from typing import Any, Text, Dict, List, Optional
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

try:
    from openai import OpenAI
except Exception:
    OpenAI = None  # OpenAI SDK not available; we'll gracefully fall back.


SEVERITY_RANK = {
    "Minimal": 0,
    "Mild": 1,
    "Moderate": 2,
    "Moderately Severe": 3,
    "Severe": 4,
}


class ActionProvideRecommendation(Action):
    def name(self) -> Text:
        return "action_provide_recommendation"

    def _fetch_json(self, url: Text) -> Optional[Any]:
        try:
            response = requests.get(url, timeout=10)
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            print(f"Fetch error for {url}: {e}")
        return None

    def _read_nested(self, data: Any, path: List[Text]) -> Optional[Any]:
        value = data
        for key in path:
            if not isinstance(value, dict):
                return None
            value = value.get(key)
        return value

    def _candidate_user_ids(self, tracker: Tracker) -> List[Text]:
        candidates: List[Text] = []

        sender_id = (tracker.sender_id or "").strip()
        if sender_id:
            candidates.append(sender_id)

        latest = tracker.latest_message or {}
        metadata = latest.get("metadata") or {}

        metadata_paths = [
            ["user_id"],
            ["student_id"],
            ["uid"],
            ["id"],
            ["user", "id"],
            ["student", "id"],
            ["auth", "user_id"],
        ]

        for path in metadata_paths:
            value = self._read_nested(metadata, path)
            if value is None:
                continue
            text = str(value).strip()
            if text and text not in candidates:
                candidates.append(text)

        for slot_name in ["user_id", "student_id", "auth_user_id"]:
            slot_val = tracker.get_slot(slot_name)
            if slot_val is None:
                continue
            text = str(slot_val).strip()
            if text and text not in candidates:
                candidates.append(text)

        return candidates

    def _extract_history(self, payload: Any) -> List[Dict[Text, Any]]:
        if payload is None:
            return []

        if isinstance(payload, list):
            records = payload
        elif isinstance(payload, dict):
            records = []
            for key in ["history", "assessments", "data", "results"]:
                value = payload.get(key)
                if isinstance(value, list):
                    records = value
                    break
            if not records and ("severity" in payload or "created_at" in payload):
                records = [payload]
        else:
            records = []

        cleaned: List[Dict[Text, Any]] = []
        for item in records:
            if not isinstance(item, dict):
                continue
            cleaned.append({
                "severity": item.get("severity"),
                "date": item.get("created_at") or item.get("assessed_at") or item.get("date"),
                "phq9_score": item.get("phq9_score"),
                "gad7_score": item.get("gad7_score"),
                "score": item.get("score") or item.get("total_score"),
            })

        return cleaned[:5]

    def _history_summary(self, history: List[Dict[Text, Any]], latest_severity: Optional[Text]) -> Text:
        if not history:
            return "No history data available."

        severities = [h.get("severity") for h in history if h.get("severity")]
        if len(severities) < 2:
            return f"Only one assessment found. Latest severity: {latest_severity or 'Unknown'}."

        latest = severities[0]
        previous = severities[1]
        latest_rank = SEVERITY_RANK.get(latest, -1)
        previous_rank = SEVERITY_RANK.get(previous, -1)

        trend = "stable"
        if latest_rank > previous_rank:
            trend = "worsening"
        elif latest_rank < previous_rank:
            trend = "improving"

        return (
            f"Recent trend: {trend}. "
            f"Latest severity: {latest or 'Unknown'}. Previous severity: {previous or 'Unknown'}."
        )

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        user_ids = self._candidate_user_ids(tracker)
        # Grab the user's exact message so OpenAI knows what language to reply in
        user_message = tracker.latest_message.get('text', '')

        base_url = os.environ.get("LARAVEL_BOT_BASE_URL", "https://mhloucare.site/api/bot").rstrip("/")
        
        # Initialize OpenAI Client
        api_key = os.environ.get("OPENAI_API_KEY")
        client: Optional["OpenAI"] = None
        if OpenAI and api_key:
            client = OpenAI(api_key=api_key)

        try:
            # 1. Fetch latest assessment by trying multiple user-id candidates.
            data = None
            matched_user_id: Optional[Text] = None
            for uid in user_ids:
                latest_url = f"{base_url}/latest-assessment/{uid}"
                current = self._fetch_json(latest_url)
                if current:
                    data = current
                    matched_user_id = uid
                    break

            if data:
                severity = data.get("severity")

                history: List[Dict[Text, Any]] = []
                if matched_user_id:
                    history_urls = [
                        f"{base_url}/assessment-history/{matched_user_id}",
                        f"{base_url}/history/{matched_user_id}",
                        f"{base_url}/assessments/{matched_user_id}",
                    ]
                    for history_url in history_urls:
                        payload = self._fetch_json(history_url)
                        history = self._extract_history(payload)
                        if history:
                            break
                history_summary = self._history_summary(history, severity)
                
                # Default safety text if none is found
                core_advice = "Please visit the Guidance Office for support."
                
                if severity in ["Severe", "Moderately Severe"]:
                    core_advice = data.get("recommendation_text", "Urgent: Please visit the Guidance Office immediately for a consultation.")
                elif severity == "Moderate":
                    core_advice = "I recommend reaching out to the school counselor this week to talk things through, and try to practice some mindfulness exercises."
                elif severity == "Mild":
                    core_advice = "Make sure you are taking breaks, getting enough sleep, and talking to friends."
                else:
                    core_advice = "Keep up your current healthy routines!"

                if history and len(history) >= 2:
                    core_advice = f"{core_advice} Based on your recent results trend, keep monitoring your mood weekly and seek guidance early if symptoms increase."

                # 2. Use OpenAI to make the response empathetic and natural (if available)
                if client:
                    completion = client.chat.completions.create(
                        model=os.environ.get("OPENAI_ACTIONS_MODEL", "gpt-3.5-turbo"),
                        temperature=0.7,
                        messages=[
                            {
                                "role": "system", 
                                "content": (
                                    "You are ACC Care, a warm and empathetic mental health assistant for Abuyog Community College students. "
                                    "Your job is to deliver the provided recommendation naturally and kindly, based on latest assessment and history trend context when available. "
                                    "DO NOT invent diagnosis or medical treatment. ONLY deliver the core message provided, adding a supportive tone and practical tips. "
                                    "CRITICAL LANGUAGE RULE: You MUST translate and deliver this recommendation in the EXACT SAME LANGUAGE as the user's most recent message. "
                                    "If the user spoke Tagalog, reply in Tagalog. If Cebuano, reply in Cebuano. If Waray, reply in Waray. "
                                    "CRITICAL CLOSING RULE: End your response immediately after delivering the advice. "
                                    "YOU ARE STRICTLY FORBIDDEN from asking any follow-up questions like 'Is there anything else I can help with?' or 'How can I assist you today?'."
                                )
                            },
                            {
                                "role": "user", 
                                "content": (
                                    f"The user just said: '{user_message}'. \n\n"
                                    f"The student's latest symptom severity is '{severity}'.\n"
                                    f"History summary: {history_summary}\n"
                                    f"The required core advice you must deliver is: '{core_advice}'. "
                                    "Draft a short, supportive response delivering this exact advice matching the user's language."
                                )
                            }
                        ],
                        timeout=10,
                    )
                    # 3. Send the AI-generated empathetic message back to the user
                    ai_generated_message = completion.choices[0].message.content
                    dispatcher.utter_message(text=ai_generated_message)
                else:
                    # Fallback if OpenAI is not configured/available
                    fallback_text = core_advice
                    if history:
                        fallback_text = f"{core_advice} {history_summary}"
                    dispatcher.utter_message(text=fallback_text)
                
            else:
                dispatcher.utter_message(
                    text=(
                        "I couldn't find your recent assessment results in the system. "
                        "Please make sure you are logged in with the same account you used for the assessment, then try again."
                    )
                )
                
        except Exception as e:
            print(f"Error: {e}")
            dispatcher.utter_message(text="I'm having trouble connecting to the system right now. Please try again later, or reach out to the school counselor directly if you need immediate support.")

        return []

class ActionFaqSearch(Action):
    def name(self) -> Text:
        return "action_faq_search"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        user_message = tracker.latest_message.get('text')
        laravel_url = "https://mhloucare.site/api/bot/faq-search"
        
        try:
            # Ask Laravel if there is a match for the student's question
            response = requests.get(laravel_url, params={'text': user_message}, timeout=10)
            
            if response.status_code == 200:
                answer = response.json().get('answer')
                if answer:
                    dispatcher.utter_message(text=answer)
                else:
                    return []
            else:
                # If Laravel doesn't have the answer, use the default AI rephraser
                return [] 
                
        except Exception as e:
            print(f"FAQ Error: {e}")
            
        return []
