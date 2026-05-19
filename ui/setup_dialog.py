import customtkinter as ctk
from dotenv import set_key
from utils.file_manager import get_project_root

class SetupDialog(ctk.CTkToplevel):
    def __init__(self, master=None):
        super().__init__(master)
        
        # Leer el proveedor configurado
        from utils.file_manager import load_config
        config = load_config()
        self.provider = config.get("api_provider", "gemini").upper()
        self.key_name = f"{self.provider}_API_KEY"
        
        self.title("Configuración Inicial - Jhorvix")
        self.geometry("400x350")
        
        # Centrar en pantalla y mantener por encima
        self.attributes("-topmost", True)
        self.resizable(False, False)
        
        self.setup_complete = False
        
        # UI Elements
        self.title_label = ctk.CTkLabel(
            self, 
            text="Bienvenido a Jhorvix.\nPor favor, complete su configuración inicial:", 
            font=("Inter", 14, "bold")
        )
        self.title_label.pack(pady=15, padx=20)
        
        # 1. Campo para el Nombre
        self.name_label = ctk.CTkLabel(self, text="1. ¿Cómo prefiere que lo llame?", font=("Inter", 12))
        self.name_label.pack(pady=(5, 0))
        
        self.name_entry = ctk.CTkEntry(self, width=300, placeholder_text="Ej: Sr. Anderson, Ingeniero, etc.")
        self.name_entry.pack(pady=5)
        
        # Pre-cargar nombre si existe
        current_name = config.get("user_name", "")
        if current_name and current_name not in ["", "Juan", "Usuario"]:
            self.name_entry.insert(0, current_name)
        
        # 2. Campo para API Key
        self.api_label = ctk.CTkLabel(self, text=f"2. Ingrese su {self.key_name}:", font=("Inter", 12))
        self.api_label.pack(pady=(15, 0))
        
        self.entry = ctk.CTkEntry(
            self, 
            width=300, 
            show="*", # Oculta los caracteres por seguridad
            placeholder_text="AIzaSy..."
        )
        self.entry.pack(pady=5)
        
        # Pre-cargar API Key si ya existe
        import os
        from dotenv import load_dotenv
        env_path = get_project_root() / '.env'
        load_dotenv(dotenv_path=env_path)
        current_key = os.getenv(self.key_name)
        if current_key and current_key != "your_api_key_here":
            self.entry.insert(0, current_key)
        
        self.button = ctk.CTkButton(
            self, 
            text="Guardar y Arrancar", 
            command=self.save_setup,
            fg_color="#E65100",
            hover_color="#CC4800"
        )
        self.button.pack(pady=20)
        
        # Bindings
        self.entry.bind("<Return>", lambda e: self.save_setup())
        self.name_entry.bind("<Return>", lambda e: self.save_setup())
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        
    def save_setup(self):
        key = self.entry.get().strip()
        name = self.name_entry.get().strip()
        
        if key and name:
            env_path = get_project_root() / '.env'
            from dotenv import set_key
            # Guardar API Key
            set_key(str(env_path), self.key_name, key)
            
            # Guardar Nombre
            from utils.file_manager import load_config, save_config
            config = load_config()
            config["user_name"] = name
            save_config(config)
            
            self.setup_complete = True
            self.destroy()
            
    def on_close(self):
        """Maneja el evento cuando el usuario cierra la ventana con la X."""
        self.destroy()
