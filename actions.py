import os
import requests
from typing import Any, Text, Dict, List, Optional
from rasa_sdk import Action, Tracker
from rasa_sdk.executor import CollectingDispatcher

try:
    from openai import OpenAI
except Exception:
    OpenAI = None  # OpenAI SDK not available; we'll gracefully fall back.

class ActionProvideRecommendation(Action):
    def name(self) -> Text:
        return "action_provide_recommendation"

    def run(self, dispatcher: CollectingDispatcher,
            tracker: Tracker,
            domain: Dict[Text, Any]) -> List[Dict[Text, Any]]:

        user_id = tracker.sender_id
        laravel_api_url = f"https://mhloucare.site/api/bot/latest-assessment/{user_id}"
        
        # Initialize OpenAI Client (Make sure your API key is in your environment variables)
        api_key = os.environ.get("OPENAI_API_KEY")
        client: Optional["OpenAI"] = None
        if OpenAI and api_key:
            client = OpenAI(api_key=api_key)

        try:
            # 1. Fetch the hard data from your Laravel backend
            response = requests.get(laravel_api_url, timeout=10)
            
            if response.status_code == 200:
                data = response.json()
                severity = data.get("severity")
                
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

                # 2. Use OpenAI to make the response empathetic and natural (if available)
                # We use a strict System Prompt to prevent the AI from playing doctor
                if client:
                    completion = client.chat.completions.create(
                        model=os.environ.get("OPENAI_ACTIONS_MODEL", "gpt-3.5-turbo"),
                        temperature=0.7,
                        messages=[
                            {"role": "system", "content": "You are a warm, empathetic AI mental health assistant for college students. Your job is to deliver the provided recommendation naturally and kindly. DO NOT invent new medical advice. ONLY deliver the core message provided, adding a supportive tone."},
                            {"role": "user", "content": f"The student's symptom severity is '{severity}'. The required core advice you must deliver is: '{core_advice}'. Draft a short, supportive response delivering this exact advice."}
                        ],
                        timeout=10,
                    )
                    # 3. Send the AI-generated empathetic message back to the user
                    ai_generated_message = completion.choices[0].message.content
                    dispatcher.utter_message(text=ai_generated_message)
                else:
                    # Fallback if OpenAI is not configured/available
                    dispatcher.utter_message(text=core_advice)
                
            else:
                dispatcher.utter_message(text="I couldn't find your recent assessment results in the system. Have you completed the test yet?")
                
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
                # This falls back to the OpenAI chitchat logic you already have
                return [] 
                
        except Exception as e:
            print(f"FAQ Error: {e}")
            
        return []
