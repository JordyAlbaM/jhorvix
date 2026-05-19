import os
import customtkinter as ctk
from dotenv import load_dotenv
from utils.file_manager import get_project_root, load_config
from ui.main_window import JarvisUI
from ui.setup_dialog import SetupDialog

def needs_setup():
    """Verifica si falta la API Key o el nombre del usuario para obligar el Setup."""
    env_path = get_project_root() / '.env'
    load_dotenv(dotenv_path=env_path)
    
    config = load_config()
    
    # 1. Verificar API Key
    provider = config.get("api_provider", "gemini").upper()
    key_name = f"{provider}_API_KEY"
    key = os.getenv(key_name)
    api_invalid = not key or key == "your_api_key_here"
    
    # 2. Verificar Nombre (si es el por defecto, pedimos configurarlo)
    name = config.get("user_name", "")
    name_invalid = name in ["", "Juan", "Usuario"]
    
    return api_invalid or name_invalid

def run_app():
    # Si falta configuración, abrir el asistente
    if needs_setup():
        root = ctk.CTk()
        root.withdraw() # Oculta la ventana base temporal
        
        dialog = SetupDialog(root)
        root.wait_window(dialog)
        
        # Si el usuario cerró el diálogo sin guardar, salimos
        if not dialog.setup_complete:
            print("Configuración inicial requerida. Cerrando aplicación...")
            root.destroy()
            return
            
        root.destroy() # Destruir la ventana base temporal para arrancar limpios
        
    # Arrancar la interfaz principal
    app = JarvisUI()
    app.run()

if __name__ == "__main__":
    run_app()
