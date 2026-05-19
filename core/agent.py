import os
import logging
from dotenv import load_dotenv

from utils import file_manager
from core import api_clients

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Variable global para mantener la instancia del Agente activo durante la sesión
_active_agent = None

def init_api():
    """Carga las variables de entorno base."""
    dotenv_path = file_manager.get_project_root() / '.env'
    load_dotenv(dotenv_path=dotenv_path)

# Llamada inicial
init_api()

def generate_response(user_input: str) -> str:
    """
    Función principal de enrutamiento agnóstico. 
    Lee qué proveedor está configurado, instancia su cliente específico
    y delega la generación de la respuesta manteniendo la memoria y reglas intactas.
    """
    global _active_agent
    try:
        config = file_manager.load_config()
        user_name = config.get("user_name", "Usuario")
        humor_level = config.get("humor_level", 5)
        api_provider = config.get("api_provider", "gemini").lower()
        
        # Instanciar el agente correcto por primera vez en la sesión
        if _active_agent is None:
            if api_provider == "gemini":
                _active_agent = api_clients.GeminiAgent(user_name, humor_level)
            elif api_provider == "deepseek":
                _active_agent = api_clients.DeepSeekAgent(user_name, humor_level)
            else:
                return f"Señor {user_name}, el proveedor '{api_provider}' no está soportado en mi núcleo actual."
                
        # Delegar la generación al agente seleccionado (Estrategia)
        return _active_agent.generate(user_input)
            
    except ValueError as ve:
        # Errores específicos de credenciales faltantes lanzados por las clases Agent
        logging.error(f"Error de credenciales: {ve}")
        user_name = file_manager.load_config().get("user_name", "Usuario")
        return f"Señor {user_name}, mis credenciales para la API configurada ({api_provider}) no son válidas o están vacías. (Error: {ve})"
        
    except Exception as e:
        # Errores generales de red o timeout
        logging.error(f"Fallo en la comunicación con la API ({file_manager.load_config().get('api_provider')}): {e}")
        user_name = file_manager.load_config().get("user_name", "Usuario")
        return f"Señor {user_name}, mis sistemas de comunicación con los servidores remotos están temporalmente fuera de línea. (Error interno: {e})"
