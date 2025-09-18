"""
Paquete de integración de LLM para traducción de código avanzada.

Contiene módulos para usar Modelos de Lenguaje Grandes para traducir
código Groovy complejo a TypeScript cuando la conversión basada en reglas
es insuficiente.
"""

from .groovy_to_ts import GroovyToTypeScriptTranslator

__all__ = ["GroovyToTypeScriptTranslator"]
