"""
Use OpenAI GPT-4o to extract a structured profile from raw resume text.
"""
import json
from openai import AsyncOpenAI
from app.core.config import get_settings

settings = get_settings()

EXTRACTION_SYSTEM_PROMPT = """You are a resume analysis expert. Extract structured information from resume text.
Return ONLY valid JSON matching the exact schema provided. No markdown, no explanation."""

EXTRACTION_USER_PROMPT = """Analyze this resume and return a JSON object with EXACTLY this structure:

{{
  "skills": ["list of technical skills, tools, languages, frameworks"],
  "job_titles": ["current and past job titles from the resume"],
  "target_titles": ["2-4 likely job titles this person would apply for next"],
  "years_experience": <integer, total years of professional experience>,
  "most_recent_title": "<most recent job title as a string>",
  "seniority_level": "<one of: Junior, Mid, Senior, Staff, Principal, Lead, Manager, Director>",
  "summary": "<2-3 sentence professional summary capturing their background and expertise>"
}}

Resume text:
{resume_text}"""


async def extract_profile(raw_text: str) -> dict:
    """
    Call GPT-4o to extract a structured profile from resume text.
    Returns a dict matching the schema above.
    Raises RuntimeError on API failure.
    """
    if not settings.openai_api_key:
        raise RuntimeError("OPENAI_API_KEY is not configured")

    client = AsyncOpenAI(api_key=settings.openai_api_key)

    response = await client.chat.completions.create(
        model=settings.openai_model_parse,
        messages=[
            {"role": "system", "content": EXTRACTION_SYSTEM_PROMPT},
            {
                "role": "user",
                "content": EXTRACTION_USER_PROMPT.format(resume_text=raw_text[:8000]),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.1,
        max_tokens=1000,
    )

    raw_json = response.choices[0].message.content
    try:
        profile = json.loads(raw_json)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"GPT-4o returned invalid JSON: {e}\nRaw: {raw_json}")

    # Normalize fields with defaults
    profile.setdefault("skills", [])
    profile.setdefault("job_titles", [])
    profile.setdefault("target_titles", [])
    profile.setdefault("years_experience", 0)
    profile.setdefault("most_recent_title", "")
    profile.setdefault("seniority_level", "Mid")
    profile.setdefault("summary", "")

    return profile
