import os
import logging
from pathlib import Path
from utils import file_manager
from skills import excel_reader
from skills import file_writer
from core.system_controller import SystemController
from core.browser_controller import BrowserController
import pandas as pd

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def resolver_ruta_archivo(ruta_sugerida: str) -> str:
    """
    Resuelve una ruta de archivo. Si es relativa, la sitúa en el entorno de trabajo actual del usuario (workspace_path).
    """
    path_obj = Path(ruta_sugerida)
    if path_obj.is_absolute():
        return str(path_obj.resolve())
        
    config = file_manager.load_config()
    ws_path = config.get("workspace_path")
    if ws_path:
        target_dir = Path(ws_path)
    else:
        target_dir = file_manager.get_project_root()
        
    return str((target_dir / path_obj).resolve())

def notificar_ui_accion(token_accion: str):
    """
    Envía un token especial a la UI para disparar efectos visuales en tiempo real.
    """
    from core import agent
    if agent.active_ui:
        agent.active_ui.after(0, lambda: agent.active_ui._on_chunk_received(token_accion))

def notificar_ui_voz(frase: str):
    """
    Hace que el sintetizador de voz de la UI empiece a hablar antes/durante la tarea para feedback inmediato.
    """
    from core import agent
    if agent.active_ui:
        agent.active_ui.after(0, lambda: agent.active_ui.speaker.speak(frase))

# === DECLARACIÓN DE HERRAMIENTAS PARA EL LLM ===

def crear_documento_word(nombre_o_ruta: str, titulo: str, contenido: str) -> str:
    """
    Crea un documento de Microsoft Word (.docx) con un título y contenido de texto estructurado en el disco local.
    Use esta herramienta cuando el usuario pida redactar, hacer, crear o guardar un documento de Word (.docx).
    
    Args:
        nombre_o_ruta: Nombre del archivo (ej. 'resumen.docx') o la ruta completa en el sistema.
        titulo: Título principal en la parte superior del documento.
        contenido: El cuerpo del texto. Puede usar salto de línea y viñetas (líneas con - ).
    """
    ruta_completa = resolver_ruta_archivo(nombre_o_ruta)
    logging.info(f"Herramienta crear_documento_word llamada para: {ruta_completa}")
    notificar_ui_accion(f"[SYSTEM_SCANNING_FILE:{ruta_completa}]")
    notificar_ui_voz("Redactando el documento de Word en su disco, señor.")
    return file_writer.escribir_word(ruta_completa, titulo, contenido)

def crear_archivo_texto(nombre_o_ruta: str, contenido: str) -> str:
    """
    Crea o sobrescribe un archivo de texto plano o markdown (.txt, .md, .py) en el disco local del usuario.
    Use esta herramienta cuando el usuario pida guardar texto, notas o código en un archivo de texto.
    
    Args:
        nombre_o_ruta: Nombre del archivo (ej. 'notas.txt') o la ruta completa.
        contenido: El contenido textual a escribir en el archivo.
    """
    ruta_completa = resolver_ruta_archivo(nombre_o_ruta)
    logging.info(f"Herramienta crear_archivo_texto llamada para: {ruta_completa}")
    notificar_ui_accion(f"[SYSTEM_SCANNING_FILE:{ruta_completa}]")
    notificar_ui_voz("Guardando el archivo de texto en el disco, señor.")
    return file_writer.escribir_texto(ruta_completa, contenido)

def leer_archivo_excel_cobranzas(criterio_busqueda: str = "") -> str:
    """
    Escanea y consulta el archivo Excel local de cobranzas de la empresa para ver las deudas de clientes, saldos, facturas o estados de pago.
    Use esta herramienta siempre que el usuario pregunte por deudas de clientes, saldos, facturas por cobrar o cuentas de cobranzas.
    
    Args:
        criterio_busqueda: Nombre del cliente o parte de él para filtrar la búsqueda (ej. 'Juan'). Dejar en blanco para ver todo.
    """
    logging.info(f"Herramienta leer_archivo_excel_cobranzas llamada para: '{criterio_busqueda}'")
    notificar_ui_accion("[SYSTEM_SCANNING_FILE:Excel Cobranzas]")
    notificar_ui_voz(f"Consultando base de cobranzas para {criterio_busqueda if criterio_busqueda else 'todos los clientes'}, señor.")
    return excel_reader.buscar_historial_cliente(criterio_busqueda)

