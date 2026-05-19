import json
import logging
from pathlib import Path

# Configuración básica de logging para registro de errores
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_project_root() -> Path:
    """
    Devuelve la ruta absoluta al directorio raíz del proyecto.
    Utiliza pathlib.Path de forma agnóstica al sistema operativo.
    """
    # __file__ es utils/file_manager.py
    # .parent es utils/
    # .parent.parent es la raíz del proyecto
    return Path(__file__).resolve().parent.parent

def get_config_path() -> Path:
    """
    Devuelve la ruta absoluta al archivo config.json.
    """
    return get_project_root() / 'config.json'

def get_default_config() -> dict:
    """
    Devuelve la configuración por defecto en caso de fallo.
    """
    return {
        "user_name": "Juan",
        "theme": "light",
        "colors": {
            "bg_main": "#F5F5F5",
            "bg_card": "#FFFFFF",
            "accent_orange": "#E65100",
            "text_main": "#333333"
        },
        "humor_level": 5,
        "window_opacity": 0.95
    }

def load_config() -> dict:
    """
    Lee el archivo config.json desde la raíz utilizando paths seguros.
    Maneja excepciones y devuelve un diccionario por defecto si falla.
    """
    config_path = get_config_path()
    
    if not config_path.exists():
        logging.warning(f"No se encontró config.json en {config_path}. Cargando valores por defecto.")
        return get_default_config()
    
    try:
        with config_path.open('r', encoding='utf-8') as f:
            return json.load(f)
    except json.JSONDecodeError as e:
        logging.error(f"El archivo config.json está corrupto (Error JSON: {e}). Cargando valores por defecto.")
        return get_default_config()
    except Exception as e:
        logging.error(f"Error inesperado al leer config.json: {e}. Cargando valores por defecto.")
        return get_default_config()

def save_config(config_data: dict) -> bool:
    """
    Recibe un diccionario y lo escribe de forma organizada en config.json.
    Devuelve True si la operación fue exitosa, False en caso contrario.
    """
    config_path = get_config_path()
    
    try:
        with config_path.open('w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=4, ensure_ascii=False)
        return True
    except Exception as e:
        logging.error(f"Error al guardar config.json: {e}")
        return False
