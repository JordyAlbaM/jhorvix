import tkinter as tk
from utils import file_manager

class StatusIndicator(tk.Canvas):
    """
    Componente visual personalizado que representa el estado del asistente.
    Dibuja un orbe (círculo) centrado con el color de acento.
    """
    def __init__(self, master, width=150, height=150, **kwargs):
        # Sobrescribimos el fondo para modo HUD (Oscuro)
        self.bg_color = "#1A1A1A" 
        # Naranja más neón
        self.accent_color = "#FF6B00" 
        
        # Inicializar el Canvas nativo
        super().__init__(
            master, 
            width=width, 
            height=height, 
            bg=self.bg_color, 
            highlightthickness=0, 
            **kwargs
        )
        
        # Centro y radios
        self.center_x = width // 2
        self.center_y = height // 2
        self.radius = min(width, height) // 4
        
        # 1. Anillo exterior rotatorio (HUD style)
        self.outer_radius = self.radius + 15
        self.arc_start = 0
        self.arc_id = self.create_arc(
            self.center_x - self.outer_radius,
            self.center_y - self.outer_radius,
            self.center_x + self.outer_radius,
            self.center_y + self.outer_radius,
            start=self.arc_start, extent=270, style=tk.ARC,
            outline=self.accent_color, width=2
        )
        
        # 2. Segundo anillo interno con patrón (dash)
        self.inner_arc_start = 180
        self.inner_arc_id = self.create_arc(
            self.center_x - (self.radius + 6),
            self.center_y - (self.radius + 6),
            self.center_x + (self.radius + 6),
            self.center_y + (self.radius + 6),
            start=self.inner_arc_start, extent=180, style=tk.ARC,
            outline=self.accent_color, width=1, dash=(4, 4)
        )
        
        # 3. Dibujar el núcleo/orbe central
        self.circle_id = self.create_oval(
            self.center_x - self.radius,
            self.center_y - self.radius,
            self.center_x + self.radius,
            self.center_y + self.radius,
            fill=self.accent_color,
            outline=""
        )
        
        # Variables para la animación de pulso
        self.is_processing = False
        self.pulse_growing = True
        self.current_radius = self.radius
        self.max_radius = self.radius + 2
        self.min_radius = self.radius - 2
        
        # Iniciar el bucle de animación
        self.pulse()
        
    def set_state(self, processing: bool):
        """
        Cambia el estado visual del orbe.
        """
        self.is_processing = processing
        if processing:
            # Color cyan vibrante holográfico para cuando "piensa"
            processing_color = "#00E5FF" 
            self.itemconfig(self.circle_id, fill=processing_color)
            self.itemconfig(self.arc_id, outline=processing_color)
            self.itemconfig(self.inner_arc_id, outline=processing_color)
            
            # Restaurar tamaño del núcleo
            self.coords(
                self.circle_id,
                self.center_x - self.radius,
                self.center_y - self.radius,
                self.center_x + self.radius,
                self.center_y + self.radius
            )
        else:
            self.itemconfig(self.circle_id, fill=self.accent_color)
            self.itemconfig(self.arc_id, outline=self.accent_color)
            self.itemconfig(self.inner_arc_id, outline=self.accent_color)

    def pulse(self):
        """
        Lógica de animación para el pulso suave del núcleo y la rotación constante de los anillos.
        """
        # A) Animación de pulso del núcleo
        if not self.is_processing:
            if self.pulse_growing:
                self.current_radius += 0.2
                if self.current_radius >= self.max_radius:
                    self.pulse_growing = False
            else:
                self.current_radius -= 0.2
                if self.current_radius <= self.min_radius:
                    self.pulse_growing = True
            
            self.coords(
                self.circle_id,
                self.center_x - self.current_radius,
                self.center_y - self.current_radius,
                self.center_x + self.current_radius,
                self.center_y + self.current_radius
            )
            
        # B) Animación rotatoria tipo Reactor (Siempre viva)
        # El anillo exterior gira más rápido cuando procesa
        velocidad_exterior = 12 if self.is_processing else 4
        self.arc_start = (self.arc_start - velocidad_exterior) % 360
        self.itemconfig(self.arc_id, start=self.arc_start)
        
        # El anillo interior gira en sentido contrario
        velocidad_interior = 8 if self.is_processing else 2
        self.inner_arc_start = (self.inner_arc_start + velocidad_interior) % 360
        self.itemconfig(self.inner_arc_id, start=self.inner_arc_start)
            
        # Bucle constante
        self.after(30, self.pulse)
