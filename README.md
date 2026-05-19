# Jhorvix - Asistente de Inteligencia Artificial (Fase 1: El Cuerpo)

Este repositorio contiene la **Fase 1 (El Cuerpo Base)** de Jhorvix, un asistente de IA de escritorio desarrollado en Python.
Esta fase está diseñada estrictamente para ser **100% agnóstica al sistema operativo** (funciona en Linux, Windows y macOS sin modificaciones).

## Características de la Fase 1
*   **Arquitectura Multi-API (Patrón Estrategia):** Soporte nativo para `Google Gemini` y `DeepSeek`, enrutable de manera transparente mediante configuración.
*   **UI Premium HUD:** Interfaz gráfica flotante (overlay) sin bordes, transparente y arrastrable construida con `CustomTkinter`.
*   **Gestor de Archivos Seguro:** Todo el manejo de rutas internas se realiza con la librería `pathlib` para garantizar compatibilidad multiplataforma absoluta.
*   **Reactor Visual:** Orbe de estado tipo HUD animado fluidamente a ~25fps, que reacciona a los estados de reposo y procesamiento.
*   **Memoria Conversacional:** El asistente mantiene el contexto de la charla utilizando el historial nativo de sesión.
*   **Setup Wizard Dinámico:** Sistema de primer inicio que detecta falta de configuraciones y solicita nombre del usuario y API Key específica de forma interactiva.

## Estructura del Proyecto
```
jhorvix/
├── main.py                  # Punto de entrada y chequeo de setup
├── config.json              # Configuración (Tema, IA, Humor)
├── core/                    # El Cerebro
│   ├── agent.py             # Enrutador inteligente
│   ├── api_clients.py       # Estrategias (Gemini / DeepSeek)
│   └── prompter.py          # Constructor del System Prompt
├── ui/                      # El Rostro
│   ├── main_window.py       # Ventana principal HUD (CustomTkinter)
│   ├── components.py        # Reactor Visual animado
│   └── setup_dialog.py      # Asistente de primera ejecución
└── utils/                   # Herramientas
    └── file_manager.py      # Operaciones con pathlib
```

## Instalación y Ejecución

1. Clonar el repositorio:
   ```bash
   git clone <tu-repo>
   cd jhorvix
   ```
2. Crear y activar el entorno virtual:
   ```bash
   python -m venv venv
   # En Windows:
   venv\Scripts\activate
   # En Linux/Mac:
   source venv/bin/activate
   ```
3. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```
4. Ejecutar la aplicación:
   ```bash
   python main.py
   ```
   *(En el primer inicio, Jhorvix abrirá un asistente de configuración para solicitar tu nombre y la API Key del proveedor configurado).*

## Configuración (`config.json`)
Puedes alternar el comportamiento editando el archivo `config.json`:
*   `"api_provider"`: Cambia entre `"gemini"` y `"deepseek"`. El wizard te pedirá la llave correcta automáticamente.
*   `"humor_level"`: Nivel de sarcasmo o humor de la IA (1 al 10).
