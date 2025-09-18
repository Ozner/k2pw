"""
Paquete de generación de código para la salida de Playwright TypeScript.

Contiene generadores y plantillas para convertir Katalon IR
a proyectos de prueba de Playwright TypeScript.
"""

from .generator import PlaywrightGenerator

__all__ = ["PlaywrightGenerator"]