def leer_archivo_local(nombre_o_ruta: str) -> str:
    """
    Lee y extrae el texto de un archivo local de texto, código o datos (.txt, .md, .py, .csv, .json, .xlsx) en el disco del usuario.
    Use esta herramienta cuando el usuario pida leer, revisar, resumir, ver o analizar un archivo de su disco.
    
    Args:
        nombre_o_ruta: Nombre del archivo o ruta absoluta del archivo local a leer.
    """
    ruta_completa = resolver_ruta_archivo(nombre_o_ruta)
    logging.info(f"Herramienta leer_archivo_local llamada para: {ruta_completa}")
    notificar_ui_accion(f"[SYSTEM_SCANNING_FILE:{ruta_completa}]")
    notificar_ui_voz(f"Analizando el contenido de {os.path.basename(ruta_completa)}, señor.")
    
    try:
        if not os.path.exists(ruta_completa):
            return f"Error: El archivo no existe en la ruta: {ruta_completa}"
            
        if ruta_completa.endswith(('.xlsx', '.xls')):
            df = pd.read_excel(ruta_completa)
            return f"=== VISTA PREVIA EXCEL ({os.path.basename(ruta_completa)}) ===\n" + df.head(50).to_markdown() + "\n=== FIN VISTA PREVIA ==="
            
        with open(ruta_completa, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read(20000)
        return f"=== CONTENIDO DEL ARCHIVO ({ruta_completa}) ===\n{content}\n=== FIN DEL ARCHIVO ==="
    except Exception as e:
        return f"Error al leer el archivo: {e}"

def buscar_en_internet(consulta: str) -> str:
    """
    Busca información en internet (DuckDuckGo y Google) para obtener datos actualizados del mundo, noticias, información pública o páginas web.
    Use esta herramienta cuando el usuario le pida investigar, buscar en internet o información que no conozca en su entrenamiento local.
    
    Args:
        consulta: La consulta de búsqueda exacta.
    """
    logging.info(f"Herramienta buscar_en_internet llamada para: {consulta}")
    notificar_ui_accion(f"[SYSTEM_SCANNING_WEB:{consulta}]")
    notificar_ui_voz(f"Consultando en la red sobre {consulta}, señor.")
    browser = BrowserController()
    return browser.search_duckduckgo(consulta)

def abrir_aplicacion(app_name: str) -> str:
    """
    Abre o inicia una aplicación instalada localmente en el sistema Windows del usuario (ej. calculadora, bloc de notas, chrome, excel, word, paint, etc.).
    Use esta herramienta cuando el usuario pida abrir, iniciar o lanzar una aplicación de escritorio.
    
    Args:
        app_name: El nombre de la aplicación a abrir.
    """
    logging.info(f"Herramienta abrir_aplicacion llamada para: {app_name}")
    notificar_ui_voz(f"Iniciando {app_name}, señor.")
    sys_ctrl = SystemController()
    success, msg = sys_ctrl.smart_launch_app(app_name)
    if success:
        return msg
    else:
        return f"[UNKNOWN_APP: {app_name}]"

def abrir_sitio_web(url_o_nombre: str) -> str:
    """
    Abre una URL o sitio web conocido en el navegador predeterminado del usuario de forma visible (ej. youtube, google, github, etc.).
    Use esta herramienta cuando el usuario pida abrir un sitio web o navegar a una URL específica de forma visible en su monitor.
    
    Args:
        url_o_nombre: La URL completa (https://...) o el nombre del sitio web (ej. 'youtube', 'facebook').
    """
    logging.info(f"Herramienta abrir_sitio_web llamada para: {url_o_nombre}")
    notificar_ui_voz(f"Abriendo {url_o_nombre} en su navegador, señor.")
    sys_ctrl = SystemController()
    if url_o_nombre.startswith(("http://", "https://")):
        import webbrowser
        try:
            webbrowser.open(url_o_nombre)
            return f"Abriendo {url_o_nombre} en su navegador, señor."
        except Exception as e:
            return f"Error al abrir sitio web: {e}"
            
    res = sys_ctrl.try_open_website(f"abre {url_o_nombre}")
    if res:
        return res
    return f"Error: No se pudo abrir el sitio web '{url_o_nombre}'."

def establecer_entorno_trabajo(ruta: str) -> str:
    """
    Configura y actualiza el directorio o carpeta de trabajo local del usuario en config.json.
    Esto permite resolver archivos relativos y escanear archivos en esta carpeta.
    Use esta herramienta cuando el usuario diga que su entorno de trabajo está en cierta ruta.
    
    Args:
        ruta: La ruta absoluta a la carpeta o directorio.
    """
    logging.info(f"Herramienta establecer_entorno_trabajo llamada para: {ruta}")
    from core.agent import actualizar_entorno_trabajo
    return actualizar_entorno_trabajo(ruta)

# Lista de todas las herramientas a exportar para el LLM
TODAS_LAS_HERRAMIENTAS = [
    crear_documento_word,
    crear_archivo_texto,
    leer_archivo_excel_cobranzas,
    leer_archivo_local,
    buscar_en_internet,
    abrir_aplicacion,
    abrir_sitio_web,
    establecer_entorno_trabajo
]

# Mapa de nombres de función a funciones de Python para DeepSeek / OpenAI
FUNCIONES_MAPEADAS = {
    "crear_documento_word": crear_documento_word,
    "crear_archivo_texto": crear_archivo_texto,
    "leer_archivo_excel_cobranzas": leer_archivo_excel_cobranzas,
    "leer_archivo_local": leer_archivo_local,
    "buscar_en_internet": buscar_en_internet,
    "abrir_aplicacion": abrir_aplicacion,
    "abrir_sitio_web": abrir_sitio_web,
    "establecer_entorno_trabajo": establecer_entorno_trabajo
}

# Esquemas de herramientas compatibles con DeepSeek/OpenAI
DEEPSEEK_TOOLS_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "crear_documento_word",
            "description": "Crea un documento de Microsoft Word (.docx) con un título y contenido de texto en el disco local.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre_o_ruta": {"type": "string", "description": "Nombre del archivo (ej. 'resumen.docx') o ruta completa."},
                    "titulo": {"type": "string", "description": "Título principal del documento."},
                    "contenido": {"type": "string", "description": "El cuerpo de texto del documento (admite saltos de línea y viñetas)."}
                },
                "required": ["nombre_o_ruta", "titulo", "contenido"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "crear_archivo_texto",
            "description": "Crea o sobrescribe un archivo de texto plano o markdown (.txt, .md, .py) en el disco local.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre_o_ruta": {"type": "string", "description": "Nombre del archivo (ej. 'notas.txt') o ruta completa."},
                    "contenido": {"type": "string", "description": "Contenido textual completo a guardar."}
                },
                "required": ["nombre_o_ruta", "contenido"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "leer_archivo_excel_cobranzas",
            "description": "Consulta el archivo Excel local de cobranzas para deudas, saldos y pagos de clientes de la empresa.",
            "parameters": {
                "type": "object",
                "properties": {
                    "criterio_busqueda": {"type": "string", "description": "Nombre del cliente a buscar. Dejar en blanco para ver todo."}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "leer_archivo_local",
            "description": "Lee el texto de un archivo local (.txt, .md, .py, .csv, .json, .xlsx) del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "nombre_o_ruta": {"type": "string", "description": "Nombre del archivo o ruta completa."}
                },
                "required": ["nombre_o_ruta"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "buscar_en_internet",
            "description": "Busca información actualizada en internet sobre noticias, conocimientos generales o sitios web.",
            "parameters": {
                "type": "object",
                "properties": {
                    "consulta": {"type": "string", "description": "La consulta de búsqueda."}
                },
                "required": ["consulta"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "abrir_aplicacion",
            "description": "Abre una aplicación de Windows (calculadora, bloc de notas, chrome, excel, word, etc.).",
            "parameters": {
                "type": "object",
                "properties": {
                    "app_name": {"type": "string", "description": "Nombre de la aplicación a abrir."}
                },
                "required": ["app_name"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "abrir_sitio_web",
            "description": "Abre una URL o sitio web (youtube, google, github, etc.) en el navegador del usuario.",
            "parameters": {
                "type": "object",
                "properties": {
                    "url_o_nombre": {"type": "string", "description": "URL completa o nombre del sitio web."}
                },
                "required": ["url_o_nombre"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "establecer_entorno_trabajo",
            "description": "Configura y actualiza el directorio o carpeta de trabajo del usuario en config.json.",
            "parameters": {
                "type": "object",
                "properties": {
                    "ruta": {"type": "string", "description": "Ruta absoluta de la carpeta."}
                },
                "required": ["ruta"]
            }
        }
    }
]
