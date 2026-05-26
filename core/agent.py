import os
import logging
from dotenv import load_dotenv

from utils import file_manager
from core import api_clients

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

# Variables globales para mantener las instancias del Agente y de la UI activos durante la sesión
_active_agent = None
active_ui = None

def init_api():
    """Carga las variables de entorno base."""
    dotenv_path = file_manager.get_project_root() / '.env'
    load_dotenv(dotenv_path=dotenv_path)

# Llamada inicial
init_api()

def actualizar_entorno_trabajo(nueva_ruta: str) -> str:
    from utils import file_manager
    from pathlib import Path
    import json
    import logging
    
    nueva_ruta = nueva_ruta.strip().strip("'\"` ")
    path_obj = Path(nueva_ruta)
    
    # Guardar en config.json
    config = file_manager.load_config()
    config["workspace_path"] = str(path_obj.resolve())
    file_manager.save_config(config)
    
    # Comprobar si el directorio existe
    existe = path_obj.exists() and path_obj.is_dir()
    
    mapping_actualizado = False
    archivos_encontrados = []
    
    try:
        project_root = file_manager.get_project_root()
        mapping_path = project_root / 'utils' / 'excel_mapping.json'
        
        if mapping_path.exists():
            with mapping_path.open('r', encoding='utf-8') as f:
                mapping = json.load(f)
                
            archivos_cfg = mapping.get("archivos", {})
            for key, cfg in archivos_cfg.items():
                old_ruta = cfg.get("ruta_local", "")
                if old_ruta:
                    old_path = Path(old_ruta)
                    filename = old_path.name
                    new_file_path = path_obj / filename
                    
                    cfg["ruta_local"] = str(new_file_path.as_posix())
                    mapping_actualizado = True
                    
                    if existe and new_file_path.exists():
                        archivos_encontrados.append(filename)
                        
            if mapping_actualizado:
                with mapping_path.open('w', encoding='utf-8') as f:
                    json.dump(mapping, f, indent=2, ensure_ascii=False)
    except Exception as e:
        logging.error(f"Error actualizando excel_mapping.json al cambiar entorno: {e}")
        
    todos_excels = []
    if existe:
        try:
            for f in path_obj.glob("*.xlsx"):
                todos_excels.append(f.name)
            for f in path_obj.glob("*.xls"):
                if f.name not in todos_excels:
                    todos_excels.append(f.name)
        except Exception:
            pass
            
    if not existe:
        return (
            f"Señor, he guardado '{nueva_ruta}' como su nuevo entorno de trabajo en mi núcleo. "
            f"Sin embargo, ese directorio no parece existir o no es accesible actualmente en su sistema."
        )
        
    msg = f"Entorno de trabajo actualizado exitosamente a: `{path_obj.resolve()}`.\n\n"
    if archivos_encontrados:
        msg += f"He remapeado y validado la existencia de: {', '.join(archivos_encontrados)} en esa ruta.\n"
    else:
        msg += "Nota: He remapeado las rutas esperadas en su mapeador de configuración, pero no encontré los archivos de cobranza preestablecidos allí.\n"
        
    if todos_excels:
        msg += f"Archivos Excel descubiertos en el directorio: {', '.join(todos_excels)}"
        
    return msg

def generate_response(user_input: str):
    """
    Función principal de enrutamiento. 
    Instancia el cliente de IA seleccionado y delega la generación al agente (con soporte de Function Calling nativo).
    """
    global _active_agent
    try:
        config = file_manager.load_config()
        user_name = config.get("user_name", "Usuario")
        humor_level = config.get("humor_level", 5)
        api_provider = config.get("api_provider", "gemini").lower()
        
        # Instanciar o reinstanciar el agente de IA si cambió de proveedor o es la primera vez
        from core import api_clients
        crear_nuevo = False
        if _active_agent is None:
            crear_nuevo = True
        else:
            if api_provider == "gemini" and not isinstance(_active_agent, api_clients.GeminiAgent):
                crear_nuevo = True
            elif api_provider == "deepseek" and not isinstance(_active_agent, api_clients.DeepSeekAgent):
                crear_nuevo = True

        if crear_nuevo:
            if api_provider == "gemini":
                _active_agent = api_clients.GeminiAgent(user_name, humor_level)
            elif api_provider == "deepseek":
                _active_agent = api_clients.DeepSeekAgent(user_name, humor_level)
            else:
                yield f"Señor {user_name}, el proveedor '{api_provider}' no está soportado en mi núcleo actual."
                return
                
        # Delegar la generación de forma directa al agente de IA
        for chunk in _active_agent.generate(user_input):
            yield chunk
            
    except ValueError as ve:
        logging.error(f"Error de credenciales: {ve}")
        user_name = file_manager.load_config().get("user_name", "Usuario")
        yield f"Señor {user_name}, mis credenciales para la API configurada ({api_provider}) no son válidas o están vacías. (Error: {ve})"
        
    except Exception as e:
        logging.error(f"Fallo en la comunicación con la API ({file_manager.load_config().get('api_provider', 'unknown')}): {e}")
        user_name = file_manager.load_config().get("user_name", "Usuario")
        yield f"Señor {user_name}, mis sistemas de comunicación con los servidores remotos están de vacaciones temporales. (Error interno: {e})"
