import asyncio
import os
import tempfile
import threading
import queue
import pygame
import edge_tts

class JhorvixSpeaker:
    """Módulo encargado de darle voz a Jhorvix usando Edge-TTS (Neural Voices) con soporte de Streaming en Cola."""
    
    def __init__(self):
        # Voz masculina profesional y seria en Español
        self.voice = "es-MX-JorgeNeural"
        
        # Inicializar el mezclador de audio
        pygame.mixer.init()
        
        # Cola de oraciones para procesamiento continuo
        self.speech_queue = queue.Queue()
        self._worker_thread = threading.Thread(target=self._process_queue)
        self._worker_thread.daemon = True
        self._worker_thread.start()

    def speak(self, text: str):
        """
        Habla inmediatamente, cancelando cualquier audio anterior o en cola.
        Usado para saludos o alertas urgentes.
        """
        if not text.strip():
            return
            
        # Limpiar la cola pendiente
        with self.speech_queue.mutex:
            self.speech_queue.queue.clear()
            
        # Detener audio actual
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            pygame.mixer.music.unload()

        self.speak_queue(text)

    def speak_queue(self, text: str):
        """Añade un fragmento de texto a la cola para ser hablado progresivamente."""
        import re
        clean_text = re.sub(r'\[PLAY_VIDEO:.*?\]', '', text)
        clean_text = re.sub(r'\[PLAY_SPOTIFY:.*?\]', '', clean_text)
        clean_text = clean_text.replace("*", "").replace("#", "").replace("_", "").strip()
        if clean_text:
            self.speech_queue.put(clean_text)

    def _process_queue(self):
        """Hilo en bucle que consume la cola y genera el audio secuencialmente."""
        import sys
        while True:
            text = self.speech_queue.get()
            try:
                if hasattr(sys, 'is_finalizing') and sys.is_finalizing():
                    self.speech_queue.task_done()
                    break
                asyncio.run(self._generate_and_play(text))
            except RuntimeError as e:
                if "interpreter shutdown" in str(e):
                    self.speech_queue.task_done()
                    break
            except Exception as e:
                pass
            finally:
                self.speech_queue.task_done()

    async def _generate_and_play(self, text: str):
        communicate = edge_tts.Communicate(text, self.voice, rate="+5%") # Ligeramente más rápido
        
        # Archivo temporal para guardar el audio
        temp_path = ""
        with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as temp_file:
            temp_path = temp_file.name
            
        try:
            await communicate.save(temp_path)
            
            # Asegurar inicialización del mezclador
            if not pygame.mixer.get_init():
                try:
                    pygame.mixer.init()
                except Exception as init_err:
                    print(f"Error initializing mixer: {init_err}")
            
            # Reproducir usando pygame
            pygame.mixer.music.load(temp_path)
            pygame.mixer.music.play()
            
            # Esperar a que termine de hablar
            while pygame.mixer.music.get_busy():
                pygame.time.Clock().tick(10)
                
            pygame.mixer.music.unload()
        except Exception as e:
            if "interpreter shutdown" not in str(e):
                print(f"TTS Error: {e}")
        finally:
            # Limpiar archivo temporal
            try:
                if os.path.exists(temp_path):
                    os.remove(temp_path)
            except Exception:
                pass
