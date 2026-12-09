"""The Mathematical Indicator (TMI) dentro de la cuenta agresiva: réplica en Python, SOLO en simulado.

Original: https://github.com/roan-maverick/tradingview-mathematical-indicator (Pine Script v6), commit de referencia en
preset.REFERENCIA. Copyright (c) 2026 roan-maverick, licencia MIT: el texto completo va en LICENSE_ORIGINAL.txt de
esta carpeta, como pide la licencia para las copias y las partes sustanciales.

Dos capas:
  - A (indicador.py): el indicador tal cual, vela de 15 min a vela de 15 min, con sus propias hipótesis dentro de la
    vela. Da sus operaciones teóricas y su R sin costes (lo que el indicador pinta en el gráfico).
  - B (ejecucion.py): lo que una cuenta podría ejecutar de verdad con esas órdenes, sin llenar nada hacia atrás:
    órdenes stop y límite en reposo, velas de 1 min posteriores, comisiones, deslizamiento, funding, tamaño mínimo.

vivo.py lo conecta al motor de la agresiva (proceso aparte `python -m agresiva.motor`). No hay código de órdenes reales
en este paquete (la prueba de aislamiento de la agresiva lo exige) y nada de aquí lo importa el bot principal.
"""
