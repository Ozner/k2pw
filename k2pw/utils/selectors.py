"""
Utilidades de selectores para normalizar y convertir selectores.

Maneja la conversión de formatos de selector de Katalon a formatos de selector
compatibles con Playwright.
"""

import logging
import re
from typing import Optional, Tuple

from ..ir import SelectorType

logger = logging.getLogger(__name__)


def normalize_selector(selector_type: SelectorType, selector_value: str) -> str:
    """
    Normaliza un selector del formato de Katalon al formato de Playwright.
    
    Args:
        selector_type: Tipo de selector (CSS, XPath, ID, etc.)
        selector_value: La cadena del selector
        
    Returns:
        Cadena de selector normalizada para Playwright
    """
    if not selector_value or not selector_value.strip():
        logger.warning(f"Valor de selector vacío para el tipo {selector_type}")
        return "body"  # Selector de respaldo
    
    selector_value = selector_value.strip()
    
    try:
        if selector_type == SelectorType.CSS:
            return normalize_css_selector(selector_value)
        elif selector_type == SelectorType.XPATH:
            return normalize_xpath_selector(selector_value)
        elif selector_type == SelectorType.ID:
            return normalize_id_selector(selector_value)
        elif selector_type == SelectorType.NAME:
            return normalize_name_selector(selector_value)
        elif selector_type == SelectorType.CLASS_NAME:
            return normalize_class_selector(selector_value)
        elif selector_type == SelectorType.TAG_NAME:
            return normalize_tag_selector(selector_value)
        elif selector_type == SelectorType.LINK_TEXT:
            return normalize_link_text_selector(selector_value)
        elif selector_type == SelectorType.PARTIAL_LINK_TEXT:
            return normalize_partial_link_text_selector(selector_value)
        else:
            logger.warning(f"Tipo de selector desconocido: {selector_type}")
            return selector_value
            
    except Exception as e:
        logger.error(f"Error al normalizar el selector '{selector_value}' de tipo {selector_type}: {str(e)}")
        return selector_value


def normalize_css_selector(css_selector: str) -> str:
    """
    Normaliza el selector CSS para Playwright.
    
    Args:
        css_selector: Cadena del selector CSS
        
    Returns:
        Selector CSS normalizado
    """
    # Elimina cualquier prefijo xpath= si está presente por error
    if css_selector.startswith('xpath='):
        logger.warning(f"El selector CSS tiene prefijo xpath: {css_selector}")
        return css_selector[6:]
    
    # Los selectores CSS generalmente se usan tal cual en Playwright
    return css_selector


def normalize_xpath_selector(xpath_selector: str) -> str:
    """
    Normaliza el selector XPath para Playwright.
    
    Args:
        xpath_selector: Cadena del selector XPath
        
    Returns:
        Selector XPath compatible con Playwright
    """
    # Elimina el prefijo xpath= si está presente
    if xpath_selector.startswith('xpath='):
        xpath_selector = xpath_selector[6:]
    
    # Playwright requiere el prefijo xpath= para los selectores XPath
    if not xpath_selector.startswith('xpath='):
        return f"xpath={xpath_selector}"
    
    return xpath_selector


def normalize_id_selector(id_value: str) -> str:
    """
    Convierte el selector de ID a formato CSS.
    
    Args:
        id_value: Valor del ID del elemento
        
    Returns:
        Selector de ID de CSS (#id)
    """
    # Elimina cualquier prefijo # si ya está presente
    if id_value.startswith('#'):
        return id_value
    
    # Escapa caracteres especiales en el ID
    escaped_id = escape_css_identifier(id_value)
    return f"#{escaped_id}"


def normalize_name_selector(name_value: str) -> str:
    """
    Convierte el selector de atributo name a formato CSS.
    
    Args:
        name_value: Valor del atributo name del elemento
        
    Returns:
        Selector de atributo CSS [name="valor"]
    """
    # Escapa comillas en el valor del nombre
    escaped_name = name_value.replace('"', '\\"')
    return f'[name="{escaped_name}"]'


