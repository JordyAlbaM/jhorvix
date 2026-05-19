import threading
import customtkinter as ctk
from ui.components import StatusIndicator
from utils import file_manager
from core.agent import generate_response

class JarvisUI(ctk.CTk):
    """
    Clase principal que maneja la Interfaz Gráfica de Usuario (GUI) de Jarvis.
    Hereda de customtkinter.CTk para un look premium moderno.
    """
    def __init__(self):
        super().__init__()
        
        # 1. Cargar configuración y colores de la memoria
        self.config = file_manager.load_config()
        self.colors = self.config.get("colors", {})
        # Para el HUD sobrescribimos con modo oscuro Iron Man
        self.bg_main = "#1A1A1A"  
        self.bg_card = "#2A2A2A"  
        self.text_main = "#FFFFFF" 
        self.accent_orange = self.colors.get("accent_orange", "#E65100")
        self.window_opacity = 0.85 # Más transparente
        
        # 2. Configuración global HUD (Dark Mode)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # 3. Propiedades HUD
        self.title("Jhorvix HUD")
        self.geometry("450x650")
        self.attributes("-alpha", self.window_opacity)
        self.configure(fg_color=self.bg_main)
        
        # ¡Magia HUD: Sin bordes de Windows nativos!
        self.overrideredirect(True)
        
        # Eventos para poder arrastrar la ventana (ya que no hay barra de título)
        self.bind("<ButtonPress-1>", self._start_move)
        self.bind("<B1-Motion>", self._do_move)
        
        # 4. Configurar el Grid Layout principal (3 filas x 1 columna)
        self.grid_rowconfigure(0, weight=0) # Fila 0: Indicador de estado (fijo)
        self.grid_rowconfigure(1, weight=1) # Fila 1: Historial de chat (expandible)
        self.grid_rowconfigure(2, weight=0) # Fila 2: Input del usuario (fijo al fondo)
        self.grid_columnconfigure(0, weight=1)
        
        # 5. Construir los componentes
        self._build_ui()
        
    def _start_move(self, event):
        """Guarda la posición inicial al hacer clic para arrastrar la ventana."""
        self.x = event.x
        self.y = event.y

    def _do_move(self, event):
        """Mueve la ventana según el arrastre del mouse."""
        deltax = event.x - self.x
        deltay = event.y - self.y
        x = self.winfo_x() + deltax
        y = self.winfo_y() + deltay
        self.geometry(f"+{x}+{y}")
        
    def _build_ui(self):
        # Botón de cerrar HUD personalizado en la esquina superior derecha
        self.close_btn = ctk.CTkButton(
            self, text="×", width=30, height=30, 
            fg_color="transparent", hover_color="#880000", text_color="#FFFFFF",
            font=("Inter", 20), command=self.destroy
        )
        self.close_btn.place(x=410, y=10)
        
        # A) Parte Superior: Indicador de Estado (Reactor Orbe)
        self.indicator = StatusIndicator(self, width=150, height=150)
        self.indicator.grid(row=0, column=0, pady=(20, 10))
        
        # B) Centro: Historial de Conversación (TextBox de solo lectura)
        self.chat_history = ctk.CTkTextbox(
            self, 
            fg_color=self.bg_card, 
            text_color=self.text_main,
            corner_radius=15,
            wrap="word",
            font=("Inter", 14) # Tipografía moderna
        )
        self.chat_history.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")
        
        # Mensaje inicial de bienvenida
        user_name = self.config.get("user_name", "Usuario")
        self.chat_history.insert("0.0", f"Jhorvix: Sistemas en línea. ¿En qué puedo asistirle hoy, Señor {user_name}?\n\n")
        self.chat_history.configure(state="disabled") # Bloquear edición
        
        # Contenedor para el Entry y el Botón
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.grid(row=2, column=0, padx=20, pady=(10, 20), sticky="ew")
        self.input_frame.grid_columnconfigure(0, weight=1)
        
        # C) Parte Inferior: Entrada de Texto (Entry)
        self.entry = ctk.CTkEntry(
            self.input_frame, 
            placeholder_text="Escriba su instrucción...",
            corner_radius=20,
            fg_color=self.bg_card,
            text_color=self.text_main,
            height=40,
            border_width=0
        )
        self.entry.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        
        # Vincular tecla 'Enter' para enviar
        self.entry.bind("<Return>", lambda event: self.enviar_comando())
        
        # D) Botón de Enviar (Naranja Tecnológico)
        self.send_button = ctk.CTkButton(
            self.input_frame,
            text="Consultar",
            font=("Inter", 13, "bold"),
            fg_color=self.accent_orange,
            hover_color="#CC4800", # Naranja un poco más oscuro al pasar el mouse
            text_color="#FFFFFF",
            corner_radius=20,
            height=40,
            width=100,
            command=self.enviar_comando
        )
        self.send_button.grid(row=0, column=1)

    def append_to_chat(self, text: str, newline: bool = True):
        """Método auxiliar para insertar texto en el historial."""
        self.chat_history.configure(state="normal")
        suffix = "\n\n" if newline else ""
        self.chat_history.insert("end", text + suffix)
        self.chat_history.see("end")
        self.chat_history.configure(state="disabled")

    def enviar_comando(self):
        """
        Maneja el evento de enviar texto, integrando la UI con el Cerebro (IA).
        """
        # a) Obtener el texto del usuario
        user_text = self.entry.get().strip()
        if not user_text:
            return
            
        # b) Limpiar la caja de entrada
        self.entry.delete(0, "end")
        
        # c) Insertar en el historial
        self.append_to_chat(f"Tú: {user_text}")
        
        # d) Deshabilitar controles temporalmente
        self.entry.configure(state="disabled")
        self.send_button.configure(state="disabled")
        
        # e) Cambiar color del indicador visual (Orbe a modo procesando)
        self.indicator.set_state(processing=True)
        
        # g) Ejecutar en un hilo secundario para evitar que la UI se congele
        thread = threading.Thread(target=self._process_response_thread, args=(user_text,))
        thread.daemon = True
        thread.start()

    def _process_response_thread(self, user_text: str):
        """Hilo secundario que espera a Gemini."""
        # f) Ejecutar conexión con la IA
        response = generate_response(user_text)
        
        # En Tkinter, las actualizaciones a la UI deben ocurrir en el hilo principal
        self.after(0, self._on_response_received, response)

    def _on_response_received(self, response: str):
        """Actualiza la UI una vez la IA devuelve su respuesta."""
        # Insertar prefijo y empezar el efecto de máquina de escribir
        self.append_to_chat("Jhorvix: ", newline=False)
        self._typewriter_effect(response, 0)
        
    def _typewriter_effect(self, text: str, index: int):
        """Genera un efecto visual de escritura progresiva."""
        chunk_size = 5 # Aumentado de 2 a 5 letras por frame para mayor velocidad
        if index < len(text):
            chunk = text[index:index+chunk_size]
            self.chat_history.configure(state="normal")
            self.chat_history.insert("end", chunk)
            self.chat_history.see("end")
            self.chat_history.configure(state="disabled")
            
            # Llamar recursivamente a gran velocidad (10ms)
            self.after(10, self._typewriter_effect, text, index + chunk_size)
        else:
            # Terminado: añadir saltos de línea finales y habilitar controles
            self.chat_history.configure(state="normal")
            self.chat_history.insert("end", "\n\n")
            self.chat_history.see("end")
            self.chat_history.configure(state="disabled")
            
            # Habilitar controles nuevamente
            self.entry.configure(state="normal")
            self.send_button.configure(state="normal")
            self.indicator.set_state(processing=False)
            self.entry.focus_set()
        
    def run(self):
        """Inicia el bucle principal de la aplicación."""
        self.mainloop()
