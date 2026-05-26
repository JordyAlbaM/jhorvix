import os
import logging
import subprocess
import json

class SystemController:
    """Módulo encargado de controlar el Sistema Operativo (Fase 2 - Manos de Windows)."""
    
    # Apps conocidas con ALIASES (sinónimos en español e inglés)
    KNOWN_APPS = {
        # Sistema
        "calculadora":       ["calculadora", "calc", "calculator"],
        "bloc de notas":     ["notas", "bloc de notas", "notepad", "texto", "editor de texto", "bloc"],
        "consola":           ["consola", "cmd", "terminal", "símbolo del sistema", "command"],
        "explorador":        ["explorador", "archivos", "mis archivos", "carpetas", "file explorer", "explorador de windows"],
        "panel de control":  ["panel de control", "configuración", "settings"],
        "administrador de tareas": ["administrador de tareas", "task manager", "procesos", "tareas"],
        # Navegadores
        "chrome":            ["chrome", "google chrome", "navegador chrome"],
        "edge":              ["edge", "microsoft edge", "navegador edge"],
        "firefox":           ["firefox", "mozilla", "navegador firefox"],
        # Microsoft Office
        "word":              ["word", "microsoft word", "documentos", "documento de word"],
        "excel":             ["excel", "microsoft excel", "hoja de calculo", "hojas de cálculo", "planilla"],
        "powerpoint":        ["powerpoint", "presentacion", "presentación", "diapositivas", "ppt"],
        "outlook":           ["outlook", "correo", "email", "correo electronico"],
        "teams":             ["teams", "microsoft teams", "reuniones"],
        # Apps comunes
        "spotify":           ["spotify", "musica de spotify"],
        "discord":           ["discord", "discor"],
        "steam":             ["steam", "juegos"],
        "obs":               ["obs", "obs studio", "grabador", "streaming"],
        "vlc":               ["vlc", "reproductor vlc", "reproductor de video", "video"],
        "vscode":            ["visual studio code", "vscode", "vs code", "code", "editor de codigo"],
        "figma":             ["figma"],
        "zoom":              ["zoom", "videollamada zoom"],
        "whatsapp":          ["whatsapp", "whats"],
        "telegram":          ["telegram"],
        "photoshop":         ["photoshop", "adobe photoshop", "ps"],
        "premiere":          ["premiere", "adobe premiere", "editar video"],
        "paint":             ["paint", "mspaint", "dibujar"],
        "snipping tool":     ["captura de pantalla", "recortes", "snipping", "recortador"],
        "clock":             ["reloj", "alarma", "clock"],
        "camera":            ["camara", "cámara", "webcam"],
    }
    
    # Ejecutables y comandos PowerShell para cada app conocida
    APP_COMMANDS = {
        "calculadora":      ("calc.exe", None),
        "bloc de notas":    ("notepad.exe", None),
        "consola":          ("cmd.exe", None),
        "explorador":       ("explorer.exe", None),
        "panel de control": (None, "Start-Process control"),
        "administrador de tareas": ("taskmgr.exe", None),
        "chrome":           (None, "Start-Process 'chrome.exe'"),
        "edge":             (None, "Start-Process 'msedge.exe'"),
        "firefox":          (None, "Start-Process 'firefox.exe'"),
        "word":             (None, "Start-Process 'winword.exe'"),
        "excel":            (None, "Start-Process 'excel.exe'"),
        "powerpoint":       (None, "Start-Process 'powerpnt.exe'"),
        "outlook":          (None, "Start-Process 'outlook.exe'"),
        "teams":            (None, "Start-Process (Get-Command teams -ErrorAction SilentlyContinue)?.Source"),
        "spotify":          ("spotify.exe", None),
        "discord":          (None, "Start-Process 'discord.exe'"),
        "steam":            (None, "Start-Process 'steam.exe'"),
        "obs":              (None, "Start-Process 'obs64.exe'"),
        "vlc":              (None, "Start-Process 'vlc.exe'"),
        "vscode":           (None, "Start-Process 'code.exe'"),
        "figma":            (None, "Start-Process 'figma.exe'"),
        "zoom":             (None, "Start-Process 'zoom.exe'"),
        "whatsapp":         (None, "Start-Process 'WhatsApp.exe'"),
        "telegram":         (None, "Start-Process 'Telegram.exe'"),
        "photoshop":        (None, "Start-Process 'Photoshop.exe'"),
        "premiere":         (None, "Start-Process 'Adobe Premiere Pro.exe'"),
        "paint":            ("mspaint.exe", None),
        "snipping tool":    (None, "Start-Process 'SnippingTool.exe'"),
        "clock":            (None, "Start-Process 'ms-clock:'"),
        "camera":           (None, "Start-Process 'microsoft.windows.camera:'"),
    }
    
    def __init__(self):
        self.websites = {
            "youtube": "https://www.youtube.com",
            "youtu": "https://www.youtube.com",
            "google": "https://www.google.com",
            "gmail": "https://mail.google.com",
            "instagram": "https://www.instagram.com",
            "twitter": "https://www.twitter.com",
            "x.com": "https://www.x.com",
            "facebook": "https://www.facebook.com",
            "whatsapp": "https://web.whatsapp.com",
            "tiktok": "https://www.tiktok.com",
            "netflix": "https://www.netflix.com",
            "spotify web": "https://open.spotify.com",
            "github": "https://www.github.com",
            "wikipedia": "https://www.wikipedia.org",
            "reddit": "https://www.reddit.com",
            "linkedin": "https://www.linkedin.com",
            "amazon": "https://www.amazon.com",
            "chatgpt": "https://chat.openai.com",
            "openai": "https://chat.openai.com",
            "twitch": "https://www.twitch.tv",
            "discord": "https://discord.com/app",
        }
        # Cargar apps personalizadas memorizadas por el usuario
        self._load_custom_apps()
    
    def _load_custom_apps(self):
        """Carga apps personalizadas guardadas en config.json."""
        self.custom_apps = {}
        try:
            if os.path.exists("config.json"):
                with open("config.json", "r", encoding="utf-8") as f:
                    cfg = json.load(f)
                    self.custom_apps = cfg.get("custom_apps", {})
        except Exception:
            pass
    
    def _save_custom_app(self, name: str, path: str):
        """Guarda una app personalizada en config.json."""
        try:
            cfg = {}
            if os.path.exists("config.json"):
                with open("config.json", "r", encoding="utf-8") as f:
                    cfg = json.load(f)
            cfg.setdefault("custom_apps", {})[name] = path
            with open("config.json", "w", encoding="utf-8") as f:
                json.dump(cfg, f, ensure_ascii=False, indent=2)
            self.custom_apps[name] = path
        except Exception as e:
            logging.error(f"Error guardando app personalizada: {e}")
    
    def _resolve_app_name(self, target: str) -> tuple[str, str]:
        """
        Busca el nombre canonico de la app y su comando de lanzamiento.
        Retorna (nombre_canonico, ejecutable_o_ps_command) o ("", "") si no se encuentra.
        """
        target = target.lower().strip()
        
        # 1. Buscar en apps personalizadas memorizadas
        for name, path in self.custom_apps.items():
            if name in target or target in name:
                return name, path
        
        # 2. Buscar por alias en KNOWN_APPS
        for canonical, aliases in self.KNOWN_APPS.items():
            for alias in aliases:
                if alias in target or target in alias:
                    cmd = self.APP_COMMANDS.get(canonical, (None, None))
                    return canonical, cmd
        
        return "", ("", "")

    def smart_launch_app(self, app_name: str) -> tuple[bool, str]:
        """
        Intenta abrir una app de forma inteligente.
        Retorna (exito, mensaje_para_usuario).
        """
        canonical, cmd = self._resolve_app_name(app_name)
        
        if canonical:
            exe, ps_cmd = cmd if isinstance(cmd, tuple) else (None, None)
            
            # Intentar con exe directo primero
            if exe:
                try:
                    os.startfile(exe)
                    return True, f"Abriendo {canonical.title()}, señor."
                except Exception:
                    pass
            
            # Intentar con PowerShell
            if ps_cmd:
                try:
                    result = subprocess.run(
                        ["powershell", "-Command", ps_cmd],
                        capture_output=True, timeout=5
                    )
                    if result.returncode == 0:
                        return True, f"Abriendo {canonical.title()}, señor."
                except Exception:
                    pass
            
            # Intentar con Start-Process genérico como último recurso
            try:
                subprocess.run(
                    ["powershell", "-Command", f"Start-Process '{canonical}'"],
                    capture_output=True, timeout=3
                )
                return True, f"Intentando lanzar {canonical.title()}, señor."
            except Exception as e:
                logging.error(f"Smart launch falló para {canonical}: {e}")
        
        # App completamente desconocida → intentar PowerShell de todas formas con el nombre raw
        try:
            result = subprocess.run(
                ["powershell", "-Command", f"Start-Process '{app_name}'"],
                capture_output=True, timeout=4
            )
            if result.returncode == 0:
                return True, f"Abriendo {app_name.title()}, señor."
        except Exception:
            pass
        
        # Falló todo: retornar False para que la IA lo maneje
        return False, ""

    def try_execute(self, user_text: str) -> str:
        """
        Analiza el texto para detectar órdenes directas al OS o apertura de sitios web.
        Retorna la respuesta que Jhorvix debe dar si lo ejecuta, o cadena vacía si no es un comando.
        """
        text_lower = user_text.lower().strip()
        
        # 0. Detectar preferencia de plataforma de música si responde
        music_prefs = [
            "spotify", "en spotify", "prefiero spotify", 
            "youtube", "en youtube", "prefiero youtube",
            "chrome", "en chrome", "firefox", "en firefox", 
            "navegador", "en el navegador", "spotify web", "web"
        ]
        
        is_music_pref = False
        platform = None
        for pref in music_prefs:
            if pref in text_lower:
                is_music_pref = True
                if "youtube" in text_lower:
                    platform = "youtube"
                elif "spotify" in text_lower:
                    if "web" in text_lower or any(w in text_lower for w in ["chrome", "firefox", "navegador"]):
                        platform = "spotify_web"
                    else:
                        platform = "spotify"
                elif any(w in text_lower for w in ["chrome", "firefox", "navegador", "web"]):
                    platform = "spotify_web"
                break
                
        if is_music_pref and platform:
            from utils import file_manager
            config = file_manager.load_config()
            config["preferred_music_platform"] = platform
            file_manager.save_config(config)
            
            if platform == "spotify":
                if not self.is_spotify_installed():
                    return "Entendido, señor. Ha elegido Spotify, pero detecto que no tiene la aplicación local de Spotify en su sistema. Le puedo reproducir la música en el navegador (Spotify Web) o en YouTube. ¿Cuál prefiere?"
                else:
                    return "Configuración de música registrada: Spotify local, señor. ¿Qué melodía desea reproducir?"
            elif platform == "spotify_web":
                return "Configuración de música registrada: Spotify Web en el navegador, señor. ¿Qué melodía desea reproducir?"
            else:
                return "Configuración de música registrada: YouTube, señor. ¿Qué melodía desea reproducir?"
                
        # 0.5. HUD File Explorer navigation
        explorer_result = self.try_explorer_action(user_text)
        if explorer_result:
            return explorer_result
            
        # 1. Acciones web avanzadas (buscar en google, youtube, whatsapp)
        web_action_result = self.try_web_action(user_text)
        if web_action_result:
            return web_action_result
        
        # 2. Apertura de sitios web conocidos
        site_result = self.try_open_website(user_text)
        if site_result:
            return site_result
        
        # 3. Detectar intent de apertura de aplicación
        open_verbs = [
            "abre ", "abrir ", "abre la ", "abre el ", "abre las ",
            "lanza ", "ejecuta ", "inicia ", "inicia la ", "inicia el ",
            "abrela", "abrelo"
        ]
        has_open_intent = any(text_lower.startswith(v) for v in open_verbs)
        
        if has_open_intent:
            # Extraer el nombre de la app removiendo los verbos
            target = text_lower
            for v in sorted(open_verbs, key=len, reverse=True):
                target = target.replace(v, "", 1).strip()
            target = target.rstrip('.,!?').strip()
            
            if target:
                success, msg = self.smart_launch_app(target)
                if success:
                    return msg
                # No se encontró: emitir token especial para que la IA pregunte
                return f"[UNKNOWN_APP: {target}]"
        
        return ""  # No es comando del sistema

    def try_open_website(self, user_text: str) -> str:
        """
        Detecta si el usuario pide abrir un sitio web conocido y lo lanza en el navegador predeterminado.
        Retorna una respuesta de confirmación o cadena vacía si no aplica.
        """
        import webbrowser
        text_lower = user_text.lower().strip()
        
        # Palabras clave que indican intención de abrir/navegar
        open_verbs = ["abre", "abrir", "entra", "entrar", "ve a", "navega", "ir a", "abrelo", "visita", "abre el"]
        has_open_verb = any(verb in text_lower for verb in open_verbs)
        
        # Buscar sitio web mencionado
        for site_name, site_url in self.websites.items():
            if site_name in text_lower:
                # Si tiene verbo de abrir, o es claramente solo el nombre del sitio
                if has_open_verb or text_lower.strip().rstrip('.,!?') == site_name:
                    try:
                        webbrowser.open(site_url)
                        display = site_name.title()
                        return f"Abriendo {display} en su navegador ahora mismo, señor. Un clásico de la civilización digital, como siempre."
                    except Exception as e:
                        logging.error(f"Fallo al abrir {site_url}: {e}")
                        return f"Señor, intenté abrir {site_name} pero el sistema operativo se negó a cooperar. ({e})"
        
        return ""

    def try_web_action(self, user_text: str) -> str:
        """
        Detecta acciones web avanzadas: buscar en Google/YouTube/Twitter, enviar WhatsApp, etc.
        Retorna la respuesta de confirmación o cadena vacía si no aplica.
        """
        import re
        import urllib.parse
        text_lower = user_text.lower().strip()
        
        # Importar el controlador web
        from core.browser_controller import BrowserController
        browser = BrowserController()
        
        # ── BÚSQUEDA EN GOOGLE ──
        google_patterns = [
            r'busca en google[:\s]+(.+)',
            r'googlea[:\s]+(.+)',
            r'busca[:\s]+(.+?)\s+en google',
            r'buscar en google[:\s]+(.+)',
            r'google[:\s]+(.+)',
        ]
        for pattern in google_patterns:
            m = re.search(pattern, text_lower)
            if m:
                query = m.group(1).strip().rstrip('.,!?')
                return browser.open_google_search(query)
        
        # ── BÚSQUEDA EN TWITTER ──
        tw_patterns = [
            r'busca en twitter[:\s]+(.+)',
            r'busca en x[:\s]+(.+)',
            r'busca[:\s]+(.+?)\s+en twitter',
        ]
        for pattern in tw_patterns:
            m = re.search(pattern, text_lower)
            if m:
                query = m.group(1).strip().rstrip('.,!?')
                return browser.open_twitter_search(query)
        
        # ── WHATSAPP: ENVIAR MENSAJE ──
        # Patrones: "manda whatsapp a +503XXXX diciendo Hola"
        #           "envía un whatsapp al +503XXXX con el mensaje Hola"
        #           "escribe en whatsapp al +503XXXX: Hola"
        whatsapp_patterns = [
            r'(?:manda|envía|envia|escribe|manda|di)\s+(?:un\s+)?(?:mensaje\s+)?(?:de\s+)?whatsapp\s+(?:a|al|para)\s+([\+\d\s\-\.\(\)]+)\s+(?:diciendo|con el mensaje|:|mensaje|que diga)[:\s]+(.+)',
            r'whatsapp\s+(?:a|al|para)\s+([\+\d\s\-\.\(\)]+)[:\s]+(?:diciendo|mensaje|que diga|di)[:\s]+(.+)',
            r'(?:manda|envía|envia)\s+whatsapp\s+(?:a|al)\s+([\+\d\s\-\.\(\)]+)[:\s]+(.+)',
        ]
        for pattern in whatsapp_patterns:
            m = re.search(pattern, text_lower)
            if m:
                phone = m.group(1).strip()
                message_raw = m.group(2).strip().rstrip('.,!?')
                # Obtener mensaje del texto original (para preservar mayúsculas)
                orig_m = re.search(pattern, user_text, re.IGNORECASE)
                message = orig_m.group(2).strip() if orig_m else message_raw
                return browser.open_whatsapp_message(phone, message)
        
        return ""

    def try_read_file(self, user_text: str) -> tuple[bool, str, str]:
        """
        Escanea el texto del usuario en busca de rutas de archivos.
        Si encuentra un archivo válido, lo lee y retorna (True, ruta, contenido).
        """
        import os
        import re
        
        # Patrones para detectar posibles rutas de archivos (Soportando espacios en rutas Windows)
        quoted = re.findall(r'["\']([^"\']+\.\w+)["\']', user_text)
        win_paths = re.findall(r'[a-zA-Z]:\\[\w\\\.\-\_ ]+', user_text)
        local_paths = re.findall(r'[\w\.\-\_/\\]+\.\w+', user_text)
        
        # Eliminar duplicados manteniendo orden
        candidates = list(dict.fromkeys(quoted + win_paths + local_paths))
        
        for path in candidates:
            # Limpiar posible puntuación al final y espacios
            path = path.strip('.,!?"\' ')
            if os.path.isfile(path):
                # Leer el archivo de forma segura
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        content = f.read(15000) # Límite de seguridad
                    return True, path, content
                except UnicodeDecodeError:
                    return True, path, "[Error: El archivo no es de texto plano y no se puede leer]"
                except Exception as e:
                    return True, path, f"[Error al abrir archivo: {e}]"
                    
        return False, "", ""

    def is_spotify_installed(self) -> bool:
        """Determina si la aplicación Spotify está instalada en el sistema."""
        import os
        import subprocess
        
        appdata = os.environ.get("APPDATA", "")
        localappdata = os.environ.get("LOCALAPPDATA", "")
        paths = [
            os.path.join(appdata, "Spotify", "Spotify.exe"),
            os.path.join(localappdata, "Microsoft", "WindowsApps", "Spotify.exe"),
            r"C:\Program Files\Spotify\Spotify.exe",
            r"C:\Program Files (x86)\Spotify\Spotify.exe",
        ]
        for path in paths:
            if os.path.exists(path):
                return True
                
        try:
            res = subprocess.run(
                ["powershell", "-Command", "Get-Command spotify -ErrorAction SilentlyContinue"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if res.stdout.strip():
                return True
        except:
            pass
            
        return False

    def try_explorer_action(self, user_text: str) -> str:
        """
        Detecta comandos para abrir o navegar en el Explorador HUD personalizado.
        """
        import re
        import os
        
        text_lower = user_text.lower().strip()
        
        # 1. Comandos simples para abrir/mostrar el explorador
        show_keywords = [
            "abre el explorador", "abrir explorador", "muestra el explorador", 
            "mostrar explorador", "abrir el explorador de archivos", "abre explorador de archivos",
            "abre el explorador de archivos", "abre el explorador de carpetas",
            "abre explorador de carpetas", "abre explorador", "ver explorador"
        ]
        if any(kw in text_lower for kw in show_keywords):
            return "[EXPLORER_SHOW]"
            
        # 2. Navegar/ve a una carpeta específica
        # Ejemplos: "navega a C:\Windows", "ve a descargas", "abre la carpeta descargas"
        nav_patterns = [
            r'(?:navega|ve|navegar|ir)\s+(?:a\s+la\s+carpeta\s+|al\s+directorio\s+|a\s+directorio\s+|a\s+|al\s+)(.+)',
            r'abre\s+la\s+carpeta\s+(.+)',
            r'abrir\s+la\s+carpeta\s+(.+)',
        ]
        
        for pattern in nav_patterns:
            m = re.search(pattern, text_lower)
            if m:
                target = m.group(1).strip().rstrip('.,!?')
                # Resolver carpetas especiales en Windows
                user_profile = os.environ.get("USERPROFILE", os.path.expanduser("~"))
                
                resolved_path = None
                if target in ["descargas", "downloads"]:
                    resolved_path = os.path.join(user_profile, "Downloads")
                elif target in ["documentos", "documents"]:
                    resolved_path = os.path.join(user_profile, "Documents")
                elif target in ["escritorio", "desktop"]:
                    resolved_path = os.path.join(user_profile, "Desktop")
                elif target in ["imágenes", "imagenes", "pictures", "fotos"]:
                    resolved_path = os.path.join(user_profile, "Pictures")
                elif target in ["música", "musica", "music"]:
                    resolved_path = os.path.join(user_profile, "Music")
                elif target in ["videos", "videos"]:
                    resolved_path = os.path.join(user_profile, "Videos")
                else:
                    # Intentar tratarlo como ruta absoluta o relativa directa
                    if os.path.isabs(target):
                        resolved_path = target
                    else:
                        pot = os.path.join(user_profile, target)
                        if os.path.isdir(pot):
                            resolved_path = pot
                        else:
                            pot_local = os.path.abspath(target)
                            if os.path.isdir(pot_local):
                                resolved_path = pot_local
                            else:
                                resolved_path = target
                                
                if resolved_path:
                    return f"[EXPLORER_NAVIGATE: {resolved_path}]"
                    
        return ""
