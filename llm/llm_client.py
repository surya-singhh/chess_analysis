from pathlib import Path
import os
from dotenv import load_dotenv
from google import genai

# Load environment variables
load_dotenv()

class LLMClient:
    def __init__(self, model_name: str = "gemini-3-flash-preview"):
        api_key = os.getenv("GEMINI_KEY")
        if not api_key:
            raise RuntimeError("GEMINI_KEY not found in environment")

        self.client = genai.Client(api_key=api_key)
        self.model_name = model_name

        self.prompt_template = Path(
            Path(__file__).resolve().parent.parent / "prompts" / "explain_move.txt"
        ).read_text()

    def build_prompt(self, data: dict) -> str:
        return self.prompt_template.format(**data)

    def explain_move(self, data: dict) -> str:
        prompt = self.build_prompt(data)

        response = self.client.models.generate_content(
            model=self.model_name,
            contents=prompt,
        )

        return response.text