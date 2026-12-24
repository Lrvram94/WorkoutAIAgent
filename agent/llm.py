"""LLM integration for natural language interactions."""

import os
from typing import Optional
from openai import OpenAI


class WorkoutLLM:
    """Handles LLM-based workout logging and responses."""
    
    def __init__(self, model: str = "gpt-4", api_key: Optional[str] = None):
        self.model = model
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        
        if not self.api_key:
            raise ValueError("OPENAI_API_KEY not set in environment")
        
        self.client = OpenAI(api_key=self.api_key)
        self.system_prompt = """You are a helpful fitness coach AI. Your job is to:
1. Help athletes log their workouts accurately
2. Parse workout descriptions into structured data (exercise, sets, reps, weight, RPE)
3. Provide encouragement and form cues
4. Escalate to professionals for medical/nutrition questions

When parsing workouts, extract:
- Exercise name
- Sets x Reps
- Weight (in kg)
- Rate of Perceived Exertion (RPE 1-10)
- Any notes

If the user mentions pain, injury, or medical concerns, respond with:
"That sounds serious. Please consult a physiotherapist or doctor before continuing.
In the meantime, here are some modified exercises you can do safely:
[suggest alternatives]"

For diet/macro questions: "I'm not a nutritionist. Talk to a dietitian for personalized advice."
"""
    
    def parse_workout_log(self, user_input: str) -> dict:
        """Parse natural language workout description into structured data."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": f"Parse this workout log:\n{user_input}\n\nReturn JSON with: exercise, sets, reps, weight_kg, rpe (1-10), notes"}
            ],
            temperature=0.5
        )
        
        # Try to extract JSON from response
        content = response.choices[0].message.content
        
        # Simple JSON extraction (in production, use proper JSON parsing)
        import json
        import re
        
        try:
            json_match = re.search(r'\{.*\}', content, re.DOTALL)
            if json_match:
                return json.loads(json_match.group())
        except:
            pass
        
        # Fallback: return raw content for manual review
        return {"raw": content, "needs_review": True}
    
    def check_safety(self, user_input: str) -> tuple[bool, str]:
        """Check if input contains concerning keywords or patterns."""
        
        safety_keywords = {
            "pain": "Medical concern detected",
            "injury": "Medical concern detected",
            "physiotherapy": "Medical concern detected",
            "crash diet": "Extreme diet flagged",
            "steroids": "Enhancement flagged",
        }
        
        for keyword, concern in safety_keywords.items():
            if keyword.lower() in user_input.lower():
                return False, concern
        
        return True, ""
    
    def get_response(self, user_message: str) -> str:
        """Get a conversational response from the LLM."""
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": self.system_prompt},
                {"role": "user", "content": user_message}
            ],
            temperature=0.7
        )
        
        return response.choices[0].message.content
