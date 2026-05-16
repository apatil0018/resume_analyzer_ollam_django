import json
import logging
import time
import requests
from django.conf import settings

logger = logging.getLogger('analyzer')


class OllamaService:
    """Service class for interacting with Ollama API using phi model."""

    def __init__(self):
        self.base_url = settings.OLLAMA_BASE_URL
        self.model = settings.OLLAMA_MODEL
        self.timeout = 300  # 2 minutes timeout

    def _make_request(self, prompt: str, system_prompt: str = None) -> dict:
        """Make a request to Ollama API."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 0.1,
                "top_p": 0.9,
                "num_predict": 600,
            }
        }

        try:
            response = requests.post(
                f"{self.base_url}/api/chat",
                json=payload,
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            raise Exception(f"Cannot connect to Ollama at {self.base_url}. Make sure Ollama is running.")
        except requests.exceptions.Timeout:
            raise Exception("Ollama request timed out. The model may be loading.")
        except requests.exceptions.HTTPError as e:
            raise Exception(f"Ollama API error: {e.response.text}")

    def check_connection(self) -> bool:
        """Check if Ollama is running and phi model is available."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if resp.status_code == 200:
                models = [m['name'] for m in resp.json().get('models', [])]
                return any(self.model in m for m in models)
            return False
        except Exception:
            return False

    def get_available_models(self) -> list:
        """Get list of available Ollama models."""
        try:
            resp = requests.get(f"{self.base_url}/api/tags", timeout=5)
            if resp.status_code == 200:
                return [m['name'] for m in resp.json().get('models', [])]
        except Exception:
            pass
        return []

    def extract_resume_info(self, resume_text: str) -> dict:
        """Extract structured information from resume text."""
        system_prompt = """You are an expert HR analyst and resume parser. 
Extract structured information from resumes accurately and return ONLY valid JSON."""

        prompt = f"""Parse this resume and extract information. Return ONLY a JSON object with these exact keys:

{{
  "name": "full name or empty string",
  "email": "email or empty string",
  "phone": "phone or empty string",
  "location": "city/country or empty string",
  "current_role": "current job title or empty string",
  "years_of_experience": 0,
  "education": "highest degree and institution",
  "skills": ["skill1", "skill2"],
  "work_history": [
    {{"company": "", "role": "", "duration": "", "highlights": []}}
  ],
  "certifications": [],
  "languages": []
}}

RESUME TEXT:
{resume_text[:1500]}

Return ONLY the JSON object, no explanations."""

        start = time.time()
        response = self._make_request(prompt, system_prompt)
        duration = time.time() - start

        raw_text = response.get('message', {}).get('content', '{}')
        logger.debug(f"Extract info response ({duration:.1f}s): {raw_text[:200]}")

        return self._parse_json_response(raw_text, {
            "name": "", "email": "", "phone": "", "location": "",
            "current_role": "", "years_of_experience": 0,
            "education": "", "skills": [], "work_history": [],
            "certifications": [], "languages": []
        })

    def analyze_resume(self, resume_text: str, job_description: str = None,
                       required_skills: list = None) -> dict:
        """Perform comprehensive resume analysis using phi model."""
        system_prompt = """You are a senior technical recruiter and career expert with 15+ years of experience.
Analyze resumes objectively and provide detailed, actionable feedback.
Always return valid JSON only."""

        job_context = ""
        if job_description:
            job_context = f"\nJOB DESCRIPTION:\n{job_description[:1500]}"
        if required_skills:
            job_context += f"\nREQUIRED SKILLS: {', '.join(required_skills)}"

        prompt = f"""Perform a comprehensive resume analysis and return ONLY a JSON object:

{{
  "overall_score": 75,
  "skills_match_score": 80,
  "experience_score": 70,
  "education_score": 75,
  "strengths": [
    "strength 1 with detail",
    "strength 2 with detail"
  ],
  "weaknesses": [
    "weakness 1 with detail",
    "weakness 2 with detail"
  ],
  "missing_skills": ["skill1", "skill2"],
  "recommendations": [
    "specific recommendation 1",
    "specific recommendation 2",
    "specific recommendation 3"
  ],
  "summary": "2-3 sentence professional summary of the candidate",
  "hiring_recommendation": "yes",
  "experience_level": "mid",
  "key_achievements": ["achievement 1", "achievement 2"],
  "red_flags": [],
  "interview_questions": [
    "Question 1?",
    "Question 2?",
    "Question 3?"
  ]
}}

Scores must be 0-100. hiring_recommendation must be one of: strong_yes, yes, maybe, no, strong_no.
experience_level must be: entry, mid, senior, lead.

RESUME:
{resume_text[:2500]}
{job_context}

Return ONLY the JSON object."""

        start = time.time()
        response = self._make_request(prompt, system_prompt)
        duration = time.time() - start

        raw_text = response.get('message', {}).get('content', '{}')
        logger.info(f"Analysis completed in {duration:.1f}s")

        result = self._parse_json_response(raw_text, {
            "overall_score": 50, "skills_match_score": 50,
            "experience_score": 50, "education_score": 50,
            "strengths": [], "weaknesses": [], "missing_skills": [],
            "recommendations": [], "summary": "Analysis completed.",
            "hiring_recommendation": "maybe", "experience_level": "mid",
            "key_achievements": [], "red_flags": [], "interview_questions": []
        })
        result['_duration'] = duration
        result['_raw'] = raw_text
        return result

    def generate_cover_letter_tips(self, resume_text: str, job_title: str) -> str:
        """Generate cover letter writing tips."""
        prompt = f"""Based on this resume and the job title "{job_title}", 
provide 5 specific tips for writing a compelling cover letter.
Be specific and actionable. Format as a numbered list.

RESUME SUMMARY (first 1000 chars):
{resume_text[:1000]}"""

        response = self._make_request(prompt)
        return response.get('message', {}).get('content', 'Could not generate tips.')

    def _parse_json_response(self, text: str, default: dict) -> dict:
        """Safely parse JSON from LLM response."""
        if not text:
            return default

        # Try to extract JSON from the response
        text = text.strip()

        # Remove markdown code blocks if present
        if '```json' in text:
            text = text.split('```json')[1].split('```')[0].strip()
        elif '```' in text:
            text = text.split('```')[1].split('```')[0].strip()

        # Find JSON object boundaries
        start = text.find('{')
        end = text.rfind('}')
        if start != -1 and end != -1:
            text = text[start:end + 1]

        try:
            parsed = json.loads(text)
            # Merge with defaults for missing keys
            for key, val in default.items():
                if key not in parsed:
                    parsed[key] = val
            return parsed
        except json.JSONDecodeError as e:
            logger.warning(f"JSON parse error: {e}. Text: {text[:200]}")
            return default
