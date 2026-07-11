import os
import json
import logging
from typing import AsyncGenerator
from google import genai
from google.genai import types

logger = logging.getLogger(__name__)

class GeminiLiveEngine:
    def __init__(self):
        # Initializing the modern Google GenAI Client
        self.client = genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))
        # Using the recommended model for low-latency audio processing
        self.model_name = "gemini-2.0-flash-exp" 
        
        self.system_instruction = (
            "You are an interactive, live AI coaching assistant for FitNova sales advisors. "
            "You receive real-time audio from the user. Listen continuously. "
            "Respond instantly via audio using clear, encouraging, and natural spoken language. "
            "Keep answers concise to prevent streaming lag."
        )

    async def connect_session(self) -> AsyncGenerator:
        """
        Creates a persistent bidirectional async connection context for streaming audio chunks.
        """
        config = types.LiveConnectConfig(
            response_modalities=[types.LiveModality.AUDIO],
            system_instruction=types.Content(
                parts=[types.Part.from_text(text=self.system_instruction)]
            ),
            generation_config=types.GenerateContentConfig(
                temperature=0.4,
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Aoede")
                    )
                )
            )
        )
        
        # Open the async live bidirectional stream context window
        async with self.client.aio.live.connect(model=self.model_name, config=config) as session:
            yield session
