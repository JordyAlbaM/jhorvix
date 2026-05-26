import os
import logging
from pathlib import Path
from utils import file_manager

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def escribir_word(ruta: str, titulo: str, contenido: str) -> str:
    """
    Crea un documento de Microsoft Word (.docx) con el título y contenido especificados.
    """
    try:
        # Asegurar que el directorio contenedor exista
        directorio = os.path.dirname(ruta)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio, exist_ok=True)

        from docx import Document
        doc = Document()
        
        if titulo:
            doc.add_heading(titulo, level=0)
            
        # Analizar el contenido línea por línea para crear una buena estructura
        for line in contenido.split('\n'):
            line_str = line.strip()
            if not line:
                # Agregar espacio/párrafo vacío si es una línea completamente vacía
                doc.add_paragraph()
                continue
                
            # Soporte simple para formatos estilo Markdown
            if line_str.startswith('# '):
                doc.add_heading(line_str[2:], level=1)
            elif line_str.startswith('## '):
                doc.add_heading(line_str[3:], level=2)
            elif line_str.startswith('### '):
                doc.add_heading(line_str[4:], level=3)
            elif line_str.startswith('- ') or line_str.startswith('* '):
                doc.add_paragraph(line_str[2:], style='List Bullet')
            else:
                doc.add_paragraph(line)
                
        doc.save(ruta)
        logging.info(f"Documento de Word guardado en: {ruta}")
        return f"Éxito: He redactado el documento de Word solicitado y lo he guardado en '{ruta}'."
    except ImportError:
        logging.error("No se pudo importar python-docx. Verifique la instalación.")
        return "Error: La biblioteca 'python-docx' no está instalada en el sistema."
    except Exception as e:
        logging.error(f"Fallo al escribir documento de Word: {e}")
        return f"Error al generar el documento de Word: {str(e)}"

def escribir_texto(ruta: str, contenido: str) -> str:
    """
    Crea o sobrescribe un archivo de texto plano o markdown en el disco local.
    """
    try:
        # Asegurar que el directorio contenedor exista
        directorio = os.path.dirname(ruta)
        if directorio and not os.path.exists(directorio):
            os.makedirs(directorio, exist_ok=True)
            
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(contenido)
            
        logging.info(f"Archivo de texto guardado en: {ruta}")
        return f"Éxito: He guardado la información en el archivo de texto en '{ruta}'."
    except Exception as e:
        logging.error(f"Fallo al escribir archivo de texto: {e}")
        return f"Error al guardar el archivo de texto: {str(e)}"
