"""
Utilidades de mapeo de entorno.

Maneja el mapeo de Perfiles de Ejecución y Variables Globales de Katalon
a archivos .env para las pruebas de Playwright.
"""

import logging
import re
from pathlib import Path
from typing import Dict, Any, List, Optional

from ..ir import ExecutionProfile, GlobalVariable

logger = logging.getLogger(__name__)


def map_profiles_to_env(profiles: Dict[str, ExecutionProfile], output_dir: Path) -> None:
    """
    Mapea los perfiles de ejecución de Katalon a archivos .env.
    
    Crea archivos .env para cada perfil que contienen las variables globales
    definidas en ese perfil.
    
    Args:
        profiles: Diccionario de perfiles de ejecución
        output_dir: Directorio donde se deben crear los archivos .env
    """
    if not profiles:
        logger.info("No se encontraron perfiles de ejecución para convertir")
        return
    
    for profile_name, profile in profiles.items():
        env_content = generate_env_content(profile.global_variables)
        
        # Crea un archivo .env para este perfil
        env_filename = f".env.{sanitize_filename(profile_name)}"
        env_file = output_dir / env_filename
        
        try:
            env_file.write_text(env_content, encoding='utf-8')
            logger.info(f"Archivo de entorno creado: {env_file}")
        except Exception as e:
            logger.error(f"No se pudo crear el archivo de entorno {env_file}: {str(e)}")
    
    # Crea un archivo .env por defecto basado en el primer perfil o en un perfil 'default'
    default_profile = None
    if 'default' in profiles:
        default_profile = profiles['default']
    elif profiles:
        # Usa el primer perfil como predeterminado
        default_profile = next(iter(profiles.values()))
    
    if default_profile:
        default_env_content = generate_env_content(default_profile.global_variables)
        default_env_file = output_dir / ".env"
        
        try:
            default_env_file.write_text(default_env_content, encoding='utf-8')
            logger.info(f"Archivo de entorno predeterminado creado: {default_env_file}")
        except Exception as e:
            logger.error(f"No se pudo crear el archivo de entorno predeterminado: {str(e)}")


def extract_global_variables(global_vars: Dict[str, GlobalVariable]) -> Dict[str, Any]:
    """
    Extrae las variables globales a un diccionario simple de clave-valor.
    
    Args:
        global_vars: Diccionario de objetos GlobalVariable
        
    Returns:
        Diccionario simple de clave-valor adecuado para variables de entorno
    """
    extracted = {}
    
    for var_name, global_var in global_vars.items():
        # Sanea el nombre de la variable para el formato de variable de entorno
        env_var_name = sanitize_env_var_name(var_name)
        
        # Convierte el valor a cadena
        env_value = convert_to_env_value(global_var.value)
        
        extracted[env_var_name] = env_value
        
        # Registra la conversión si el nombre fue cambiado
        if env_var_name != var_name:
            logger.debug(f"Variable global '{var_name}' convertida a variable de entorno '{env_var_name}'")
    
    return extracted


def generate_env_content(global_variables: Dict[str, Any]) -> str:
    """
    Genera el contenido del archivo .env a partir de las variables globales.
    
    Args:
        global_variables: Diccionario de nombres de variables a valores
        
    Returns:
        Contenido del archivo .env como cadena
    """
    lines = [
        "# Variables de entorno generadas desde el proyecto de Katalon Studio",
        "# Generado por el convertidor k2pw",
        ""
    ]
    
    if not global_variables:
        lines.extend([
            "# No se encontraron variables globales en este perfil",
            ""
        ])
        return "\\n".join(lines)
    
    # Ordena las variables para una salida consistente
    sorted_vars = sorted(global_variables.items())
    
    for var_name, value in sorted_vars:
        # Sanea el nombre de la variable
        env_var_name = sanitize_env_var_name(var_name)
        
        # Convierte y escapa el valor
        env_value = convert_to_env_value(value)
        escaped_value = escape_env_value(env_value)
        
        # Agrega un comentario si el nombre de la variable fue cambiado
        if env_var_name != var_name:
            lines.append(f"# Variable original de Katalon: {var_name}")
        
        lines.append(f"{env_var_name}={escaped_value}")
        lines.append("")  # Línea vacía para legibilidad
    
    return "\\n".join(lines)


