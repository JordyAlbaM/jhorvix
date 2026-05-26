import io
import wave
import numpy as np
import sounddevice as sd
import speech_recognition as sr
import threading
import logging
import time

class JhorvixListener:
    """
    Módulo encargado de escuchar de forma continua en segundo plano usando sounddevice.
    Detecta aplausos (picos rápidos de volumen) y habla (VAD en memoria + Google speech recognition).
    """
    
    def __init__(self, on_clap_callback=None, on_command_callback=None):
        self.recognizer = sr.Recognizer()
        self.on_clap = on_clap_callback
        self.on_command = on_command_callback
        self.is_listening = False
        self.is_active = True # Estado de Jhorvix (Activo o Suspendido)
        
        # Parámetros de audio
        self.sample_rate = 16000
        self.block_size = 1024 # 64ms por bloque
        
        # Umbrales
        self.clap_threshold = 0.35
        self.background_noise_level = 0.03
        self.vad_threshold = 0.075
        self.silence_limit = 0.8 # Segundos de silencio para cortar la frase
        
        # Estado de VAD
        self.recording_buffer = []
        self.in_speech = False
        self.silence_blocks = 0
        self.max_silence_blocks = int(self.silence_limit * (self.sample_rate / self.block_size))
        
        # Historial de volumen para clap detection
        self.vol_history = [0.0] * 5
        self.last_clap_time = 0
        self.last_single_clap_time = 0  # Timestamp del primer aplauso detectado
        
        # Detectar el micrófono real automáticamente
        self.mic_device = self._find_real_microphone()
        
        # Hilo de escucha continua
        self.stream = None
        self.thread = None
        self.start_background_listening()

    def _find_real_microphone(self):
        """
        Busca micrófonos reales en el sistema, ignorando loopback, altavoces, y
        asignadores del sistema. Solo considera APIs estables: MME (hostapi 0)
        y DirectSound (hostapi 1). Devuelve una lista ordenada de (prioridad, índice, nombre).
        """
        try:
            devices = sd.query_devices()
            hostapis = sd.query_hostapis()
            candidates = []
            
            for i, d in enumerate(devices):
                if d['max_input_channels'] <= 0:
                    continue
                
                # Solo aceptar MME (0) y DirectSound (1) - WDM-KS y WASAPI dan problemas
                hostapi_idx = d.get('hostapi', -1)
                if hostapi_idx not in (0, 1):
                    continue
                    
                name_lower = d['name'].lower()
                
                # Saltar dispositivos que NO son micrófonos reales
                skip_keywords = [
                    "mezcla", "stereo mix",           # Loopback
                    "altavoz", "speaker",              # Altavoces
                    "asignador",                       # Asignador del sistema
                    "controlador primario",            # Generic fallback
                ]
                if any(kw in name_lower for kw in skip_keywords):
                    continue
                
                # Priorizar dispositivos con "mic" o "auricular" en el nombre
                is_named_mic = "mic" in name_lower or "auricular" in name_lower
                # Priorizar MME sobre DirectSound por estabilidad
                is_mme = hostapi_idx == 0
                
                priority = 0
                if is_named_mic:
                    priority += 10
                if is_mme:
                    priority += 5
                    
                candidates.append((priority, i, d['name']))
            
            if candidates:
                candidates.sort(key=lambda x: x[0], reverse=True)
                for prio, idx, name in candidates:
                    logging.info(f"  Candidato mic: [{idx}] {name} (prioridad={prio})")
                return candidates
            else:
                logging.warning("No se encontro microfono real, se usara dispositivo por defecto.")
                return []
                
        except Exception as e:
            logging.error(f"Error buscando microfono real: {e}")
            return []

    def start_background_listening(self):
        """Inicia el hilo secundario para captura continua."""
        self.is_listening = True
        self.thread = threading.Thread(target=self._run_stream, daemon=True)
        self.thread.start()

    def stop_background_listening(self):
        """Detiene la escucha continua."""
        self.is_listening = False
        if self.stream:
            try:
                self.stream.stop()
                self.stream.close()
            except Exception:
                pass

    def set_active_state(self, active: bool):
        """Cambia el modo de filtrado de comandos del listener."""
        self.is_active = active
        # Limpiar buffers para evitar falsos disparos en la transición
        self.recording_buffer = []
        self.in_speech = False
        self.silence_blocks = 0

    def _run_stream(self):
        """Abre el stream de sounddevice intentando cada micrófono candidato con fallback."""
        def callback(indata, frames, time_info, status):
            if status:
                logging.warning(f"Audio status warning: {status}")
            self._process_audio_block(indata)

        base_kwargs = dict(
            samplerate=self.sample_rate,
            blocksize=self.block_size,
            channels=1,
            dtype='float32',
            callback=callback
        )
        
        # Construir lista de dispositivos a probar: candidatos detectados + default al final
        devices_to_try = []
        if isinstance(self.mic_device, list):
            devices_to_try = [(idx, name) for _, idx, name in self.mic_device]
        devices_to_try.append((None, "dispositivo por defecto del sistema"))
        
        for dev_idx, dev_name in devices_to_try:
            if not self.is_listening:
                return
            try:
                kwargs = dict(base_kwargs)
                if dev_idx is not None:
                    kwargs['device'] = dev_idx
                logging.info(f"Intentando abrir stream con [{dev_idx}] {dev_name}...")
                self.stream = sd.InputStream(**kwargs)
                with self.stream:
                    logging.info(f"Stream abierto exitosamente con [{dev_idx}] {dev_name}")
                    while self.is_listening:
                        time.sleep(0.1)
                return  # Si sale del loop es porque se detuvo normalmente
            except Exception as e:
                logging.warning(f"No se pudo abrir [{dev_idx}] {dev_name}: {e}")
                continue
        
        logging.error("No se pudo abrir ningun dispositivo de audio. Listener desactivado.")
        self.is_listening = False

    def _process_audio_block(self, indata):
        """Analiza un bloque de audio de 64ms."""
        # Clonar datos
        samples = indata.flatten()
        
        # Calcular el valor absoluto medio (energía del bloque)
        mean_abs = np.mean(np.abs(samples))
        
        # Pico absoluto de las muestras brutas
        peak = np.max(np.abs(samples))
        
        # Adaptar nivel de ruido de fondo de forma dinámica si no está hablando
        if not self.in_speech:
            self.background_noise_level = 0.95 * self.background_noise_level + 0.05 * mean_abs
            # Umbral dinámico: al menos 0.025, o 2.5 veces el nivel de ruido promedio
            self.vad_threshold = max(0.025, self.background_noise_level * 2.5)
            
        # Suavizado de muestras usando una media móvil de 5 muestras para filtrar clicks/pops de un solo sample (estática Bluetooth)
        smoothed = np.convolve(np.abs(samples), np.ones(5)/5.0, mode='same')
        smoothed_peak = np.max(smoothed)
        
        # 1. DETECCIÓN DE APLAUSO (Spike de volumen corto y fuerte)
        # Usamos smoothed_peak para evitar disparar con clicks de estática
        current_time = time.time()
        avg_prev = np.mean(self.vol_history)
        crest_factor = smoothed_peak / (mean_abs + 1e-5)
        
        # Contar muestras sobre 0.1 para verificar el ancho de banda del pico (aplauso real vs click de 1 sample)
        samples_above_01 = np.sum(np.abs(samples) > 0.1)
        
        if (smoothed_peak > self.clap_threshold and 
            crest_factor > 4.5 and 
            smoothed_peak > (avg_prev * 5.0) and 
            samples_above_01 >= 25):
            
            # Debounce mínimo de 0.15s para no contar un solo aplauso largo como dos
            if (current_time - self.last_clap_time) > 0.15:
                time_since_first = current_time - self.last_single_clap_time
                if 0.15 <= time_since_first <= 0.8:
                    logging.info(f"¡Doble aplauso detectado! Intervalo: {time_since_first:.2f}s, Pico: {smoothed_peak:.2f}, Crest: {crest_factor:.2f}, Muestras>0.1: {samples_above_01}")
                    self.last_single_clap_time = 0  # Consumido
                    self.last_clap_time = current_time  # Evitar disparos múltiples
                    if self.on_clap:
                        self.on_clap()
                else:
                    # Guardar como primer aplauso candidato
                    logging.info(f"Primer aplauso detectado... esperando segundo. Pico: {smoothed_peak:.2f}, Crest: {crest_factor:.2f}, Muestras>0.1: {samples_above_01}")
                    self.last_single_clap_time = current_time
                    self.last_clap_time = current_time
                    
        # Actualizar historial de volumen usando smoothed_peak
        self.vol_history.pop(0)
        self.vol_history.append(smoothed_peak)
        
        # 2. DETECCIÓN DE VOZ (VAD basada en la energía media del bloque)
        if mean_abs > self.vad_threshold:
            if not self.in_speech:
                logging.info(f"Voz detectada (Nivel Medio: {mean_abs:.3f}, Umbral: {self.vad_threshold:.3f}). Grabando...")
                self.in_speech = True
            self.recording_buffer.append(samples)
            self.silence_blocks = 0
        else:
            if self.in_speech:
                self.recording_buffer.append(samples)
                self.silence_blocks += 1
                if self.silence_blocks >= self.max_silence_blocks:
                    # Fin de la frase
                    logging.info(f"Silencio detectado (Nivel Medio: {mean_abs:.3f}, Umbral: {self.vad_threshold:.3f}). Procesando audio...")
                    audio_data = np.concatenate(self.recording_buffer)
                    
                    # Reiniciar estado
                    self.in_speech = False
                    self.recording_buffer = []
                    self.silence_blocks = 0
                    
                    # Transcribir de forma asíncrona
                    threading.Thread(
                        target=self._transcribe_and_dispatch, 
                        args=(audio_data,), 
                        daemon=True
                    ).start()

    def _transcribe_and_dispatch(self, audio_data):
        """Convierte numpy float32 a WAV en memoria y lo transcribe usando Google Speech Recognition."""
        if len(audio_data) < self.sample_rate * 0.4:
            # Demasiado corto para ser un comando hablado (>400ms)
            return

        try:
            # 1. Normalizar audio para evitar distorsiones
            max_val = np.max(np.abs(audio_data))
            if max_val > 0:
                audio_data = audio_data / max_val
                
            # 2. Convertir a int16 PCM
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            # 3. Empacar en BytesIO como WAV
            wav_io = io.BytesIO()
            with wave.open(wav_io, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2) # 16-bit
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_int16.tobytes())
            wav_io.seek(0)
            
            # 4. Transcribir usando speech_recognition
            with sr.AudioFile(wav_io) as source:
                audio = self.recognizer.record(source)
                
            text = self.recognizer.recognize_google(audio, language="es-ES")
            logging.info(f"Transcripción de fondo: '{text}'")
            
            if self.on_command:
                self.on_command(text)
                
        except sr.UnknownValueError:
            # Ruido no identificado
            pass
        except sr.RequestError as e:
            logging.error(f"Error de conexión en reconocimiento continuo: {e}")
        except Exception as e:
            logging.error(f"Error procesando transcripción en memoria: {e}")

    def listen(self) -> str:
        """
        Método legado sincrónico requerido por compatibilidad.
        Como ahora escuchamos de forma continua en segundo plano,
        este método puede simular una grabación manual rápida o retornar vacío.
        """
        # Graba 4 segundos de forma sincrónica para el botón manual
        try:
            logging.info("Grabación sincrónica manual activada...")
            rec_kwargs = dict(samplerate=self.sample_rate, channels=1, dtype='float32')
            # Extraer el mejor dispositivo de la lista de candidatos
            if isinstance(self.mic_device, list) and len(self.mic_device) > 0:
                best_dev_idx = self.mic_device[0][1]  # (priority, index, name)
                rec_kwargs['device'] = best_dev_idx
            recording = sd.rec(int(4.0 * self.sample_rate), **rec_kwargs)
            sd.wait()
            
            # Normalizar y convertir
            audio_data = recording.flatten()
            max_val = np.max(np.abs(audio_data))
            if max_val > 0:
                audio_data = audio_data / max_val
            audio_int16 = (audio_data * 32767).astype(np.int16)
            
            wav_io = io.BytesIO()
            with wave.open(wav_io, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(self.sample_rate)
                wf.writeframes(audio_int16.tobytes())
            wav_io.seek(0)
            
            with sr.AudioFile(wav_io) as source:
                audio = self.recognizer.record(source)
            text = self.recognizer.recognize_google(audio, language="es-ES")
            return text
        except Exception as e:
            logging.error(f"Error en grabación manual sincrónica: {e}")
            return ""
