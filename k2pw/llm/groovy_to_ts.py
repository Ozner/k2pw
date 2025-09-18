"""
Traductor de Groovy a TypeScript basado en LLM.

Utiliza Modelos de Lenguaje Grandes para traducir código Groovy complejo de casos de prueba
y palabras clave personalizadas de Katalon a TypeScript equivalente para Playwright.
"""

import logging
import os
from typing import Optional, Dict, Any
from pathlib import Path

logger = logging.getLogger(__name__)


class GroovyToTypeScriptTranslator:
    """
    Traductor basado en LLM para convertir código Groovy a TypeScript.
    
    Este es un componente opcional que utiliza LLMs para manejar código Groovy complejo
    que no se puede convertir fácilmente con enfoques basados en reglas.
    """
    
    def __init__(self, api_key: Optional[str] = None, model: str = "gpt-4"):
        """
        Inicializa el traductor.
        
        Args:
            api_key: Clave de API de OpenAI (si es None, intentará leerla del entorno)
            model: Modelo de LLM a utilizar para la traducción
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.model = model
        self.client = None
        
        if not self.api_key:
            logger.warning("No se proporcionó una clave de API para el traductor LLM. Las funciones de LLM estarán deshabilitadas.")
            return
        
        try:
            # Intenta importar e inicializar el cliente de OpenAI
            import openai
            self.client = openai.OpenAI(api_key=self.api_key)
            logger.info(f"Traductor LLM inicializado con el modelo: {self.model}")
        except ImportError:
            logger.warning("La biblioteca de OpenAI no está instalada. Instálala con: pip install openai")
        except Exception as e:
            logger.error(f"No se pudo inicializar el cliente de OpenAI: {str(e)}")
    
    def is_available(self) -> bool:
        """Comprueba si el traductor LLM está disponible y configurado."""
        return self.client is not None
    
    def translate_groovy_code(self, groovy_code: str, context: Optional[Dict[str, Any]] = None) -> str:
        """
        Traduce código Groovy a TypeScript usando LLM.
        
        Args:
            groovy_code: El código Groovy a traducir
            context: Información de contexto opcional (objetos de prueba, variables, etc.)
            
        Returns:
            Código TypeScript traducido
            
        Raises:
            RuntimeError: Si el traductor LLM no está disponible
            Exception: Si la traducción falla
        """
        if not self.is_available():
            raise RuntimeError("El traductor LLM no está disponible. Comprueba la clave de API y la instalación de la biblioteca de OpenAI.")
        
        try:
            system_prompt = self._build_system_prompt()
            user_prompt = self._build_user_prompt(groovy_code, context)
            
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.1,  # Temperatura baja para una generación de código más consistente
                max_tokens=2000
            )
            
            translated_code = response.choices[0].message.content
            
            # Limpieza y validación básicas
            translated_code = self._cleanup_generated_code(translated_code)
            
            logger.debug(f"Código Groovy traducido con éxito ({len(groovy_code)} caracteres) a TypeScript ({len(translated_code)} caracteres)")
            return translated_code
            
        except Exception as e:
            logger.error(f"No se pudo traducir el código Groovy: {str(e)}")
            # Devuelve un comentario de fallback en lugar de fallar por completo
            return f"""// TODO: No se pudo traducir el código Groovy usando LLM
// Código Groovy original:
/*
{groovy_code}
*/
// Error: {str(e)}
"""
    
    def translate_custom_keyword(self, keyword_code: str, keyword_name: str) -> str:
        """
        Traduce una palabra clave personalizada de Katalon a una función de TypeScript.
        
        Args:
            keyword_code: El código Groovy de la palabra clave personalizada
            keyword_name: Nombre de la palabra clave
            
        Returns:
            Función de TypeScript traducida
        """
        if not self.is_available():
            return f"""// TODO: Traducir la palabra clave personalizada '{keyword_name}'
// El traductor LLM no está disponible
/*
{keyword_code}
*/
"""
        
        try:
            context = {
                "type": "custom_keyword",
                "name": keyword_name,
                "description": f"Palabra clave personalizada: {keyword_name}"
            }
            
            return self.translate_groovy_code(keyword_code, context)
            
        except Exception as e:
            logger.error(f"No se pudo traducir la palabra clave personalizada '{keyword_name}': {str(e)}")
            return f"""// TODO: No se pudo traducir la palabra clave personalizada '{keyword_name}'
// Error: {str(e)}
/*
{keyword_code}
*/
"""
    
    def _build_system_prompt(self) -> str:
        """Construye el prompt del sistema para el LLM."""
        return """Eres un ingeniero de software experto especializado en automatización de pruebas.