def sanitize_env_var_name(var_name: str) -> str:
    """
    Sanea un nombre de variable para su uso como variable de entorno.
    
    Los nombres de las variables de entorno deben:
    - Estar en mayúsculas
    - Contener solo letras, números y guiones bajos
    - No comenzar con un número
    
    Args:
        var_name: Nombre de la variable original
        
    Returns:
        Nombre de variable de entorno saneado
    """
    # Convierte a mayúsculas
    sanitized = var_name.upper()
    
    # Reemplaza caracteres no válidos con guiones bajos
    sanitized = re.sub(r'[^A-Z0-9_]', '_', sanitized)
    
    # Asegura que no comience con un número
    if sanitized and sanitized[0].isdigit():
        sanitized = 'VAR_' + sanitized
    
    # Elimina guiones bajos consecutivos
    sanitized = re.sub(r'_+', '_', sanitized)
    
    # Elimina guiones bajos al principio/final
    sanitized = sanitized.strip('_')
    
    # Asegura que tengamos un nombre válido
    if not sanitized or not sanitized.replace('_', '').isalnum():
        sanitized = f"VAR_{hash(var_name) % 10000}"
    
    return sanitized


def convert_to_env_value(value: Any) -> str:
    """
    Convierte un valor a formato de cadena adecuado para variables de entorno.
    
    Args:
        value: Valor a convertir
        
    Returns:
        Representación en cadena adecuada para archivos .env
    """
    if value is None:
        return ""
    elif isinstance(value, bool):
        return "true" if value else "false"
    elif isinstance(value, (int, float)):
        return str(value)
    elif isinstance(value, str):
        return value
    elif isinstance(value, (list, tuple)):
        # Convierte arreglos a cadenas separadas por comas
        return ",".join(str(item) for item in value)
    elif isinstance(value, dict):
        # Convierte objetos a una cadena similar a JSON (simplificado)
        items = [f"{k}:{v}" for k, v in value.items()]
        return ";".join(items)
    else:
        return str(value)


def escape_env_value(value: str) -> str:
    """
    Escapa el valor de una variable de entorno para el formato de archivo .env.
    
    Args:
        value: Valor a escapar
        
    Returns:
        Valor escapado seguro para archivos .env
    """
    if not value:
        return value
    
    # Si el valor contiene espacios, caracteres especiales o comillas, lo envuelve en comillas
    needs_quotes = any(char in value for char in [' ', '\\t', '\\n', '"', "'", '#', '=', '$'])
    
    if needs_quotes:
        # Escapa las comillas internas
        escaped = value.replace('"', '\\\\"')
        return f'"{escaped}"'
    else:
        return value


def sanitize_filename(filename: str) -> str:
    """
    Sanea una cadena para su uso como nombre de archivo.
    
    Args:
        filename: Nombre de archivo original
        
    Returns:
        Nombre de archivo saneado y seguro para el sistema de archivos
    """
    # Elimina o reemplaza caracteres no válidos
    sanitized = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Elimina caracteres de control
    sanitized = ''.join(char for char in sanitized if ord(char) >= 32)
    
    # Recorta espacios en blanco y puntos de los extremos
    sanitized = sanitized.strip(' .')
    
    # Asegura que tengamos algo
    if not sanitized:
        sanitized = "profile"
    
    # Limita la longitud
    if len(sanitized) > 100:
        sanitized = sanitized[:100]
    
    return sanitized


def create_env_template(output_dir: Path, all_variables: Dict[str, Any]) -> None:
    """
    Crea un archivo .env.template con todas las variables descubiertas.
    
    Esto sirve como documentación para todas las variables de entorno disponibles.
    
    Args:
        output_dir: Directorio donde se debe crear la plantilla
        all_variables: Todas las variables descubiertas en todos los perfiles
    """
    template_content = generate_env_template_content(all_variables)
    template_file = output_dir / ".env.template"
    
    try:
        template_file.write_text(template_content, encoding='utf-8')
        logger.info(f"Archivo de plantilla de entorno creado: {template_file}")
    except Exception as e:
        logger.error(f"No se pudo crear la plantilla de entorno: {str(e)}")


