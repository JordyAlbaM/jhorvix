import tkinter as tk
from utils import file_manager

class StatusIndicator(tk.Canvas):
    """
    Componente visual personalizado que representa el estado del asistente.
    Dibuja un orbe (círculo) centrado con el color de acento.
    """
    def __init__(self, master, width=330, height=330, **kwargs):
        # Color clave transparente para que flote sin fondo rectangular en Windows
        self.bg_color = "#000001" 
        self.accent_color = "#FF6B00" # Naranja neón HUD
        self.current_color = self.accent_color
        
        # Inicializar el Canvas nativo
        super().__init__(
            master, 
            width=width, 
            height=height, 
            bg=self.bg_color, 
            highlightthickness=0, 
            **kwargs
        )
        
        # Centro y radios más grandes para mayor presencia
        self.center_x = width // 2
        self.center_y = height // 2
        self.radius = 70 # Núcleo más grande
        
        # 1. Anillo exterior rotatorio (HUD style)
        self.outer_radius = self.radius + 28
        self.arc_start = 0
        self.arc_id = self.create_arc(
            self.center_x - self.outer_radius,
            self.center_y - self.outer_radius,
            self.center_x + self.outer_radius,
            self.center_y + self.outer_radius,
            start=self.arc_start, extent=270, style=tk.ARC,
            outline=self.accent_color, width=2.5
        )
        
        # 2. Segundo anillo interno con patrón (dash)
        self.inner_arc_start = 180
        self.inner_arc_id = self.create_arc(
            self.center_x - (self.radius + 12),
            self.center_y - (self.radius + 12),
            self.center_x + (self.radius + 12),
            self.center_y + (self.radius + 12),
            start=self.inner_arc_start, extent=180, style=tk.ARC,
            outline=self.accent_color, width=1.5, dash=(4, 4)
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
        
        # Variables para la animación de pulso y partículas
        self.is_processing = False
        self.is_sleeping = False
        self.pulse_growing = True
        self.current_radius = self.radius
        self.max_radius = self.radius + 4
        self.min_radius = self.radius - 3
        
        # Sistema de partículas (burbujas HUD flotantes)
        self.particles = []
        self.particle_spawn_timer = 0
        
        # Iniciar el bucle de animación
        self.pulse()
        
    def set_state(self, processing: bool):
        """
        Cambia el estado visual del orbe.
        """
        self.is_processing = processing
        if self.is_sleeping:
            return
            
        if processing:
            # Color cyan vibrante holográfico para cuando "piensa"
            self.current_color = "#00E5FF" 
            self.itemconfig(self.circle_id, fill=self.current_color)
            self.itemconfig(self.arc_id, outline=self.current_color)
            self.itemconfig(self.inner_arc_id, outline=self.current_color)
            
            # Restaurar tamaño del núcleo
            self.coords(
                self.circle_id,
                self.center_x - self.radius,
                self.center_y - self.radius,
                self.center_x + self.radius,
                self.center_y + self.radius
            )
        else:
            self.current_color = self.accent_color
            self.itemconfig(self.circle_id, fill=self.current_color)
            self.itemconfig(self.arc_id, outline=self.current_color)
            self.itemconfig(self.inner_arc_id, outline=self.current_color)

    def set_sleeping(self, sleeping: bool):
        """Establece si el orbe está en modo de espera pasiva/dormido (color apagado y animación lenta)."""
        self.is_sleeping = sleeping
        if sleeping:
            self.current_color = "#3A1F1F" # Rojo apagado/brasa
            self.itemconfig(self.circle_id, fill=self.current_color)
            self.itemconfig(self.arc_id, outline=self.current_color)
            self.itemconfig(self.inner_arc_id, outline=self.current_color)
        else:
            self.set_state(self.is_processing)

    def set_scanning(self):
        """Pone el orbe y los anillos en un color azul cian escáner vibrante."""
        self.is_processing = True
        self.is_sleeping = False
        self.current_color = "#00FFFF" # Azul cian neón escáner
        self.itemconfig(self.circle_id, fill=self.current_color)
        self.itemconfig(self.arc_id, outline=self.current_color)
        self.itemconfig(self.inner_arc_id, outline=self.current_color)
        
    def trigger_shockwave(self):
        """Lanza una onda expansiva (círculo expansivo) desde el centro del núcleo."""
        if self.is_sleeping:
            return
        wave_color = self.current_color
        wave_id = self.create_oval(
            self.center_x - self.radius,
            self.center_y - self.radius,
            self.center_x + self.radius,
            self.center_y + self.radius,
            outline=wave_color, width=2.5
        )
        
        current_r = self.radius
        max_r = self.radius + 50
        
        def expand():
            nonlocal current_r
            current_r += 5
            if current_r >= max_r:
                self.delete(wave_id)
            else:
                self.coords(
                    wave_id,
                    self.center_x - current_r,
                    self.center_y - current_r,
                    self.center_x + current_r,
                    self.center_y + current_r
                )
                new_width = max(1, int(3 - (current_r - self.radius) // 18))
                self.itemconfig(wave_id, width=new_width)
                self.after(12, expand)
                
        self.after(12, expand)

    def trigger_burst(self):
        """Dispara una ráfaga masiva de 25 burbujas de plasma hacia afuera."""
        if self.is_sleeping:
            return
        import random
        import math
        for _ in range(25):
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(2.5, 6.0) # Alta velocidad
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            r = random.uniform(3, 7.5) # Burbujas más grandes
            
            px = self.center_x + math.cos(angle) * self.current_radius
            py = self.center_y + math.sin(angle) * self.current_radius
            
            p_id = self.create_oval(px - r, py - r, px + r, py + r, fill=self.current_color, outline="")
            self.particles.append({
                "id": p_id,
                "x": px,
                "y": py,
                "vx": vx,
                "vy": vy,
                "radius": r,
                "life": random.randint(20, 45)
            })

    def pulse(self):
        """
        Lógica de animación para el pulso suave del núcleo y la rotación constante de los anillos.
        """
        # A) Animación de pulso del núcleo
        if not self.is_processing:
            rate = 0.05 if self.is_sleeping else 0.25
            if self.pulse_growing:
                self.current_radius += rate
                max_rad = self.radius + 1 if self.is_sleeping else self.max_radius
                if self.current_radius >= max_rad:
                    self.pulse_growing = False
            else:
                self.current_radius -= rate
                min_rad = self.radius - 1 if self.is_sleeping else self.min_radius
                if self.current_radius <= min_rad:
                    self.pulse_growing = True
            
            self.coords(
                self.circle_id,
                self.center_x - self.current_radius,
                self.center_y - self.current_radius,
                self.center_x + self.current_radius,
                self.center_y + self.current_radius
            )
            
        # B) Animación rotatoria tipo Reactor (Siempre viva)
        if self.is_sleeping:
            velocidad_exterior = 1
            velocidad_interior = 0.5
        else:
            velocidad_exterior = 12 if self.is_processing else 4
            velocidad_interior = 8 if self.is_processing else 2
            
        self.arc_start = (self.arc_start - velocidad_exterior) % 360
        self.itemconfig(self.arc_id, start=self.arc_start)
        
        self.inner_arc_start = (self.inner_arc_start + velocidad_interior) % 360
        self.itemconfig(self.inner_arc_id, start=self.inner_arc_start)
        
        # C) Sistema de burbujas/partículas dinámicas
        import random
        import math
        
        self.particle_spawn_timer += 1
        spawn_rate = 2 if self.is_processing else 4
        if self.particle_spawn_timer >= spawn_rate:
            self.particle_spawn_timer = 0
            
            # Generar partícula flotando hacia el exterior
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(0.8, 2.8)
            vx = math.cos(angle) * speed
            vy = math.sin(angle) * speed
            
            # Tamaño aleatorio de burbuja
            r = random.uniform(2, 6.5)
            
            # Posición inicial: justo en el contorno del orbe central
            px = self.center_x + math.cos(angle) * self.current_radius
            py = self.center_y + math.sin(angle) * self.current_radius
            
            p_id = self.create_oval(px - r, py - r, px + r, py + r, fill=self.current_color, outline="")
            self.particles.append({
                "id": p_id,
                "x": px,
                "y": py,
                "vx": vx,
                "vy": vy,
                "radius": r,
                "life": random.randint(15, 35)
            })
            
        # Actualizar y encoger partículas
        active_particles = []
        for p in self.particles:
            p["x"] += p["vx"]
            p["y"] += p["vy"]
            p["life"] -= 1
            p["radius"] *= 0.94 # Encoger progresivamente
            r = p["radius"]
            
            if p["life"] > 0 and r > 0.5:
                self.coords(p["id"], p["x"] - r, p["y"] - r, p["x"] + r, p["y"] + r)
                active_particles.append(p)
            else:
                self.delete(p["id"])
        self.particles = active_particles
            
        # Bucle constante
        self.after(30, self.pulse)
