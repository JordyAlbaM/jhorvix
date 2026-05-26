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
        
        # Cargar estilo de respuesta del archivo de configuración
        config = file_manager.load_config()
        response_style = config.get("response_style", "brief")
        self.system_prompt = prompter.build_system_prompt(user_name, humor_level, response_style)
    
    @abstractmethod
    def generate(self, user_input: str):
        """Procesa el mensaje del usuario y devuelve la respuesta del LLM (Stream Generator)."""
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

    def generate(self, user_input: str):
        import os
        from PIL import Image
        from core.tools import TODAS_LAS_HERRAMIENTAS
        
        contents = []
        # Buscar si hay una captura de pantalla fresca del usuario
        if os.path.exists("temp_screenshot.png"):
            try:
                img = Image.open("temp_screenshot.png")
                img.load() # Cargar bytes antes de borrar
                contents.append(img)
                os.remove("temp_screenshot.png")
            except Exception as e:
                logging.error(f"Error cargando captura de pantalla: {e}")
        
        contents.append(user_input)

        if self._chat_session is None:
            model = genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                system_instruction=self.system_prompt,
                tools=TODAS_LAS_HERRAMIENTAS
            )
            # enable_automatic_function_calling=True maneja el loop de ejecución local automáticamente
            self._chat_session = model.start_chat(history=[], enable_automatic_function_calling=True)
            
        response = self._chat_session.send_message(contents, stream=True)
        has_yielded = False
        for chunk in response:
            if chunk.text:
                has_yielded = True
                yield chunk.text
        
        if not has_yielded:
            yield f"Señor {self.user_name}, la respuesta de Gemini está vacía."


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
            base_url="https://api.deepseek.com"
        )
        
        # Inicializar el historial de conversación (memoria)
        self.messages = [
            {"role": "system", "content": self.system_prompt}
        ]

    def generate(self, user_input: str):
        self.messages.append({"role": "user", "content": user_input})
        
        from core.tools import DEEPSEEK_TOOLS_SCHEMAS, FUNCIONES_MAPEADAS
        import json
        
        # 1. Primera petición para detectar si requiere llamadas a herramientas
        response = self.client.chat.completions.create(
            model="deepseek-chat",
            messages=self.messages,
            tools=DEEPSEEK_TOOLS_SCHEMAS,
            tool_choice="auto",
            temperature=0.7
        )
        
        message = response.choices[0].message
        
        if message.tool_calls:
            # Agregar la llamada del asistente al historial
            self.messages.append(message)
            
            # Ejecutar las herramientas solicitadas por el modelo
            for tool_call in message.tool_calls:
                func_name = tool_call.function.name
                func_args = json.loads(tool_call.function.arguments)
                
                if func_name in FUNCIONES_MAPEADAS:
                    func_to_call = FUNCIONES_MAPEADAS[func_name]
                    try:
                        result = func_to_call(**func_args)
                    except Exception as e:
                        result = f"Error ejecutando herramienta local: {e}"
                else:
                    result = f"Error: La herramienta '{func_name}' no existe en la base local."
                    
                # Agregar el resultado de la herramienta
                self.messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "name": func_name,
                    "content": result
                })
                
            # Segunda petición: generar el stream final a partir del contexto
            second_response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=self.messages,
                temperature=0.7,
                stream=True
            )
            
            full_reply = ""
            for chunk in second_response:
                if chunk.choices and chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    full_reply += content
                    yield content
                    
            if full_reply:
                self.messages.append({"role": "assistant", "content": full_reply})
            else:
                yield f"Señor {self.user_name}, la respuesta de DeepSeek está vacía."
                
        else:
            # Respuesta directa sin herramientas
            content = message.content or ""
            if content:
                self.messages.append({"role": "assistant", "content": content})
                yield content
            else:
                yield f"Señor {self.user_name}, la respuesta de DeepSeek está vacía."