def normalize_class_selector(class_value: str) -> str:
    """
    Convierte el selector de clase a formato CSS.
    
    Args:
        class_value: Valor de la clase del elemento
        
    Returns:
        Selector de clase CSS (.clase)
    """
    # Elimina cualquier prefijo . si ya está presente
    if class_value.startswith('.'):
        return class_value
    
    # Maneja múltiples clases (separadas por espacios)
    classes = class_value.split()
    escaped_classes = [escape_css_identifier(cls) for cls in classes]
    return '.' + '.'.join(escaped_classes)


def normalize_tag_selector(tag_name: str) -> str:
    """
    Normaliza el selector de nombre de etiqueta.
    
    Args:
        tag_name: Nombre de la etiqueta HTML
        
    Returns:
        Selector de nombre de etiqueta
    """
    return tag_name.lower()


def normalize_link_text_selector(link_text: str) -> str:
    """
    Convierte el selector de texto de enlace a selector de texto de Playwright.
    
    Args:
        link_text: Texto exacto del enlace
        
    Returns:
        Selector de texto de Playwright
    """
    # Escapa comillas en el texto
    escaped_text = link_text.replace('"', '\\"')
    return f'text="{escaped_text}"'


def normalize_partial_link_text_selector(partial_text: str) -> str:
    """
    Convierte el selector de texto de enlace parcial a selector de texto de Playwright.
    
    Args:
        partial_text: Texto parcial del enlace
        
    Returns:
        Selector de texto parcial de Playwright
    """
    # Escapa comillas en el texto
    escaped_text = partial_text.replace('"', '\\"')
    return f'text*="{escaped_text}"'


def escape_css_identifier(identifier: str) -> str:
    """
    Escapa un identificador CSS según la especificación de CSS.
    
    Args:
        identifier: Identificador CSS a escapar
        
    Returns:
        Identificador CSS escapado
    """
    # Escapado básico - maneja caracteres especiales comunes
    # Para una implementación completa, se necesitaría manejar todos los caracteres especiales de CSS
    special_chars = {
        ' ': r'\\ ',
        '.': r'\\.',
        '#': r'\\#',
        ':': r'\\:',
        '[': r'\\[',
        ']': r'\\]',
        '(': r'\\(',
        ')': r'\\)',
        '+': r'\\+',
        '~': r'\\~',
        '>': r'\\>',
        ',': r'\\,'
    }
    
    result = identifier
    for char, escape in special_chars.items():
        result = result.replace(char, escape)
    
    return result


def convert_katalon_selector(katalon_selector: str) -> Tuple[SelectorType, str]:
    """
    Analiza y convierte una cadena de selector de Katalon a tipo y valor.
    
    Algunos selectores de Katalon vienen en formatos como:
    - "xpath=//div[@id='example']"
    - "css=.example-class" 
    - "id=example"
    
    Args:
        katalon_selector: Cadena del selector de Katalon
        
    Returns:
        Tupla de (SelectorType, valor_normalizado)
    """
    if not katalon_selector or not katalon_selector.strip():
        return SelectorType.CSS, "body"  # Respaldo
    
    katalon_selector = katalon_selector.strip()
    
    # Comprueba prefijos de tipo de selector explícitos
    selector_patterns = [
        (r'^xpath=(.+)$', SelectorType.XPATH),
        (r'^css=(.+)$', SelectorType.CSS),
        (r'^id=(.+)$', SelectorType.ID),
        (r'^name=(.+)$', SelectorType.NAME),
        (r'^class=(.+)$', SelectorType.CLASS_NAME),
        (r'^tag=(.+)$', SelectorType.TAG_NAME),
        (r'^text=(.+)$', SelectorType.LINK_TEXT),
        (r'^partialtext=(.+)$', SelectorType.PARTIAL_LINK_TEXT),
    ]
    
    for pattern, selector_type in selector_patterns:
        match = re.match(pattern, katalon_selector, re.IGNORECASE)
        if match:
            value = match.group(1)
            return selector_type, normalize_selector(selector_type, value)
    
    # Intenta autodetectar el tipo de selector basado en el contenido
    if katalon_selector.startswith('//') or katalon_selector.startswith('./'):
        # Parece XPath
        return SelectorType.XPATH, normalize_selector(SelectorType.XPATH, katalon_selector)
    elif katalon_selector.startswith('#'):
        # Parece un selector de ID de CSS
        return SelectorType.ID, normalize_selector(SelectorType.ID, katalon_selector[1:])
    elif katalon_selector.startswith('.'):
        # Parece un selector de clase de CSS
        return SelectorType.CLASS_NAME, normalize_selector(SelectorType.CLASS_NAME, katalon_selector[1:])
    elif re.match(r'^[a-zA-Z][a-zA-Z0-9]*$', katalon_selector):
        # Parece un nombre de etiqueta
        return SelectorType.TAG_NAME, normalize_selector(SelectorType.TAG_NAME, katalon_selector)
    else:
        # Asume que es un selector CSS
        return SelectorType.CSS, normalize_selector(SelectorType.CSS, katalon_selector)


