import os
import json
import logging
import pandas as pd
from pathlib import Path
from utils import file_manager

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def load_excel_mapping() -> dict:
    """Carga la configuración de mapeo desde utils/excel_mapping.json."""
    project_root = file_manager.get_project_root()
    mapping_path = project_root / 'utils' / 'excel_mapping.json'
    
    if not mapping_path.exists():
        raise FileNotFoundError(f"No se encontró el archivo de mapeo en: {mapping_path}")
        
    with mapping_path.open('r', encoding='utf-8') as f:
        return json.load(f)

def buscar_historial_cliente(criterio: str, archivo_key: str = "cobranzas") -> str:
    """
    Busca los registros de un cliente en el archivo Excel configurado.
    Filtra por criterio (búsqueda parcial insensible a mayúsculas/minúsculas).
    Retorna los datos formateados en una tabla Markdown, o un mensaje detallado de error/estado.
    """
    try:
        mapping = load_excel_mapping()
        archivos_cfg = mapping.get("archivos", {})
        
        if archivo_key not in archivos_cfg:
            return f"Error: La clave de archivo '{archivo_key}' no está definida en excel_mapping.json."
            
        cfg = archivos_cfg[archivo_key]
        ruta_local = cfg.get("ruta_local")
        hoja = cfg.get("hoja", "Hoja1")
        fila_cabeceras = cfg.get("fila_cabeceras", 1)
        columnas_map = cfg.get("columnas", {})
        
        # Validar ruta del archivo
        path_archivo = Path(ruta_local)
        if not path_archivo.is_absolute():
            # Si no es absoluta, intentar resolverla respecto a workspace_path de config.json
            config = file_manager.load_config()
            ws_path = config.get("workspace_path")
            if ws_path:
                path_archivo = Path(ws_path) / path_archivo
            else:
                path_archivo = file_manager.get_project_root() / path_archivo
            
        if not path_archivo.exists():
            return f"Error: No se encontró el archivo Excel de cobranzas en la ruta: {path_archivo.resolve()}"
            
        # Intentar leer el Excel usando pandas
        # fila_cabeceras es 1-indexed, en pandas header es 0-indexed
        header_idx = fila_cabeceras - 1 if fila_cabeceras > 0 else 0
        
        try:
            df = pd.read_excel(path_archivo, sheet_name=hoja, header=header_idx)
        except PermissionError:
            return f"Error: El archivo Excel está abierto por otro programa (probablemente Microsoft Excel) o está bloqueado. Por favor, ciérrelo e intente de nuevo."
        except Exception as e:
            return f"Error al leer el archivo Excel: {str(e)}"
            
        # Validar que las columnas mapeadas existan en el excel
        columnas_faltantes = []
        for key_interna, col_real in columnas_map.items():
            if col_real not in df.columns:
                columnas_faltantes.append(f"'{col_real}' (mapeada a '{key_interna}')")
                
        if columnas_faltantes:
            cols_disponibles = ", ".join([f"'{c}'" for c in df.columns])
            return (f"Error de configuración: Faltan las siguientes columnas en el Excel: {', '.join(columnas_faltantes)}.\n"
                    f"Columnas disponibles en el archivo actual: {cols_disponibles}.\n"
                    f"Por favor actualice 'utils/excel_mapping.json' para alinearse con estas columnas.")
                    
        # Filtrar solo las columnas de interés y renombrarlas a nombres estandarizados
        inv_map = {col_real: key_interna for key_interna, col_real in columnas_map.items()}
        cols_a_seleccionar = list(columnas_map.values())
        df_filtered = df[cols_a_seleccionar].copy().rename(columns=inv_map)
        
        # Limpiar/formatear valores
        # 1. Quitar filas donde el cliente sea nulo/vacío
        df_filtered = df_filtered.dropna(subset=['cliente'])
        
        # 2. Formatear fechas a string YYYY-MM-DD
        if 'fecha' in df_filtered.columns:
            df_filtered['fecha'] = df_filtered['fecha'].apply(
                lambda x: x.strftime('%Y-%m-%d') if hasattr(x, 'strftime') else str(x).split(' ')[0] if pd.notna(x) else ""
            )
            
        # 3. Formatear deudas a numérico y rellenar nulos
        if 'deuda' in df_filtered.columns:
            df_filtered['deuda'] = pd.to_numeric(df_filtered['deuda'], errors='coerce').fillna(0.0)
            
        # 4. Normalizar estados
        if 'estado' in df_filtered.columns:
            df_filtered['estado'] = df_filtered['estado'].fillna("Desconocido").astype(str).str.strip()
            
        # Normalizar nombres de clientes para la búsqueda (criterio en minúsculas)
        criterio_norm = str(criterio).strip().lower()
        
        # Filtrar por cliente
        if criterio_norm:
            df_res = df_filtered[df_filtered['cliente'].astype(str).str.lower().str.contains(criterio_norm, na=False)]
        else:
            df_res = df_filtered
            
        if df_res.empty:
            return f"Información: No se encontraron registros de cobranza para el criterio '{criterio}'."
            
        # Calcular total de deuda
        total_deuda = df_res['deuda'].sum() if 'deuda' in df_res.columns else 0.0
        
        # Formatear el DataFrame filtrado como tabla Markdown para el LLM
        lines = []
        header_names = {
            "cliente": "Cliente",
            "fecha": "Fecha de Emisión",
            "deuda": "Falta Pagar (Deuda)",
            "estado": "Status Actual"
        }
        
        cols_presentes = [c for c in ["cliente", "fecha", "deuda", "estado"] if c in df_res.columns]
        
        # Encabezado Markdown
        lines.append("| " + " | ".join([header_names[c] for c in cols_presentes]) + " |")
        lines.append("| " + " | ".join(["---" for _ in cols_presentes]) + " |")
        
        # Filas
        for _, row in df_res.iterrows():
            row_vals = []
            for col in cols_presentes:
                val = row[col]
                if col == 'deuda':
                    row_vals.append(f"${val:,.2f}")
                else:
                    row_vals.append(str(val))
            lines.append("| " + " | ".join(row_vals) + " |")
            
        markdown_table = "\n".join(lines)
        
        # Retornar tabla y resumen
        result = (f"=== RESULTADOS DE BÚSQUEDA EXCEL ({archivo_key}) ===\n"
                  f"Criterio de búsqueda: '{criterio}'\n"
                  f"Registros encontrados: {len(df_res)}\n"
                  f"Total Deuda Pendiente/Falta Pagar: ${total_deuda:,.2f}\n\n"
                  f"{markdown_table}\n"
                  f"=== FIN DE RESULTADOS EXCEL ===")
        return result
        
    except Exception as e:
        logging.error(f"Error inesperado al buscar en Excel: {e}")
        return f"Error inesperado al procesar el archivo Excel: {str(e)}"
