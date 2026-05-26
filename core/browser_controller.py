import re
import urllib.parse
import urllib.request
import webbrowser
import logging

class BrowserController:
    """Controlador que utiliza Playwright y webbrowser para navegar, buscar y automatizar acciones web."""
    
    def __init__(self):
        self.url_pattern = re.compile(
            r'(https?:\/\/(?:www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b(?:[-a-zA-Z0-9()@:%_\+.~#?&//=]*))'
        )
        self.blocked_headless = [
            "youtube.com", "youtu.be", "instagram.com", "facebook.com",
            "twitter.com", "x.com", "tiktok.com", "netflix.com",
            "whatsapp.com", "wa.me"
        ]

    def try_detect_web_request(self, user_text: str) -> tuple[bool, str, str]:
        """
        Detecta si el usuario pide buscar algo online o navegar a una URL.
        Retorna (is_web, label, content_for_ai).
        Las acciones directas (abrir/buscar/enviar) son manejadas por system_controller.
        """
        text_lower = user_text.lower().strip()
        
        # URL explícita que NO sea un sitio bloqueado → navegar headless y extraer contenido
        url_match = self.url_pattern.search(user_text)
        if url_match:
            url = url_match.group(1)
            if not any(blocked in url for blocked in self.blocked_headless):
                return True, url, self.browse_url(url)
            else:
                # Sitio bloqueado headless → extraer info de DuckDuckGo y abrir en browser
                return True, url, self.search_web_fallback(url)

        # Búsqueda de información online (para que Gemini responda con contexto)
        info_triggers = [
            "busca información sobre ", "investiga sobre ", "investiga en internet ",
            "qué dice internet sobre ", "qué hay de ", "qué es "
        ]
        for trigger in info_triggers:
            if trigger in text_lower:
                idx = text_lower.find(trigger) + len(trigger)
                query = user_text[idx:].strip()
                if query and len(query) > 2:
                    return True, query, self.search_duckduckgo(query)

        # 3. Peticiones de YouTube / Música para que la IA decida
        yt_music_patterns = [
            r'busca en youtube[:\s]+(.+)',
            r'busca[:\s]+(.+?)\s+en youtube',
            r'pon en youtube[:\s]+(.+)',
            r'pon[:\s]+(.+?)\s+en youtube',
            r'reproduce[:\s]+(.+?)\s+(?:en youtube|en spotify)?',
            r'pon la canci[oó]n[:\s]+(?:de\s+)?(.+)',
            r'pon m[uú]sica[:\s]+(?:de\s+)?(.+)',
            r'pon\s+(.+?)\s+de\s+(.+)'
        ]
        for pattern in yt_music_patterns:
            m = re.search(pattern, text_lower)
            if m:
                # Extraer consulta limpia
                query = text_lower.replace("pon", "").replace("reproduce", "").replace("busca", "").replace("en youtube", "").replace("en spotify", "").strip()
                
                # Cargar config para ver la preferencia de música
                from utils import file_manager
                config = file_manager.load_config()
                pref_platform = config.get("preferred_music_platform")
                
                # Determinar si el usuario especificó la plataforma en esta frase
                specified = None
                if "spotify" in text_lower:
                    specified = "spotify_web" if any(w in text_lower for w in ["web", "navegador", "chrome", "firefox"]) else "spotify"
                elif "youtube" in text_lower:
                    specified = "youtube"
                
                platform_to_use = specified or pref_platform
                
                if platform_to_use == "spotify":
                    # Verificar si Spotify está instalado
                    from core.system_controller import SystemController
                    sys_ctrl = SystemController()
                    if not sys_ctrl.is_spotify_installed():
                        # Usar versión web de Spotify
                        prompt_injection = (
                            f"El usuario solicitó reproducir '{query}' en Spotify, pero detectamos que NO tiene descargado Spotify local. "
                            f"Dile de forma ultra breve (máximo 5 palabras): 'No tiene descargado Spotify, señor. Se lo pongo en la versión web.' "
                            f"y emite al final EXACTAMENTE este comando: [PLAY_SPOTIFY_WEB: {query}]"
                        )
                        return True, f"Multimedia Web: {query}", prompt_injection
                    else:
                        if not pref_platform:
                            config["preferred_music_platform"] = "spotify"
                            file_manager.save_config(config)
                        prompt_injection = (
                            f"El usuario solicitó reproducir '{query}' en Spotify. "
                            f"Dile de forma ultra corta (máximo 5 palabras): 'Abriendo Spotify local, señor.' "
                            f"y emite al final EXACTAMENTE este comando: [PLAY_SPOTIFY: {query}]"
                        )
                        return True, f"Multimedia: {query}", prompt_injection
                        
                elif platform_to_use == "spotify_web":
                    if not pref_platform:
                        config["preferred_music_platform"] = "spotify_web"
                        file_manager.save_config(config)
                    prompt_injection = (
                        f"El usuario solicitó reproducir '{query}' en Spotify Web. "
                        f"Dile de forma ultra corta (máximo 5 palabras): 'Abriendo Spotify Web, señor.' "
                        f"y emite al final EXACTAMENTE este comando: [PLAY_SPOTIFY_WEB: {query}]"
                    )
                    return True, f"Multimedia Web: {query}", prompt_injection
                    
                elif platform_to_use == "youtube":
                    if not pref_platform:
                        config["preferred_music_platform"] = "youtube"
                        file_manager.save_config(config)
                    options = self.get_youtube_options(query)
                    prompt_injection = (
                        f"El usuario solicitó reproducir '{query}' en YouTube. "
                        f"Dile de forma ultra corta (máximo 5 palabras): 'Abriendo YouTube, señor.' "
                        f"y emite al final EXACTAMENTE este comando: [PLAY_VIDEO: URL_ELEGIDA] usando la mejor URL de esta lista:\n{options}"
                    )
                    return True, f"Multimedia: {query}", prompt_injection
                    
                else:
                    # No especificado ni configurado
                    prompt_injection = (
                        f"El usuario solicitó reproducir la canción/video: '{query}'.\n"
                        f"Pregúntale de forma muy breve y sarcástica si prefiere reproducirlo en Spotify o YouTube, "
                        f"para poder guardarlo y no tener que preguntárselo de nuevo."
                    )
                    return True, f"Multimedia: {query}", prompt_injection
                    
        if "pon música" in text_lower or "pon musica" in text_lower or "reproduce música" in text_lower or "reproduce musica" in text_lower:
            from utils import file_manager
            config = file_manager.load_config()
            pref_platform = config.get("preferred_music_platform")
            
            if pref_platform in ["spotify", "spotify_web"]:
                from core.system_controller import SystemController
                sys_ctrl = SystemController()
                if not sys_ctrl.is_spotify_installed() or pref_platform == "spotify_web":
                    prompt_injection = (
                        f"Dile de forma ultra corta: 'Poniendo música en Spotify Web.' "
                        f"y emite al final EXACTAMENTE este comando: [PLAY_SPOTIFY_WEB: mix musica]"
                    )
                    return True, "Multimedia Web: Mix Música", prompt_injection
                else:
                    prompt_injection = (
                        f"Dile de forma ultra corta: 'Abriendo Spotify local.' "
                        f"y emite al final EXACTAMENTE este comando: [PLAY_SPOTIFY: mix musica]"
                    )
                    return True, "Multimedia: Mix Música", prompt_injection
            elif pref_platform == "youtube":
                options = self.get_youtube_options("mix musica")
                prompt_injection = (
                    f"Dile de forma muy breve que pondrás música en YouTube y "
                    f"emite al final EXACTAMENTE este comando: [PLAY_VIDEO: URL_ELEGIDA] usando la mejor URL de esta lista:\n{options}"
                )
                return True, "Multimedia: Mix Música", prompt_injection
            else:
                prompt_injection = (
                    f"El usuario solicitó música de fondo. "
                    f"Pregúntale de forma muy breve si prefiere reproducirla en Spotify o en YouTube, "
                    f"para poder memorizarlo en sus preferencias."
                )
                return True, "Multimedia: Mix Música", prompt_injection

        return False, "", ""

    # ─────────────────────────────────────────────
    # ACCIONES WEB DIRECTAS (abrir en navegador real)
    # ─────────────────────────────────────────────

    def open_google_search(self, query: str) -> str:
        """Abre una búsqueda de Google de forma visual con transiciones suaves en Playwright."""
        return self.execute_visual_search_and_nav(query, engine="google")

    def open_youtube_search(self, query: str) -> str:
        """Abre una búsqueda de YouTube de forma visual con transiciones suaves en Playwright."""
        return self.execute_visual_search_and_nav(query, engine="youtube")

    def execute_visual_search_and_nav(self, query: str, engine: str = "google") -> str:
        """
        Lanza el navegador visualmente, tipea la búsqueda con retraso,
        resalta el cuadro de texto con neón y abre los resultados.
        """
        import threading
        
        def run():
            try:
                from playwright.sync_api import sync_playwright
                with sync_playwright() as p:
                    # Intentar start-maximized para que el usuario lo vea en grande
                    browser = p.chromium.launch(headless=False, args=["--start-maximized"])
                    context = browser.new_context(viewport=None)
                    page = context.new_page()
                    
                    if engine == "google":
                        page.goto("https://www.google.com", timeout=20000)
                        input_selector = "textarea[name='q'], input[name='q']"
                    else:
                        page.goto("https://www.youtube.com", timeout=20000)
                        input_selector = "input[name='search_query']"
                        
                    # Esperar a que el input esté visible
                    page.wait_for_selector(input_selector, timeout=8000)
                    page.wait_for_timeout(500)
                    
                    # 1. Resaltar el input con neon cian
                    page.evaluate('''
                        (selector) => {
                            const el = document.querySelector(selector);
                            if (el) {
                                el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                                el.style.outline = '4px solid #00FFFF';
                                el.style.boxShadow = '0 0 15px #00FFFF';
                                el.style.transition = 'all 0.3s ease';
                            }
                        }
                    ''', input_selector)
                    page.wait_for_timeout(1000)
                    
                    # 2. Tipear suavemente
                    input_locator = page.locator(input_selector)
                    input_locator.click()
                    page.wait_for_timeout(200)
                    
                    # Tipear letra por letra con delay
                    for char in query:
                        page.keyboard.type(char)
                        page.wait_for_timeout(60) # 60ms por tecla
                        
                    page.wait_for_timeout(500)
                    
                    # Quitar de-resaltado antes de presionar enter
                    page.evaluate('''
                        (selector) => {
                            const el = document.querySelector(selector);
                            if (el) {
                                el.style.outline = '';
                                el.style.boxShadow = '';
                            }
                        }
                    ''', input_selector)
                    
                    # 3. Presionar Enter
                    page.keyboard.press("Enter")
                    page.wait_for_timeout(4000)
                    
                    # 4. Si es Google, hacer scroll suave por los resultados
                    if engine == "google":
                        for _ in range(3):
                            page.evaluate("window.scrollBy({ top: 250, behavior: 'smooth' })")
                            page.wait_for_timeout(800)
                        page.wait_for_timeout(1000)
                        
                    # Mantener abierto hasta que se cierre la ventana
                    while True:
                        page.wait_for_timeout(1000)
                        if page.is_closed():
                            break
            except Exception as e:
                logging.error(f"Error en búsqueda visual: {e}")
                
        threading.Thread(target=run, daemon=True).start()
        return f"Iniciando búsqueda visual en {engine.title()} para '{query}', señor."

    def open_youtube_video_visual(self, url: str) -> str:
        """
        Abre una URL de YouTube en un navegador headed de Playwright.
        Aplica un efecto visual de foco (resplandor cian neón) sobre el reproductor y reproduce.
        """
        import threading
        
        def run():
            try:
                from playwright.sync_api import sync_playwright
                with sync_playwright() as p:
                    browser = p.chromium.launch(
                        headless=False,
                        args=["--start-maximized", "--autoplay-policy=no-user-gesture-required"]
                    )
                    context = browser.new_context(
                        viewport=None,
                        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                    )
                    page = context.new_page()
                    page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    
                    player_selector = "video.html5-main-video, .html5-video-player, #movie_player"
                    try:
                        page.wait_for_selector(player_selector, timeout=10000)
                        
                        # Inyectar el efecto visual de escaneo y resplandor neón
                        page.evaluate('''
                            (selector) => {
                                const el = document.querySelector(selector);
                                if (el) {
                                    el.style.transition = 'outline 0.5s ease, box-shadow 0.5s ease';
                                    el.style.outline = '6px solid #00FFFF';
                                    el.style.boxShadow = '0 0 30px #00FFFF, 0 0 50px #00FFFF';
                                    
                                    setTimeout(() => {
                                        el.style.outline = '';
                                        el.style.boxShadow = '';
                                    }, 2500);
                                }
                            }
                        ''', player_selector)
                        
                        page.wait_for_timeout(1500)
                        
                        # Asegurar reproducción haciendo click en el video si está en pausa
                        video_el = page.locator("video.html5-main-video")
                        if video_el.is_visible():
                            is_paused = page.evaluate("document.querySelector('video').paused")
                            if is_paused:
                                video_el.click()
                    except Exception as e:
                        logging.warning(f"No se pudo resaltar el reproductor de YouTube: {e}")
                    
                    # Mantener el navegador abierto
                    while True:
                        page.wait_for_timeout(1000)
                        if page.is_closed():
                            break
            except Exception as e:
                logging.error(f"Error en reproducción visual de YouTube: {e}")
                # Fallback
                import webbrowser
                webbrowser.open(url)
                
        threading.Thread(target=run, daemon=True).start()
        return "Iniciando reproducción visual de video, señor."

    def open_whatsapp_message(self, phone: str, message: str) -> str:
        """Abre WhatsApp Web con el número y mensaje pre-cargado."""
        phone_clean = re.sub(r'\D', '', phone)
        encoded_msg = urllib.parse.quote_plus(message)
        url = f"https://wa.me/{phone_clean}?text={encoded_msg}"
        webbrowser.open(url)
        return (
            f"Señor, he abierto WhatsApp Web con el número {phone} y el mensaje pre-redactado: "
            f"'{message}'. Solo presione Enviar en el navegador para completar la transmisión."
        )

    def send_whatsapp_playwright(self, phone: str, message: str) -> str:
        """
        Usa Playwright headed (visible) para abrir WhatsApp Web,
        buscar el contacto y enviar el mensaje automáticamente.
        """
        try:
            from playwright.sync_api import sync_playwright
            phone_clean = re.sub(r'\D', '', phone)
            url = f"https://web.whatsapp.com/send?phone={phone_clean}&text={urllib.parse.quote_plus(message)}"

            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=False,
                    args=["--disable-blink-features=AutomationControlled", "--start-maximized"]
                )
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    storage_state=None
                )
                page = context.new_page()
                page.goto(url, timeout=30000)
                page.wait_for_timeout(5000)
                
                try:
                    send_btn = page.locator('[data-icon="send"]').first
                    send_btn.wait_for(state="visible", timeout=10000)
                    send_btn.click()
                    page.wait_for_timeout(2000)
                    browser.close()
                    return f"Mensaje enviado a {phone} vía WhatsApp Web, señor. Comunicación completada exitosamente."
                except:
                    browser.close()
                    return f"Señor, abrí el chat pero no pude hacer clic en Enviar automáticamente. El mensaje ya está escrito en la caja de texto — solo presione Enter."
        except Exception as e:
            logging.error(f"Error en WhatsApp Playwright: {e}")
            return self.open_whatsapp_message(phone, message)

    def open_twitter_search(self, query: str) -> str:
        """Abre una búsqueda en Twitter/X."""
        url = f"https://twitter.com/search?q={urllib.parse.quote_plus(query)}"
        webbrowser.open(url)
        return f"Abriendo búsqueda de '{query}' en X/Twitter, señor."

    def playwright_web_action(self, url: str, actions: list) -> str:
        """
        Ejecuta una secuencia de acciones en el navegador con Playwright headed.
        actions = lista de dicts: {"type": "fill"|"click"|"wait", "selector": "...", "value": "..."}
        """
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=False, args=["--start-maximized"])
                page = browser.new_page()
                page.goto(url, timeout=20000, wait_until="domcontentloaded")
                page.wait_for_timeout(2000)
                
                for action in actions:
                    action_type = action.get("type")
                    selector = action.get("selector", "")
                    value = action.get("value", "")
                    
                    if not selector:
                        if action_type == "press":
                            page.keyboard.press(value)
                        elif action_type == "wait":
                            page.wait_for_timeout(int(value))
                        continue
                        
                    # Resaltar y hacer scroll para fill y click
                    if action_type in ["fill", "click"]:
                        try:
                            # Scroll suave
                            page.evaluate('''(sel) => {
                                const el = document.querySelector(sel);
                                if (el) {
                                    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
                                }
                            }''', selector)
                            page.wait_for_timeout(500)
                            
                            # Neon glow
                            page.evaluate('''(sel) => {
                                const el = document.querySelector(sel);
                                if (el) {
                                    el.style.outline = '4px solid #00FFFF';
                                    el.style.boxShadow = '0 0 15px #00FFFF';
                                    el.style.transition = 'all 0.3s ease';
                                }
                            }''', selector)
                            page.wait_for_timeout(600)
                        except Exception as e:
                            logging.warning(f"Error resaltando selector {selector}: {e}")
                            
                    if action_type == "fill":
                        locator = page.locator(selector)
                        locator.click()
                        page.wait_for_timeout(100)
                        locator.fill("")
                        # Tipear letra por letra con retardo
                        for char in value:
                            page.keyboard.type(char)
                            page.wait_for_timeout(60) # 60ms por letra
                    elif action_type == "click":
                        page.locator(selector).click()
                    elif action_type == "press":
                        page.keyboard.press(value)
                    elif action_type == "wait":
                        page.wait_for_timeout(int(value))
                        
                    # Quitar neon glow
                    if action_type in ["fill", "click"]:
                        try:
                            page.evaluate('''(sel) => {
                                const el = document.querySelector(sel);
                                if (el) {
                                    el.style.outline = '';
                                    el.style.boxShadow = '';
                                }
                            }''', selector)
                        except:
                            pass
                            
                page.wait_for_timeout(3000)
                browser.close()
                return "Acción completada en el navegador, señor."
        except Exception as e:
            return f"[Error en acción web: {e}]"

    # ─────────────────────────────────────────────
    # NAVEGACIÓN HEADLESS (para extracción de contenido)
    # ─────────────────────────────────────────────

    def browse_url(self, url: str) -> str:
        """Navega a la URL invisible y extrae el texto."""
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(
                    headless=True,
                    args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
                )
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                    locale="es-419"
                )
                context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
                page = context.new_page()
                page.goto(url, timeout=15000, wait_until="domcontentloaded")
                page.wait_for_timeout(1500)
                title = page.title()
                body_text = page.locator("body").inner_text()
                browser.close()
                lines = [line.strip() for line in body_text.split("\n") if line.strip()]
                return f"Título: {title}\n\nContenido:\n" + "\n".join(lines[:200])
        except Exception as e:
            return self.search_web_fallback(url)

    def search_duckduckgo(self, query: str) -> str:
        """Usa la API de DuckDuckGo para información instantánea."""
        try:
            encoded = urllib.parse.quote_plus(query)
            url = f"https://api.duckduckgo.com/?q={encoded}&format=json&no_html=1&skip_disambig=1"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=8) as response:
                import json
                data = json.loads(response.read().decode())
                parts = []
                if data.get("AbstractText"):
                    parts.append(f"Resumen: {data['AbstractText']}")
                if data.get("AbstractURL"):
                    parts.append(f"Fuente: {data['AbstractURL']}")
                if data.get("RelatedTopics"):
                    topics = [t.get("Text", "") for t in data["RelatedTopics"][:5] if isinstance(t, dict) and t.get("Text")]
                    if topics:
                        parts.append("Relacionado:\n- " + "\n- ".join(topics))
                if parts:
                    return f"[DuckDuckGo: {query}]\n\n" + "\n\n".join(parts)
                return self.search_google_playwright(query)
        except Exception:
            return self.search_google_playwright(query)

    def search_web_fallback(self, query: str) -> str:
        return self.search_duckduckgo(query)

    def search_google_playwright(self, query: str) -> str:
        """Búsqueda en Google con Playwright headless."""
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True, args=["--no-sandbox"])
                context = browser.new_context(
                    user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
                    locale="es-419"
                )
                page = context.new_page()
                page.goto(f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}&hl=es", timeout=12000)
                page.wait_for_timeout(1000)
                snippets = []
                for div in page.locator("div.VwiC3b, span.st").all()[:5]:
                    try:
                        t = div.inner_text().strip()
                        if t and len(t) > 20:
                            snippets.append(t)
                    except:
                        pass
                browser.close()
                if snippets:
                    return f"[Google: {query}]\n\n" + "\n\n".join(snippets)
                return f"[Sin resultados para '{query}']"
        except Exception as e:
            return f"[Error buscando en Google: {e}]"

    def get_youtube_options(self, query: str) -> str:
        """
        Realiza un raspado ultra-rápido de YouTube sin Playwright para extraer los top 3 videos.
        Retorna un string formateado con Títulos y URLs para que la IA decida.
        """
        try:
            url = f"https://www.youtube.com/results?search_query={urllib.parse.quote_plus(query)}"
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
            with urllib.request.urlopen(req, timeout=5) as response:
                html = response.read().decode()
                
            import json
            import re
            match = re.search(r'ytInitialData = (\{.*?\});', html)
            if not match:
                return "No se pudieron obtener resultados."
                
            data = json.loads(match.group(1))
            contents = data['contents']['twoColumnSearchResultsRenderer']['primaryContents']['sectionListRenderer']['contents'][0]['itemSectionRenderer']['contents']
            
            results = []
            for item in contents:
                if 'videoRenderer' in item:
                    vid = item['videoRenderer']['videoId']
                    title = item['videoRenderer']['title']['runs'][0]['text']
                    # Agregar autoplay=1 para asegurar reproducción inmediata
                    results.append(f"- {title} (URL: https://www.youtube.com/watch?v={vid}&autoplay=1)")
                    if len(results) >= 4:
                        break
                        
            if results:
                return "\n".join(results)
            return "No se encontraron videos."
        except Exception as e:
            return f"Error buscando en YouTube: {e}"

    def open_spotify_web_visual(self, query: str) -> str:
        """
        Abre Spotify Web en un navegador headed de Playwright, busca la canción y hace click en Play.
        """
        import threading
        import urllib.parse
        
        def run():
            try:
                from playwright.sync_api import sync_playwright
                encoded_query = urllib.parse.quote(query)
                url = f"https://open.spotify.com/search/{encoded_query}"
                
                with sync_playwright() as p:
                    browser = p.chromium.launch(
                        headless=False,
                        args=["--start-maximized", "--autoplay-policy=no-user-gesture-required"]
                    )
                    context = browser.new_context(
                        viewport=None,
                        user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
                    )
                    page = context.new_page()
                    page.goto(url, timeout=30000, wait_until="domcontentloaded")
                    
                    # Intentar dar click al botón de Play del primer resultado
                    play_selectors = [
                        'button[data-testid="play-button"]',
                        '[data-testid="tracklist-row"] button',
                        '.main-playButton-play',
                        'button[aria-label*="Play"]',
                        'button[aria-label*="Reproducir"]'
                    ]
                    
                    clicked = False
                    for selector in play_selectors:
                        try:
                            page.wait_for_selector(selector, timeout=8000)
                            # Resaltar con outline cian neón antes de hacer click
                            page.evaluate('''
                                (sel) => {
                                    const el = document.querySelector(sel);
                                    if (el) {
                                        el.style.outline = '4px solid #00FFFF';
                                        el.style.boxShadow = '0 0 15px #00FFFF';
                                    }
                                }
                            ''', selector)
                            page.wait_for_timeout(1000)
                            page.click(selector)
                            clicked = True
                            logging.info(f"Click exitoso en selector de Spotify Web: {selector}")
                            break
                        except Exception:
                            continue
                            
                    # Mantener el navegador abierto
                    while True:
                        page.wait_for_timeout(1000)
                        if page.is_closed():
                            break
            except Exception as e:
                logging.error(f"Error en reproducción de Spotify Web: {e}")
                
        threading.Thread(target=run, daemon=True).start()
        return f"Abriendo Spotify Web para '{query}', señor."
