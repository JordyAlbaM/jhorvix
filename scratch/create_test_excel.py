import pandas as pd
import os

print("Creando Excel de prueba...")

# Datos de cobranzas desordenadas
data = {
    "Nombre Completo (Ojo)": ["Carlos Pérez", "María Gómez", "Carlos Pérez", "Juan Rodríguez"],
    "Fecha de Emisión": ["2026-01-15", "2026-02-10", "2026-02-15", "2026-03-01"],
    "Falta Pagar": [1500, 2300, 800, 0],
    "Status Actual": ["Pendiente", "Pendiente", "Vencido", "Pagado"]
}
df = pd.DataFrame(data)

# Ruta de salida
output_path = r"c:\Users\ACER\Desktop\jhorvix\cobranzas_test.xlsx"

# Guardar con openpyxl
with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
    # Escribir fila de basura en la fila 1 (index 0)
    garbage_df = pd.DataFrame([["REPORTE DIARIO INTERNO - NO DISTRIBUIR (SISTEMA DE COBRANZAS)"]])
    garbage_df.to_excel(writer, sheet_name="Hoja1", startrow=0, startcol=0, header=False, index=False)
    
    # Escribir el DataFrame real en la fila 2 (index 1)
    df.to_excel(writer, sheet_name="Hoja1", startrow=1, index=False)

print(f"Excel de prueba creado en: {output_path}")
