import sounddevice as sd
import numpy as np
import time

print("Monitoreando dispositivo 1 para estadísticas de aplausos vs clicks...")
print("Da algunos aplausos y quédate en silencio para ver qué se imprime.")
print("-" * 70)

def callback(indata, frames, time_info, status):
    samples = indata.flatten()
    peak = np.max(np.abs(samples))
    mean_abs = np.mean(np.abs(samples))
    
    # Suavizado
    smoothed = np.convolve(np.abs(samples), np.ones(5)/5.0, mode='same')
    smoothed_peak = np.max(smoothed)
    crest_factor = smoothed_peak / (mean_abs + 1e-5)
    
    # Contar muestras sobre un umbral
    samples_above_01 = np.sum(np.abs(samples) > 0.1)
    samples_above_02 = np.sum(np.abs(samples) > 0.2)
    
    if peak > 0.15:
        print(f"Peak: {peak:.3f} | Smoothed: {smoothed_peak:.3f} | Mean: {mean_abs:.4f} | Crest: {crest_factor:.1f} | >0.1: {samples_above_01} | >0.2: {samples_above_02}")

try:
    with sd.InputStream(device=1, channels=1, samplerate=16000, blocksize=1024, callback=callback):
        # Monitorear por 15 segundos
        time.sleep(15)
except KeyboardInterrupt:
    pass
except Exception as e:
    print(f"Error: {e}")