Tu tarea es convertir código Groovy de pruebas de Katalon Studio a código TypeScript equivalente para Playwright.

Directrices clave de conversión:
1. Convierte los métodos WebUI.* de Katalon a métodos page.* equivalentes de Playwright
2. Convierte las llamadas a findTestObject() a page.locator() con los selectores apropiados
3. Maneja las diferencias de sintaxis de Groovy (def -> const/let, interpolación de cadenas, etc.)
4. Convierte las aserciones de Katalon a aserciones expect() de Playwright
5. Maneja el ciclo de vida del navegador (openBrowser/closeBrowser no son necesarios en Playwright)
6. Convierte las esperas y los tiempos de espera a equivalentes de Playwright
7. Mantén la misma lógica y flujo de prueba
8. Agrega tipado de TypeScript adecuado cuando sea posible
9. Usa async/await correctamente para todas las operaciones de Playwright

Mapeos comunes:
- WebUI.click(obj) -> await page.click(selector)
- WebUI.setText(obj, text) -> await page.fill(selector, text)  
- WebUI.getText(obj) -> await page.locator(selector).textContent()
- WebUI.navigateToUrl(url) -> await page.goto(url)
- WebUI.verifyElementPresent(obj) -> await expect(page.locator(selector)).toBeVisible()
- WebUI.waitForElementPresent(obj) -> await page.waitForSelector(selector)

Devuelve solo el código TypeScript convertido sin explicaciones."""
    
    def _build_user_prompt(self, groovy_code: str, context: Optional[Dict[str, Any]] = None) -> str:
        """Construye el prompt del usuario con el código Groovy a traducir."""
        prompt = f"Convierte este código Groovy de Katalon Studio a TypeScript para Playwright:\\n\\n```groovy\\n{groovy_code}\\n```"
        
        if context:
            prompt += f"\\n\\nInformación de contexto:\\n"
            if context.get("type"):
                prompt += f"- Tipo: {context['type']}\\n"
            if context.get("name"):
                prompt += f"- Nombre: {context['name']}\\n"
            if context.get("description"):
                prompt += f"- Descripción: {context['description']}\\n"
            if context.get("test_objects"):
                prompt += f"- Objetos de prueba disponibles: {', '.join(context['test_objects'])}\\n"
            if context.get("variables"):
                prompt += f"- Variables disponibles: {', '.join(context['variables'].keys())}\\n"
        
        prompt += "\\nDevuelve solo el código TypeScript convertido:"
        return prompt
    
    def _cleanup_generated_code(self, code: str) -> str:
        """Limpia el código generado."""
        # Elimina los marcadores de bloque de código si están presentes
        if code.startswith("```"):
            lines = code.split("\\n")
            # Elimina la primera línea con ```typescript o similar
            if lines[0].startswith("```"):
                lines = lines[1:]
            # Elimina la última línea con ```
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            code = "\\n".join(lines)
        
        # Elimina espacios en blanco excesivos
        code = code.strip()
        
        # Asegura finales de línea adecuados
        code = code.replace("\\r\\n", "\\n").replace("\\r", "\\n")
        
        return code
    
    def batch_translate(self, groovy_snippets: list[str], contexts: Optional[list[Dict[str, Any]]] = None) -> list[str]:
        """
        Traduce múltiples fragmentos de Groovy en lote para mayor eficiencia.
        
        Args:
            groovy_snippets: Lista de fragmentos de código Groovy a traducir
            contexts: Lista opcional de diccionarios de contexto para cada fragmento
            
        Returns:
            Lista de fragmentos de código TypeScript traducidos
        """
        if not self.is_available():
            return [f"// TODO: El traductor LLM no está disponible\\n/*\\n{snippet}\\n*/" for snippet in groovy_snippets]
        
        results = []
        contexts = contexts or [None] * len(groovy_snippets)
        
        for i, (snippet, context) in enumerate(zip(groovy_snippets, contexts)):
            try:
                translated = self.translate_groovy_code(snippet, context)
                results.append(translated)
                logger.debug(f"Fragmento traducido {i+1}/{len(groovy_snippets)}")
            except Exception as e:
                logger.error(f"No se pudo traducir el fragmento {i+1}: {str(e)}")
                results.append(f"// TODO: La traducción falló\\n/*\\n{snippet}\\n*/\\n// Error: {str(e)}")
        
        return results
    
    def get_usage_stats(self) -> Dict[str, Any]:
        """Obtiene estadísticas de uso del traductor."""
        # Esto necesitaría ser implementado basado en el servicio LLM específico
        # Por ahora, devuelve información básica
        return {
            "model": self.model,
            "available": self.is_available(),
            "api_key_configured": bool(self.api_key)
        }