def is_valid_css_selector(selector: str) -> bool:
    """
    Validación básica de la sintaxis del selector CSS.
    
    Args:
        selector: Selector CSS a validar
        
    Returns:
        True si el selector parece ser CSS válido
    """
    if not selector or not selector.strip():
        return False
    
    # Elimina el prefijo xpath si está presente
    if selector.startswith('xpath='):
        return False  # Esto es un XPath, no CSS
    
    # Comprobaciones básicas para CSS obviamente no válido
    invalid_patterns = [
        r'^\s*$',  # Vacío o solo espacios en blanco
        r'^//',    # Comienza con sintaxis de XPath
        r'^\./',   # Comienza con sintaxis de XPath
    ]
    
    for pattern in invalid_patterns:
        if re.match(pattern, selector):
            return False
    
    return True


def is_valid_xpath_selector(selector: str) -> bool:
    """
    Validación básica de la sintaxis del selector XPath.
    
    Args:
        selector: Selector XPath a validar
        
    Returns:
        True si el selector parece ser XPath válido
    """
    if not selector or not selector.strip():
        return False
    
    # Elimina el prefijo xpath= para la validación
    if selector.startswith('xpath='):
        selector = selector[6:]
    
    # Validación básica de XPath
    xpath_indicators = [
        selector.startswith('//'),
        selector.startswith('./'),
        selector.startswith('/'),
        '[' in selector and ']' in selector,  # Contiene predicados
        '@' in selector,  # Contiene referencias a atributos
    ]
    
    return any(xpath_indicators)


def suggest_selector_improvements(selector_type: SelectorType, selector_value: str) -> Optional[str]:
    """
    Sugiere mejoras para selectores potencialmente frágiles.
    
    Args:
        selector_type: Tipo de selector
        selector_value: Valor del selector
        
    Returns:
        Texto de sugerencia o None si no hay sugerencias
    """
    suggestions = []
    
    if selector_type == SelectorType.XPATH:
        # Comprueba patrones de XPath frágiles
        if re.search(r'/html/body/div\[\d+\]/div\[\d+\]', selector_value):
            suggestions.append("Considera usar atributos más específicos en lugar de XPath posicional")
        
        if selector_value.count('/') > 6:
            suggestions.append("El XPath es muy profundo - considera usar selectores CSS o atributos data-testid")
    
    elif selector_type == SelectorType.CSS:
        # Comprueba patrones de CSS frágiles
        if re.search(r'nth-child\(\d+\)', selector_value):
            suggestions.append("Los selectores nth-child pueden ser frágiles - considera usar atributos específicos")
        
        if selector_value.count('>') > 3:
            suggestions.append("Los selectores CSS profundos pueden ser frágiles - considera usar selectores más específicos")
    
    return "; ".join(suggestions) if suggestions else None
