import threading
import customtkinter as ctk
from ui.components import StatusIndicator
from utils import file_manager
from core.agent import generate_response
from core.speaker import JhorvixSpeaker
from core.listener import JhorvixListener
from ui.explorer_panel import HUDExplorerPanel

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
        self.setup_in_progress = ("response_style" not in self.config)
        
        # 2. Configuración global HUD (Dark Mode)
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        # 3. Propiedades HUD
        self.title("Jhorvix HUD")
        
        # Color de transparencia clave (chromakey) para quitar el fondo
        self.transparent_key = "#000001"
        self.attributes("-transparentcolor", self.transparent_key)
        self.configure(fg_color=self.transparent_key)
        
        # Centrar Jhorvix en el medio de la pantalla
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        width, height = 350, 350
        x = (screen_w - width) // 2
        y = (screen_h - height) // 2
        self.geometry(f"{width}x{height}+{x}+{y}")
        
        # Mantener el widget flotante por encima de todas las aplicaciones
        self.attributes("-topmost", True)
        
        self.attributes("-alpha", 0.0) # Inicia invisible (Fade-In)
        
        # ¡Magia HUD: Sin bordes de Windows nativos!
        self.overrideredirect(True)
        
        # Eventos para poder arrastrar la ventana (ya que no hay barra de título)
        self.bind("<ButtonPress-1>", self._start_move)
        self.bind("<B1-Motion>", self._do_move)
        
        # Inicializar módulos nativos de Windows
        self.speaker = JhorvixSpeaker()
        import core.agent
        core.agent.active_ui = self
        
        self.active_state = False
        self.explorer_visible = False
        
        self.listener = JhorvixListener(
            on_clap_callback=lambda: self.after(0, self._on_clap_detected),
            on_command_callback=lambda text: self.after(0, self._on_command_heard, text)
        )
        self.listener.set_active_state(False)
        
        # 4. Configurar el Grid Layout principal (3 filas x 1 columna)
        self.grid_rowconfigure(0, weight=0) # Fila 0: Indicador de estado (fijo)
        self.grid_rowconfigure(1, weight=1) # Fila 1: Historial de chat (expandible)
        self.grid_rowconfigure(2, weight=0) # Fila 2: Input del usuario (fijo al fondo)
        self.grid_columnconfigure(0, weight=1)
        
        # 5. Construir los componentes
        self._build_ui()
        
        # 6. Modo Widget y Animación de inicio
        self.ui_visible = False
        self.bind("<Control-l>", self._toggle_ui)
        self.bind("<Control-L>", self._toggle_ui)
        self.after(200, self._fade_in)
        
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
        # Botón de cerrar HUD personalizado (Responsive)
        self.close_btn = ctk.CTkButton(
            self, text="×", width=30, height=30, 
            fg_color="transparent", hover_color="#880000", text_color="#FFFFFF",
            font=("Inter", 20), command=self.destroy
        )
        self.close_btn.place(relx=1.0, x=-40, y=10)
        self.close_btn.place_forget() # Oculto al iniciar en Widget Mode
        
        # A) Parte Superior: Indicador de Estado (Reactor Orbe)
        self.indicator = StatusIndicator(self, width=330, height=330)
        self.indicator.grid(row=0, column=0, pady=(10, 10))
        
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
        self.chat_history.grid_remove() # Oculto en Modo Widget
        
        # Contenedor para el Entry y el Botón
        self.input_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.input_frame.grid(row=2, column=0, padx=20, pady=(10, 20), sticky="ew")
        self.input_frame.grid_columnconfigure(0, weight=1)
        self.input_frame.grid_remove() # Oculto en Modo Widget
        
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
        
        # D) Botón de Micrófono
        self.mic_button = ctk.CTkButton(
            self.input_frame,
            text="🎙",
            font=("Inter", 18),
            fg_color="#333333",
            hover_color="#555555",
            text_color="#FFFFFF",
            corner_radius=20,
            height=40,
            width=40,
            command=self.activar_microfono
        )
        self.mic_button.grid(row=0, column=1, padx=(0, 5))
        
        # E) Botón de Enviar (Naranja Tecnológico)
        self.send_button = ctk.CTkButton(
            self.input_frame,
            text="Consultar",
            font=("Inter", 13, "bold"),
            fg_color=self.accent_orange,
            hover_color="#CC4800",
            text_color="#FFFFFF",
            corner_radius=20,
            height=40,
            width=80,
            command=self.enviar_comando
        )
        self.send_button.grid(row=0, column=2)
        
        # F) Panel del Explorador de Archivos HUD
        self.explorer_panel = HUDExplorerPanel(self)
        self.explorer_panel.grid(row=0, column=1, rowspan=3, sticky="nsew", padx=(10, 20), pady=20)
        self.explorer_panel.grid_remove() # Oculto al iniciar

    def _fade_in(self):
        """Aumenta gradualmente la opacidad de la ventana al iniciar."""
        current = self.attributes("-alpha")
        if current < self.window_opacity:
            self.attributes("-alpha", min(self.window_opacity, current + 0.05))
            self.after(30, self._fade_in)
        else:
            self._welcome_sequence()
            
    def _welcome_sequence(self):
        """Genera el saludo auditivo y en texto si es el primer inicio, o inicia durmiendo."""
        user_name = self.config.get("user_name", "Usuario")
        
        if self.setup_in_progress:
            # Expandir la interfaz a pantalla de chat automáticamente
            self.after(500, self._toggle_ui)
            
            # Forzar estado activo para configurar
            self.active_state = True
            self.listener.set_active_state(True)
            self.indicator.set_sleeping(False)
            self.entry.configure(state="normal")
            self.send_button.configure(state="normal")
            self.mic_button.configure(state="normal")
            
            frase = (
                f"Sistemas en línea, señor {user_name}. Detecto que es nuestro primer inicio. "
                "Por favor, configure mi matriz de voz. ¿Prefiere que mis respuestas habituales sean breves y concisas, "
                "o prefiere explicaciones detalladas? (Por favor, responda escribiendo 'breve' o 'detallado' a continuación)."
            )
            self.chat_history.configure(state="normal")
            self.chat_history.delete("0.0", "end")
            self.chat_history.insert("0.0", f"Jhorvix: {frase}\n\n")
            self.chat_history.configure(state="disabled")
            
            # Avisar por audio de forma asíncrona
            self.speaker.speak(frase)
        else:
            # Si no es setup, iniciar durmiendo en silencio
            self.indicator.set_sleeping(True)
            
            # Deshabilitar controles inicialmente (excepto entrada de texto para despertar por chat)
            self.entry.configure(state="normal")
            self.send_button.configure(state="normal")
            self.mic_button.configure(state="disabled")
            
            # Mensaje sutil en el historial de chat
            self.chat_history.configure(state="normal")
            self.chat_history.delete("0.0", "end")
            self.chat_history.insert("0.0", "Jhorvix: Sistemas en modo de espera pasiva.\nUse doble aplauso o diga 'Jhorvix' para activarme.\n\n")
            self.chat_history.configure(state="disabled")

    def animate_geometry(self, start_w, start_h, end_w, end_h, steps=10, current_step=0, callback=None):
        """Anima suavemente el cambio de dimensiones de la ventana centrándola."""
        screen_w = self.winfo_screenwidth()
        screen_h = self.winfo_screenheight()
        
        t = current_step / steps
        w = int(start_w + (end_w - start_w) * t)
        h = int(start_h + (end_h - start_h) * t)
        
        x = (screen_w - w) // 2
        y = (screen_h - h) // 2
        self.geometry(f"{w}x{h}+{x}+{y}")
        
        if current_step < steps:
            self.after(10, lambda: self.animate_geometry(start_w, start_h, end_w, end_h, steps, current_step + 1, callback))
        else:
            if callback:
                callback()

    def _toggle_ui(self, event=None):
        """Alterna entre el Modo Widget y el Modo Chat completo al presionar Ctrl+L con animación."""
        if self.ui_visible:
            # Ocultar widgets inmediatamente antes de encoger
            self.chat_history.grid_remove()
            self.input_frame.grid_remove()
            self.close_btn.place_forget()
            if self.explorer_visible:
                self.explorer_panel.grid_remove()
                self.explorer_visible = False
            
            self.grid_columnconfigure(1, weight=0)
            
            # Quitar fondo (volver transparente)
            self.configure(fg_color=self.transparent_key)
            
            # Animar encogimiento de Chat/Explorer a Widget (350x350)
            self.animate_geometry(self.winfo_width(), self.winfo_height(), 350, 350, steps=12)
            self.ui_visible = False
        else:
            # Activar fondo opaco HUD para poder leer el chat
            self.configure(fg_color=self.bg_main)
            
            self.grid_columnconfigure(0, weight=1)
            self.grid_columnconfigure(1, weight=0)
            
            # Animar expansión de Widget (350x350) a Chat (450x650)
            self.animate_geometry(350, 350, 450, 650, steps=12, callback=self._show_chat_widgets)
            self.ui_visible = True

    def _show_chat_widgets(self):
        """Muestra los elementos del chat tras terminar la animación de expansión."""
        self.chat_history.grid()
        self.input_frame.grid()
        self.close_btn.place(relx=1.0, x=-40, y=10)
        if self.active_state:
            self.entry.focus_set()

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
        
        # Interceptar si estamos en modo setup inicial
        if self.setup_in_progress:
            self._process_setup(user_text)
            return
            
        # Interceptar si Jhorvix está durmiendo (reposo)
        if not self.active_state:
            text_lower = user_text.lower().strip()
            wake_words = ["despierta", "despiértate", "despiertate", "jhorvix", "jorvix", "jarvis", "jarvix", "vix"]
            if any(ww in text_lower for ww in wake_words):
                self.activate_assistant(source="chat")
            else:
                self.append_to_chat("Jhorvix: [Modo de espera] Escribe 'despierta' o di 'Jhorvix' para activarme.")
            return
        
        # d) Deshabilitar controles temporalmente
        self.entry.configure(state="disabled")
        self.send_button.configure(state="disabled")
        self.mic_button.configure(state="disabled")
        
        # e) Cambiar color del indicador visual (Orbe a modo procesando) y disparar efectos
        self.indicator.set_state(processing=True)
        self.indicator.trigger_shockwave()
        self.indicator.trigger_burst()
        
        # e.1) Detección de comando visual: si pide ver la pantalla, hacer escaneo sonar
        keywords_vision = ["pantalla", "mira esto", "ves esto", "analiza esto", "mira mi", "ves mi", "ves lo que", "ves lo q"]
        if any(kw in user_text.lower() for kw in keywords_vision):
            self.indicator.set_scanning() # Poner el orbe en azul
            self.trigger_fullscreen_scan_effect()
            self._capture_screen()
        
        # g) Ejecutar en un hilo secundario para evitar que la UI se congele
        thread = threading.Thread(target=self._process_response_thread, args=(user_text,))
        thread.daemon = True
        thread.start()

    def _process_setup(self, user_text: str):
        """Procesa la respuesta del usuario para configurar localmente su estilo de respuestas."""
        text_lower = user_text.lower().strip()
        response_style = None
        
        if "brev" in text_lower or "cort" in text_lower or "rapida" in text_lower or "rapid" in text_lower:
            response_style = "brief"
            confirmation = "Entendido, señor. Configuración establecida: Respuestas Breves. Matriz de procesamiento ajustada."
        elif "detal" in text_lower or "larg" in text_lower or "comple" in text_lower or "explic" in text_lower:
            response_style = "detailed"
            confirmation = "Entendido, señor. Configuración establecida: Respuestas Detalladas y analíticas."
            
        if response_style:
            # Cargar, mutar y guardar config.json
            self.config = file_manager.load_config()
            self.config["response_style"] = response_style
            file_manager.save_config(self.config)
            
            # Desactivar bandera
            self.setup_in_progress = False
            
            # Confirmar visual y auditivamente
            self.append_to_chat(f"Jhorvix: {confirmation}")
            self.speaker.speak(confirmation)
            
            # Programar encoger la ventana a modo widget (holograma) en 3 segundos
            self.after(3000, self._toggle_ui)
        else:
            msg = "Por favor señor, especifique escribiendo 'breve' o 'detallado' para configurar mi voz."
            self.append_to_chat(f"Jhorvix: {msg}")
            self.speaker.speak(msg)

    def trigger_fullscreen_scan_effect(self):
        """Muestra una línea de barrido cian neón que recorre la pantalla de arriba a abajo (Láser HUD)."""
        import tkinter as tk
        try:
            screen_w = self.winfo_screenwidth()
            screen_h = self.winfo_screenheight()
            
            # Ventana horizontal ultra fina (8 píxeles de alto)
            scan_line = tk.Toplevel(self)
            scan_line.geometry(f"{screen_w}x8+0+0")
            scan_line.overrideredirect(True)
            scan_line.attributes("-topmost", True)
            scan_line.configure(bg="#00FFFF") # Cian neón
            
            # Clickthrough en Windows sobre el HWND del Toplevel (no del parent)
            try:
                import ctypes
                hwnd = scan_line.winfo_id()
                style = ctypes.windll.user32.GetWindowLongW(hwnd, -20)
                ctypes.windll.user32.SetWindowLongW(hwnd, -20, style | 0x20 | 0x80000)
            except:
                pass
                
            scan_line.attributes("-alpha", 0.75)
            scan_line.update()
            
            # Parámetros del barrido
            current_y = 0
            step = screen_h // 20 # 20 pasos de animación para que sea súper rápido (~300ms)
            
            def sweep():
                nonlocal current_y
                current_y += step
                if current_y >= screen_h:
                    scan_line.destroy()
                else:
                    scan_line.geometry(f"{screen_w}x8+0+{current_y}")
                    scan_line.update()
                    self.after(15, sweep)
                    
            self.after(15, sweep)
        except Exception as e:
            print(f"Error al lanzar barrido láser: {e}")

    def _capture_screen(self):
        """Toma la captura de pantalla nativa de Windows."""
        try:
            from PIL import ImageGrab
            screenshot = ImageGrab.grab()
            screenshot.save("temp_screenshot.png")
        except Exception as e:
            print(f"Error al capturar pantalla: {e}")

    def _process_response_thread(self, user_text: str):
        """Hilo secundario que espera a la IA y lee el stream progresivamente."""
        # Iniciar el bloque de respuesta en la UI
        self.after(0, self._start_streaming_response)
        
        full_text = ""
        current_sentence = ""
        try:
            # f) Obtener el generador de stream
            response_stream = generate_response(user_text)
            
            # Detectar si el stream comienza con [UNKNOWN_APP]
            first_chunk = True
            unknown_app = None
            
            # Recorrer el stream e insertar chunk por chunk en tiempo real
            for chunk in response_stream:
                # Detectar el token especial [UNKNOWN_APP] al inicio
                if first_chunk and chunk.startswith("[UNKNOWN_APP:"):
                    app_name = chunk.replace("[UNKNOWN_APP:", "").replace("]", "").strip()
                    unknown_app = app_name
                    # Redirigir la consulta a la IA con contexto
                    break
                first_chunk = False
                full_text += chunk
                current_sentence += chunk
                self.after(0, self._on_chunk_received, chunk)
                
                # Streaming TTS: Mandar a hablar si se completa una frase
                if any(punct in chunk for punct in ['.', '!', '?', '\n']):
                    if len(current_sentence.strip()) > 4:
                        self.speaker.speak_queue(current_sentence)
                        current_sentence = ""
            
            # Si fue una app desconocida, usar la IA para preguntar al usuario
            if unknown_app:
                inject = (
                    f"El sistema intentó abrir la aplicación '{unknown_app}' pero NO la reconoce y no encontró su ejecutable. "
                    f"Dile al usuario de forma breve y con tu tono único que no reconoces esa app y préguntale qué es, "
                    f"qué hace, o qué ruta tiene. Si el usuario responde con la ruta o más info, dile que lo memorizarás. "
                    f"Mantén el humor característico de Jhorvix."
                )
                resp_gen = generate_response(inject)
                for chunk in resp_gen:
                    full_text += chunk
                    current_sentence += chunk
                    self.after(0, self._on_chunk_received, chunk)
                    if any(punct in chunk for punct in ['.', '!', '?', '\n']):
                        if len(current_sentence.strip()) > 4:
                            self.speaker.speak_queue(current_sentence)
                            current_sentence = ""
                        
            # Mandar a hablar el resto que quedó sin puntuación final
            if current_sentence.strip():
                self.speaker.speak_queue(current_sentence)
                
        except Exception as e:
            error_msg = f"\n\n[Error de stream: {e}]"
            full_text += error_msg
            self.after(0, self._on_chunk_received, error_msg)
        finally:
            self.after(0, self._end_streaming_response, full_text)
            
    def activar_microfono(self):
        """Informa al usuario que la escucha continua ya está activa de fondo."""
        self.indicator.trigger_shockwave()
        self.speaker.speak("Señor, mis sistemas de escucha continua están activos. Simplemente hábleme directamente.")

    def _on_clap_detected(self):
        """Callback cuando se detecta un aplauso en el micrófono."""
        if not self.active_state:
            self.activate_assistant(source="aplauso")

    def _on_command_heard(self, text: str):
        """Callback cuando el listener en segundo plano transcribe una frase."""
        text_clean = text.lower().strip()
        
        # 1. Si está desactivado, buscar únicamente palabras clave de activación
        if not self.active_state:
            wake_words = ["jhorvix", "jorvix", "jarvix", "jarvis", "vix", "jorvic", "jhorvic"]
            if any(ww in text_clean for ww in wake_words):
                self.activate_assistant(source="voz")
            return
            
        # 2. Si está activo, buscar palabras clave de desactivación
        deactivate_keywords = ["adiós", "adios", "te aviso", "desactívate", "desactivar", "chao", "hasta luego"]
        if any(kw in text_clean for kw in deactivate_keywords):
            self.deactivate_assistant()
            return
            
        # 3. Si está activo y no es desactivación, procesar como comando normal
        if not self.indicator.is_processing and not self.setup_in_progress:
            self.entry.delete(0, "end")
            self.entry.insert(0, text)
            self.enviar_comando()

    def activate_assistant(self, source="voz"):
        """Activa a Jhorvix desde el estado suspendido/dormido."""
        if self.active_state:
            return
            
        self.active_state = True
        self.listener.set_active_state(True)
        
        # Despertar visual del orbe
        self.indicator.set_sleeping(False)
        self.indicator.trigger_shockwave()
        self.indicator.trigger_burst()
        
        # Habilitar controles
        self.entry.configure(state="normal")
        self.send_button.configure(state="normal")
        self.mic_button.configure(state="normal")
        
        # Expandir la interfaz a modo Chat (si no lo estaba)
        if not self.ui_visible:
            self._toggle_ui()
            
        # Frase de bienvenida
        user_name = self.config.get("user_name", "Usuario")
        if source == "aplauso":
            msg = f"Señor {user_name}, he oído un aplauso. Matriz de procesamiento activa y calibrada."
        else:
            msg = f"Sistemas en línea, señor {user_name}. Núcleo activo y escuchando sus instrucciones."
            
        self.append_to_chat(f"Jhorvix: {msg}")
        self.speaker.speak(msg)

    def deactivate_assistant(self):
        """Desactiva a Jhorvix poniéndolo en modo de espera pasiva."""
        if not self.active_state:
            return
            
        self.active_state = False
        self.listener.set_active_state(False)
        
        # Hablar despedida
        user_name = self.config.get("user_name", "Usuario")
        msg = f"Sistemas en espera pasiva. Avíseme si me necesita, señor {user_name}."
        self.append_to_chat(f"Jhorvix: {msg}")
        self.speaker.speak(msg)
        
        # Dormir visualmente el orbe
        self.indicator.set_sleeping(True)
        
        # Deshabilitar controles de la UI (excepto entrada de texto para despertar por chat)
        self.entry.configure(state="normal")
        self.send_button.configure(state="normal")
        self.mic_button.configure(state="disabled")
        
        # Si el explorador está abierto, cerrarlo
        if self.explorer_visible:
            self.explorer_panel.grid_remove()
            self.explorer_visible = False
            
        # Encoger ventana a modo widget (350x350)
        if self.ui_visible:
            self.chat_history.grid_remove()
            self.input_frame.grid_remove()
            self.close_btn.place_forget()
            self.configure(fg_color=self.transparent_key)
            self.animate_geometry(self.winfo_width(), self.winfo_height(), 350, 350, steps=12)
            self.ui_visible = False

    def show_explorer(self, target_path=None):
        """Muestra y expande el panel del Explorador de Archivos HUD."""
        if not self.active_state:
            return
            
        if not self.ui_visible:
            self._toggle_ui()
            
        if target_path:
            self.explorer_panel.navigate_to(target_path)
            
        if not self.explorer_visible:
            self.explorer_visible = True
            self.grid_columnconfigure(1, weight=1)
            # Expandir de 450x650 a 900x650
            self.animate_geometry(450, 650, 900, 650, steps=12, callback=lambda: self.explorer_panel.grid())

    def hide_explorer(self):
        """Oculta y encoge el panel del Explorador de Archivos HUD."""
        if self.explorer_visible:
            self.explorer_panel.grid_remove()
            self.explorer_visible = False
            self.grid_columnconfigure(1, weight=0)
            # Encoger de 900x650 a 450x650
            self.animate_geometry(900, 650, 450, 650, steps=12)

    def destroy(self):
        """Detiene de forma segura los hilos de fondo y cierra la ventana."""
        try:
            self.listener.stop_background_listening()
        except:
            pass
        super().destroy()

    def _start_streaming_response(self):
        """Prepara el historial para la nueva respuesta."""
        self.chat_history.configure(state="normal")
        self.chat_history.insert("end", "Jhorvix: ")
        self.chat_history.see("end")
        self.chat_history.configure(state="disabled")
        
    def _on_chunk_received(self, chunk: str):
        """Inserta un fragmento real enviado por la API o procesa señales del sistema."""
        if chunk.startswith("[EXPLORER_NAVIGATE:") or chunk.startswith("[EXPLORER_SHOW]"):
            return
            
        if chunk.startswith("[SYSTEM_SCANNING_FILE:"):
            import os
            path = chunk.replace("[SYSTEM_SCANNING_FILE:", "").replace("]", "").strip()
            filename = os.path.basename(path) if path else "archivo"
            
            # Efecto visual: Orbe a Escáner
            self.indicator.set_scanning()
            
            # Notificar
            self.speaker.speak(f"Escaneando {filename} desde el disco duro, señor.")
            self.chat_history.configure(state="normal")
            self.chat_history.insert("end", f"[ ⚙️ Analizando archivo local: {filename} ]\n")
            self.chat_history.see("end")
            self.chat_history.configure(state="disabled")
            return
            
        if chunk.startswith("[SYSTEM_SCANNING_WEB:"):
            query = chunk.replace("[SYSTEM_SCANNING_WEB:", "").replace("]", "").strip()
            
            # Efecto visual: Orbe a Escáner (Azul) + Barrido Láser Fullscreen
            self.indicator.set_scanning()
            self.trigger_fullscreen_scan_effect()
            
            # Notificación TTS y Chat
            self.speaker.speak(f"Accediendo a la red para investigar sobre {query}, señor.")
            self.chat_history.configure(state="normal")
            self.chat_history.insert("end", f"[ 🌐 Consultando internet: {query} ]\n")
            self.chat_history.see("end")
            self.chat_history.configure(state="disabled")
            return
            
        self.chat_history.configure(state="normal")
        self.chat_history.insert("end", chunk)
        self.chat_history.see("end")
        self.chat_history.configure(state="disabled")
        
    def _end_streaming_response(self, full_text: str = ""):
        """Finaliza el ciclo y rehabilita los inputs. Ejecuta acciones ocultas."""
        import re
        import webbrowser
        import urllib.parse
        
        # Ocultar los tags de música y explorador del historial de chat visual
        chat_content = self.chat_history.get("1.0", "end")
        clean_content = re.sub(r'\[PLAY_VIDEO:.*?\]', '', chat_content)
        clean_content = re.sub(r'\[PLAY_SPOTIFY:.*?\]', '', clean_content)
        clean_content = re.sub(r'\[PLAY_SPOTIFY_WEB:.*?\]', '', clean_content)
        clean_content = re.sub(r'\[EXPLORER_NAVIGATE:.*?\]', '', clean_content)
        clean_content = re.sub(r'\[EXPLORER_SHOW\]', '', clean_content)
        
        self.chat_history.configure(state="normal")
        self.chat_history.delete("1.0", "end")
        self.chat_history.insert("1.0", clean_content)
        
        self.chat_history.insert("end", "\n\n")
        self.chat_history.see("end")
        self.chat_history.configure(state="disabled")
        
        # Extraer comando de video si existe y abrirlo con Playwright visual
        match_yt = re.search(r'\[PLAY_VIDEO:\s*(https?://[^\s\]]+)\]', full_text)
        if match_yt:
            try:
                from core.browser_controller import BrowserController
                web_controller = BrowserController()
                web_controller.open_youtube_video_visual(match_yt.group(1))
            except Exception as e:
                print(f"Error abriendo video: {e}")
                
        # Extraer comando de Spotify si existe y abrirlo
        match_sp = re.search(r'\[PLAY_SPOTIFY:\s*(.+?)\]', full_text)
        if match_sp:
            try:
                query = urllib.parse.quote_plus(match_sp.group(1).strip())
                # Intentar abrir la app nativa de Spotify, fallback web
                webbrowser.open(f"spotify:search:{query}")
            except Exception as e:
                print(f"Error abriendo Spotify: {e}")

        # Extraer comando de Spotify Web si existe y abrirlo
        match_sp_web = re.search(r'\[PLAY_SPOTIFY_WEB:\s*(.+?)\]', full_text)
        if match_sp_web:
            try:
                from core.browser_controller import BrowserController
                web_controller = BrowserController()
                web_controller.open_spotify_web_visual(match_sp_web.group(1).strip())
            except Exception as e:
                print(f"Error abriendo Spotify Web: {e}")
                
        # Extraer comando de explorer si existe y navegar o mostrar
        match_nav = re.search(r'\[EXPLORER_NAVIGATE:\s*(.+?)\]', full_text)
        if match_nav:
            path = match_nav.group(1).strip()
            self.show_explorer(path)
        elif "[EXPLORER_SHOW]" in full_text:
            self.show_explorer()
        
        # Habilitar controles nuevamente
        self.entry.configure(state="normal")
        self.send_button.configure(state="normal")
        self.mic_button.configure(state="normal")
        self.indicator.set_state(processing=False)
        self.indicator.trigger_shockwave() # Efecto visual de fin de procesamiento
        self.entry.focus_set()
        
    def run(self):
        """Inicia el bucle principal de la aplicación."""
        self.mainloop()
