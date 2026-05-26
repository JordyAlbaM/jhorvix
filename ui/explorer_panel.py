import os
import customtkinter as ctk

class HUDExplorerPanel(ctk.CTkFrame):
    """
    Panel holográfico de explorador de archivos personalizado para Jhorvix.
    Muestra directorios y permite la navegación visual táctil o guiada por voz.
    """
    
    def __init__(self, master, bg_color="#1E1E1E", accent_color="#E65100", **kwargs):
        super().__init__(master, fg_color=bg_color, corner_radius=15, border_width=1, border_color="#333333", **kwargs)
        self.bg_color = bg_color
        self.accent_color = accent_color
        self.current_path = os.path.expanduser("~") # Inicia en el directorio del usuario
        
        # Layout de 2 filas: 0 Barra de dirección/acción, 1 Lista de archivos
        self.grid_rowconfigure(1, weight=1)
        self.grid_columnconfigure(0, weight=1)
        
        # 1. Barra superior
        self.header_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.header_frame.grid(row=0, column=0, sticky="ew", padx=15, pady=(15, 10))
        self.header_frame.grid_columnconfigure(1, weight=1)
        
        self.back_btn = ctk.CTkButton(
            self.header_frame, text="↩ Subir", width=70, height=32,
            fg_color=self.accent_color, hover_color="#CC4800",
            text_color="#FFFFFF", font=("Inter", 12, "bold"),
            corner_radius=8, command=self.go_up
        )
        self.back_btn.grid(row=0, column=0, padx=(0, 10))
        
        self.path_entry = ctk.CTkEntry(
            self.header_frame, height=32, fg_color="#121212",
            text_color="#FFFFFF", border_width=1, border_color="#444444",
            font=("Consolas", 12), corner_radius=8
        )
        self.path_entry.grid(row=0, column=1, sticky="ew")
        self.path_entry.bind("<Return>", lambda event: self.navigate_to(self.path_entry.get()))
        
        # 2. Contenedor de archivos (Scrollable)
        self.scroll_frame = ctk.CTkScrollableFrame(
            self, fg_color="#141414", corner_radius=10,
            border_width=1, border_color="#2E2E2E"
        )
        self.scroll_frame.grid(row=1, column=0, sticky="nsew", padx=15, pady=(0, 15))
        self.scroll_frame.grid_columnconfigure(0, weight=1)
        
        # Cargar los archivos inicialmente
        self.load_directory()
        
    def navigate_to(self, path: str):
        """Navega a un directorio específico de forma segura."""
        path = os.path.abspath(path.strip().strip('"\''))
        if os.path.isdir(path):
            self.current_path = path
            self.load_directory()
            
            # Disparar barrido láser de escaneo en la UI principal
            if hasattr(self.master, "trigger_fullscreen_scan_effect"):
                self.master.trigger_fullscreen_scan_effect()
        else:
            self.path_entry.delete(0, "end")
            self.path_entry.insert(0, f"Ruta inválida: {path}")
            
    def go_up(self):
        """Sube un nivel en la jerarquía de directorios."""
        parent = os.path.dirname(self.current_path)
        if parent != self.current_path:
            self.navigate_to(parent)
            
    def load_directory(self):
        """Lee el directorio actual y repinta los botones con animación."""
        # Limpiar elementos anteriores
        for widget in self.scroll_frame.winfo_children():
            widget.destroy()
            
        self.path_entry.delete(0, "end")
        self.path_entry.insert(0, self.current_path)
        
        try:
            items = os.listdir(self.current_path)
            
            # Filtrar carpetas y archivos para ordenar
            folders = []
            files = []
            for item in items:
                full_path = os.path.join(self.current_path, item)
                try:
                    if os.path.isdir(full_path):
                        folders.append(item)
                    else:
                        files.append(item)
                except Exception:
                    pass # Omitir archivos rotos o bloqueados del listado básico
                    
            folders.sort()
            files.sort()
            
            row = 0
            
            # Pintar carpetas en cian neón
            for folder in folders:
                btn = ctk.CTkButton(
                    self.scroll_frame, text=f"📁  {folder}", 
                    anchor="w", fg_color="transparent",
                    text_color="#00E5FF", hover_color="#2A2A2A",
                    font=("Inter", 13), height=32,
                    corner_radius=6,
                    command=lambda f=folder: self.navigate_to(os.path.join(self.current_path, f))
                )
                btn.grid(row=row, column=0, sticky="ew", padx=5, pady=2)
                row += 1
                
            # Pintar archivos en blanco
            for file in files:
                btn = ctk.CTkButton(
                    self.scroll_frame, text=f"📄  {file}", 
                    anchor="w", fg_color="transparent",
                    text_color="#E0E0E0", hover_color="#2A2A2A",
                    font=("Inter", 13), height=32,
                    corner_radius=6,
                    command=lambda f=file: self.open_file(os.path.join(self.current_path, f))
                )
                btn.grid(row=row, column=0, sticky="ew", padx=5, pady=2)
                row += 1
                
            if row == 0:
                lbl = ctk.CTkLabel(
                    self.scroll_frame, text="[ Carpeta Vacía ]",
                    text_color="#888888", font=("Inter", 13, "italic")
                )
                lbl.grid(row=0, column=0, pady=20)
                
        except PermissionError:
            lbl = ctk.CTkLabel(
                self.scroll_frame, text="Acceso Denegado (Permiso Insuficiente)",
                text_color="#FF5252", font=("Inter", 14, "bold")
            )
            lbl.grid(row=0, column=0, pady=30)
        except Exception as e:
            lbl = ctk.CTkLabel(
                self.scroll_frame, text=f"Error leyendo directorio: {e}",
                text_color="#FF5252", font=("Inter", 12)
            )
            lbl.grid(row=0, column=0, pady=30)
            
    def open_file(self, file_path: str):
        """Abre un archivo local usando la acción predeterminada de Windows."""
        try:
            os.startfile(file_path)
            # Notificar por voz
            if hasattr(self.master, "speaker"):
                self.master.speaker.speak(f"Abriendo el archivo {os.path.basename(file_path)}, señor.")
        except Exception as e:
            if hasattr(self.master, "speaker"):
                self.master.speaker.speak(f"Fallo al abrir el archivo. {e}")
