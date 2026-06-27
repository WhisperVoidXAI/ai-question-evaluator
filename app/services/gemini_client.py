from google import genai
from app.core.config import Config

client = genai.Client(
    api_key=Config.GEMINI_API_KEY
)


def call_gemini(prompt: str) -> str:
    """
    Sends prompt to Gemini model and returns raw text response.
    """

    response = client.models.generate_content(
        model=Config.GEMINI_MODEL,
        contents=prompt
    )

    return response.text