def generate_env_template_content(all_variables: Dict[str, Any]) -> str:
    """
    Genera el contenido del archivo .env.template.
    
    Args:
        all_variables: Todas las variables a incluir en la plantilla
        
    Returns:
        Contenido del archivo de plantilla
    """
    lines = [
        "# Plantilla de variables de entorno",
        "# Copia esto a .env y completa con tus valores",
        "# Generado por el convertidor k2pw desde el proyecto de Katalon Studio",
        "",
        "# Instrucciones:",
        "# 1. Copia este archivo a .env",
        "# 2. Reemplaza los valores de marcador de posición con tus valores reales", 
        "# 3. Mantén el archivo .env fuera del control de versiones",
        ""
    ]
    
    if not all_variables:
        lines.extend([
            "# No se encontraron variables globales en el proyecto de Katalon",
            ""
        ])
        return "\\n".join(lines)
    
    # Agrupa las variables por prefijo para una mejor organización
    grouped_vars = {}
    ungrouped_vars = {}
    
    for var_name, value in all_variables.items():
        env_name = sanitize_env_var_name(var_name)
        
        # Intenta agrupar por prefijos comunes
        if '_' in env_name:
            prefix = env_name.split('_')[0]
            if prefix not in grouped_vars:
                grouped_vars[prefix] = []
            grouped_vars[prefix].append((env_name, value, var_name))
        else:
            ungrouped_vars[env_name] = (value, var_name)
    
    # Agrega variables agrupadas
    for prefix, vars_list in sorted(grouped_vars.items()):
        if len(vars_list) > 1:  # Solo agrupa si hay múltiples variables
            lines.append(f"# Configuración de {prefix.title()}")
            for env_name, value, original_name in sorted(vars_list):
                template_value = get_template_value(value)
                if env_name != original_name:
                    lines.append(f"# Original: {original_name}")
                lines.append(f"{env_name}={template_value}")
            lines.append("")
        else:
            # Mueve a no agrupadas si solo hay una variable
            env_name, value, original_name = vars_list[0]
            ungrouped_vars[env_name] = (value, original_name)
    
    # Agrega variables no agrupadas
    if ungrouped_vars:
        lines.append("# Otras Variables")
        for env_name, (value, original_name) in sorted(ungrouped_vars.items()):
            template_value = get_template_value(value)
            if env_name != original_name:
                lines.append(f"# Original: {original_name}")
            lines.append(f"{env_name}={template_value}")
        lines.append("")
    
    return "\\n".join(lines)


def get_template_value(value: Any) -> str:
    """
    Obtiene un valor de marcador de posición de plantilla para una variable.
    
    Args:
        value: Valor original
        
    Returns:
        Valor de marcador de posición de plantilla
    """
    if value is None or value == "":
        return ""
    elif isinstance(value, bool):
        return "true|false"
    elif isinstance(value, int):
        return "123"
    elif isinstance(value, float):
        return "123.45"
    elif isinstance(value, str):
        if value.startswith("http"):
            return "https://your-domain.com"
        elif "@" in value:
            return "user@example.com"
        elif value.isdigit():
            return "123"
        elif value.lower() in ['true', 'false']:
            return "true|false"
        else:
            return "your-value-here"
    else:
        return "your-value-here"


def validate_env_file(env_file: Path) -> List[str]:
    """
    Valida un archivo de entorno y devuelve cualquier problema encontrado.
    
    Args:
        env_file: Ruta al archivo .env a validar
        
    Returns:
        Lista de problemas de validación (vacía si es válido)
    """
    issues = []
    
    if not env_file.exists():
        issues.append(f"El archivo de entorno no existe: {env_file}")
        return issues
    
    try:
        content = env_file.read_text(encoding='utf-8')
        lines = content.split('\\n')
        
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            
            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue
            
            # Check for valid variable assignment
            if '=' not in line:
                issues.append(f"Line {line_num}: Invalid format (missing =): {line}")
                continue
            
            var_name, _, var_value = line.partition('=')
            
            # Validate variable name
            if not re.match(r'^[A-Z][A-Z0-9_]*$', var_name):
                issues.append(f"Line {line_num}: Invalid variable name '{var_name}' (should be uppercase with underscores)")
            
            # Check for common issues
            if var_value.startswith(' ') or var_value.endswith(' '):
                issues.append(f"Line {line_num}: Variable '{var_name}' has leading/trailing spaces")
    
    except Exception as e:
        issues.append(f"Failed to read environment file: {str(e)}")
    
    return issues
