from abc import ABC, abstractmethod
import os
import logging
import google.generativeai as genai
from openai import OpenAI

from core import prompter
from utils import file_manager

class BaseAgent(ABC):
    """Interfaz abstracta para los clientes de API de IA."""
    def __init__(self, user_name: str, humor_level: int):
        self.user_name = user_name
        self.humor_level = humor_level
        self.system_prompt = prompter.build_system_prompt(user_name, humor_level)
    
    @abstractmethod
    def generate(self, user_input: str) -> str:
        """Procesa el mensaje del usuario y devuelve la respuesta del LLM."""
        pass


class GeminiAgent(BaseAgent):
    """Implementación para Google Gemini."""
    def __init__(self, user_name: str, humor_level: int):
        super().__init__(user_name, humor_level)
        self._chat_session = None
        
        # Validar y configurar API
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key or api_key == "your_api_key_here":
            raise ValueError("GEMINI_API_KEY no configurada o inválida.")
        genai.configure(api_key=api_key)

    def generate(self, user_input: str) -> str:
        if self._chat_session is None:
            model = genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                system_instruction=self.system_prompt
            )
            self._chat_session = model.start_chat(history=[])
            
        response = self._chat_session.send_message(user_input)
        return response.text if response.text else f"Señor {self.user_name}, la respuesta de Gemini está vacía."


class DeepSeekAgent(BaseAgent):
    """Implementación para DeepSeek usando la librería oficial de OpenAI."""
    def __init__(self, user_name: str, humor_level: int):
        super().__init__(user_name, humor_level)
        
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if not api_key or api_key == "your_api_key_here":
            raise ValueError("DEEPSEEK_API_KEY no configurada o inválida.")
            
        # DeepSeek usa la base de OpenAI con su propia URL
        self.client = OpenAI(
            api_key=api_key, 
            base_url="https://api.deepseek.com/v1"
        )
        
        # Inicializar el historial de conversación (memoria)
        self.messages = [
            {"role": "system", "content": self.system_prompt}
        ]

    def generate(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})
        
        # El modelo 'deepseek-chat' es rápido y equivalente a flash
        response = self.client.chat.completions.create(
            model="deepseek-chat",
            messages=self.messages,
            temperature=0.7 # Equilibrio entre creatividad (humor) y precisión
        )
        
        reply = response.choices[0].message.content
        if reply:
            self.messages.append({"role": "assistant", "content": reply})
            return reply
        else:
            return f"Señor {self.user_name}, la respuesta de DeepSeek está vacía."
