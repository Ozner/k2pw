"""
Analizador de casos de prueba para casos de prueba de Katalon Studio.

Analiza archivos .tc (metadatos XML) y .groovy para extraer la estructura
del caso de prueba y convertirla a la representación IR.
"""

import logging
import re
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional, Any

from ..ir import TestCase, TestStep

logger = logging.getLogger(__name__)


class TestCaseParser:
    """
    Analizador para archivos de casos de prueba de Katalon.
    
    Maneja archivos .tc (metadatos XML) y .groovy (lógica de prueba)
    para crear representaciones IR completas de TestCase.
    """
    
    def __init__(self, testcases_path: Path):
        """Inicializa con la ruta del directorio de Casos de Prueba."""
        self.testcases_path = Path(testcases_path)
        
    def parse_all_test_cases(self) -> Dict[str, TestCase]:
        """
        Analiza todos los casos de prueba del directorio de Casos de Prueba.
        
        Devuelve:
            Diccionario que mapea el ID del caso de prueba a instancias de TestCase
        """
        test_cases = {}
        
        if not self.testcases_path.exists():
            logger.warning(f"La ruta de Casos de Prueba no existe: {self.testcases_path}")
            return test_cases
        
        # Encuentra todos los archivos .tc recursivamente
        tc_files = list(self.testcases_path.rglob("*.tc"))
        logger.debug(f"Se encontraron {len(tc_files)} archivos .tc en el directorio de Casos de Prueba")
        
        for tc_file in tc_files:
            try:
                test_case = self.parse_test_case_file(tc_file)
                if test_case:
                    test_cases[test_case.id] = test_case
                    
            except Exception as e:
                logger.error(f"Error al analizar {tc_file}: {str(e)}")
                continue
        
        return test_cases
    
    def parse_test_case_file(self, tc_file: Path) -> Optional[TestCase]:
        """
        Analiza un solo archivo .tc y su archivo .groovy correspondiente.
        
        Args:
            tc_file: Ruta al archivo de metadatos .tc
            
        Returns:
            Instancia de TestCase o None si el análisis falla
        """
        try:
            # Analiza los metadatos XML
            metadata = self._parse_tc_metadata(tc_file)
            if not metadata:
                return None
            
            # Encuentra el archivo .groovy correspondiente
            # La estructura es: Test Cases/path/TestName.tc -> Scripts/path/TestName/Script*.groovy
            groovy_file = self._find_groovy_script(tc_file)
            steps = []
            
            if groovy_file and groovy_file.exists():
                logger.debug(f"Encontrado script Groovy: {groovy_file}")
                steps = self._parse_groovy_script(groovy_file)
            else:
                logger.warning(f"No se encontró un archivo .groovy correspondiente para {tc_file}")
            
            # Crea una instancia de TestCase
            test_case_id = self._get_relative_path_id(tc_file)
            
            return TestCase(
                id=test_case_id,
                name=metadata.get('name', tc_file.stem),
                description=metadata.get('description'),
                source_file=tc_file,
                steps=steps,
                variables=metadata.get('variables', {}),
                tags=metadata.get('tags', [])
            )
            
        except Exception as e:
            logger.error(f"Error al analizar el caso de prueba {tc_file}: {str(e)}")
            return None
    
    def _parse_tc_metadata(self, tc_file: Path) -> Optional[Dict[str, Any]]:
        """
        Analiza los metadatos del archivo XML .tc.
        
        Args:
            tc_file: Ruta al archivo .tc
            
        Returns:
            Diccionario con metadatos o None si el análisis falla
        """
        try:
            tree = ET.parse(tc_file)
            root = tree.getroot()
            
            metadata = {
                'name': root.get('name', tc_file.stem),
                'description': self._get_element_text(root, 'description'),
                'variables': {},
                'tags': []
            }
            
            # Analiza las variables del caso de prueba
            variables_elem = root.find('variables')
            if variables_elem is not None:
                for var_elem in variables_elem.findall('variable'):
                    var_name = var_elem.get('name', '')
                    var_value = var_elem.get('value', '')
                    if var_name:
                        metadata['variables'][var_name] = var_value
            
            # Analiza las etiquetas
            tags_elem = root.find('tags')
            if tags_elem is not None:
                for tag_elem in tags_elem.findall('tag'):
                    tag_name = tag_elem.get('name', '')
                    if tag_name:
                        metadata['tags'].append(tag_name)
            
            return metadata
            
        except ET.ParseError as e:
            logger.error(f"Error de análisis XML en {tc_file}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error inesperado al analizar metadatos {tc_file}: {str(e)}")
            return None
    
    def _parse_groovy_script(self, groovy_file: Path) -> List[TestStep]:
        """
        Analiza el script de prueba Groovy para extraer los pasos de prueba.
        
        Este es un analizador básico que busca palabras clave comunes de WebUI de Katalon.
        Para código Groovy complejo, considere usar el traductor LLM.
        
        Args:
            groovy_file: Ruta al archivo .groovy
            
        Returns:
            Lista de instancias de TestStep
        """
        steps = []
        
        try:
            content = groovy_file.read_text(encoding='utf-8')
            lines = content.split('\n')
            
            for line_num, line in enumerate(lines, 1):
                line = line.strip()
                
                # Omite líneas vacías y comentarios
                if not line or line.startswith('//') or line.startswith('/*'):
                    continue
                
                # Busca palabras clave de WebUI
                step = self._parse_webui_keyword(line, line_num)
                if step:
                    steps.append(step)
                    
        except Exception as e:
            logger.error(f"Error al analizar el script Groovy {groovy_file}: {str(e)}")
        
        return steps
    
    def _parse_webui_keyword(self, line: str, line_num: int) -> Optional[TestStep]:
        """
        Analiza una sola línea en busca de palabras clave de WebUI.
        
        Args:
            line: Línea de código Groovy
            line_num: Número de línea para depuración
            
        Returns:
            Instancia de TestStep o None si no se encuentra ninguna palabra clave
        """
        # Patrones comunes de palabras clave de WebUI
        webui_patterns = [
            # Operaciones de clic
            (r'WebUI\.click\((.*?)\)', 'click'),
            (r'WebUI\.clickOffset\((.*?)\)', 'clickOffset'),
            (r'WebUI\.doubleClick\((.*?)\)', 'doubleClick'),
            (r'WebUI\.rightClick\((.*?)\)', 'rightClick'),
            
            # Operaciones de entrada
            (r'WebUI\.setText\((.*?)\)', 'setText'),
            (r'WebUI\.sendKeys\((.*?)\)', 'sendKeys'),
            (r'WebUI\.clearText\((.*?)\)', 'clearText'),
            
            # Navegación
            (r'WebUI\.navigateToUrl\((.*?)\)', 'navigateToUrl'),
            (r'WebUI\.openBrowser\((.*?)\)', 'openBrowser'),
            (r'WebUI\.closeBrowser\((.*?)\)', 'closeBrowser'),
            (r'WebUI\.refresh\((.*?)\)', 'refresh'),
            (r'WebUI\.back\((.*?)\)', 'back'),
            (r'WebUI\.forward\((.*?)\)', 'forward'),
            
            # Verificación
            (r'WebUI\.verifyElementPresent\((.*?)\)', 'verifyElementPresent'),
            (r'WebUI\.verifyElementVisible\((.*?)\)', 'verifyElementVisible'),
            (r'WebUI\.verifyElementText\((.*?)\)', 'verifyElementText'),
            (r'WebUI\.verifyTextPresent\((.*?)\)', 'verifyTextPresent'),
            
            # Operaciones de espera
            (r'WebUI\.waitForElementPresent\((.*?)\)', 'waitForElementPresent'),
            (r'WebUI\.waitForElementVisible\((.*?)\)', 'waitForElementVisible'),
            (r'WebUI\.waitForElementClickable\((.*?)\)', 'waitForElementClickable'),
            (r'WebUI\.delay\((.*?)\)', 'delay'),
            
            # Operaciones de selección
            (r'WebUI\.selectOptionByIndex\((.*?)\)', 'selectOptionByIndex'),
            (r'WebUI\.selectOptionByLabel\((.*?)\)', 'selectOptionByLabel'),
            (r'WebUI\.selectOptionByValue\((.*?)\)', 'selectOptionByValue'),
            
            # Operaciones de desplazamiento
            (r'WebUI\.scrollToElement\((.*?)\)', 'scrollToElement'),
            (r'WebUI\.scrollToTop\((.*?)\)', 'scrollToTop'),
            (r'WebUI\.scrollToBottom\((.*?)\)', 'scrollToBottom'),
        ]
        
        for pattern, keyword in webui_patterns:
            match = re.search(pattern, line)
            if match:
                # Extrae los parámetros
                params_str = match.group(1)
                parameters = self._parse_parameters(params_str)
                
                # Extrae el ID del objeto si el primer parámetro parece ser findTestObject
                object_id = None
                if parameters and isinstance(parameters[0], str):
                    obj_match = re.search(r'findTestObject\([\'"]([^\'"]*)[\'"]', parameters[0])
                    if obj_match:
                        object_id = obj_match.group(1)
                        # Remueve "Object Repository/" del prefijo si existe
                        if object_id.startswith('Object Repository/'):
                            object_id = object_id[len('Object Repository/'):]
                        logger.debug(f"Extracted object_id: {object_id} from parameter: {parameters[0]}")
                
                return TestStep(
                    keyword=keyword,
                    parameters=parameters,
                    object_id=object_id,
                    comment=f"Línea {line_num}: {line.strip()}"
                )
        
        return None
    
    def _parse_parameters(self, params_str: str) -> List[Any]:
        """
        Analiza la cadena de parámetros de una llamada a método.
        
        Este es un analizador simplificado. Para expresiones complejas,
        considere usar un analizador de Groovy adecuado o LLM.
        
        Args:
            params_str: Cadena de parámetros de la llamada al método
            
        Returns:
            Lista de parámetros analizados
        """
        parameters = []
        
        if not params_str.strip():
            return parameters
        
        # Divide por comas, pero con cuidado con las llamadas anidadas y las cadenas
        parts = self._split_parameters(params_str)
        
        for part in parts:
            part = part.strip()
            if not part:
                continue
                
            # Intenta analizar diferentes tipos de parámetros
            if part.startswith('"') and part.endswith('"'):
                # Literal de cadena
                parameters.append(part[1:-1])
            elif part.startswith("'") and part.endswith("'"):
                # Literal de cadena
                parameters.append(part[1:-1])
            elif part.isdigit():
                # Entero
                parameters.append(int(part))
            elif part in ['true', 'false']:
                # Booleano
                parameters.append(part == 'true')
            else:
                # Mantiene como cadena para expresiones complejas
                parameters.append(part)
        
        return parameters
    
    def _split_parameters(self, params_str: str) -> List[str]:
        """
        Divide la cadena de parámetros por comas, manejando paréntesis anidados y comillas.
        
        Args:
            params_str: Cadena de parámetros a dividir
            
        Returns:
            Lista de cadenas de parámetros
        """
        parts = []
        current_part = ''
        paren_depth = 0
        in_string = False
        quote_char = None
        
        for char in params_str:
            if not in_string:
                if char in ['"', "'"]:
                    in_string = True
                    quote_char = char
                elif char == '(':
                    paren_depth += 1
                elif char == ')':
                    paren_depth -= 1
                elif char == ',' and paren_depth == 0:
                    parts.append(current_part)
                    current_part = ''
                    continue
            else:
                if char == quote_char:
                    in_string = False
                    quote_char = None
            
            current_part += char
        
        if current_part:
            parts.append(current_part)
        
        return parts
    
    def _find_groovy_script(self, tc_file: Path) -> Optional[Path]:
        """
        Encuentra el script Groovy correspondiente a un archivo .tc
        
        Katalon guarda los scripts en una estructura paralela:
        - Test Cases/Auth/LoginTest.tc
        - Scripts/Auth/LoginTest/Script<timestamp>.groovy
        
        Args:
            tc_file: Ruta al archivo .tc
            
        Returns:
            Ruta al script Groovy, o None si no se encuentra
        """
        try:
            # Encuentra la carpeta raíz del proyecto (donde está "Test Cases")
            project_root = None
            for parent in tc_file.parents:
                if (parent / "Test Cases").exists() and (parent / "Scripts").exists():
                    project_root = parent
                    break
            
            if not project_root:
                logger.warning(f"No se encontró la raíz del proyecto para {tc_file}")
                return None
            
            # Calcula la ruta relativa desde "Test Cases"
            test_cases_dir = project_root / "Test Cases"
            relative_path = tc_file.relative_to(test_cases_dir)
            
            # Construye la ruta al directorio del script en "Scripts"
            # Ejemplo: Auth/LoginTest.tc -> Scripts/Auth/LoginTest/
            script_dir = project_root / "Scripts" / relative_path.parent / tc_file.stem
            
            if not script_dir.exists():
                logger.debug(f"No existe el directorio de script: {script_dir}")
                return None
            
            # Busca archivos Script*.groovy en el directorio
            groovy_files = list(script_dir.glob("Script*.groovy"))
            
            if not groovy_files:
                logger.debug(f"No se encontraron archivos Script*.groovy en {script_dir}")
                return None
            
            if len(groovy_files) > 1:
                logger.warning(f"Se encontraron múltiples scripts Groovy en {script_dir}, usando el más reciente")
                # Usa el archivo más reciente por timestamp en el nombre
                groovy_files.sort(key=lambda f: f.stem, reverse=True)
            
            return groovy_files[0]
            
        except Exception as e:
            logger.error(f"Error al buscar el script Groovy para {tc_file}: {str(e)}")
            return None
    
    def _get_relative_path_id(self, tc_file: Path) -> str:
        """
        Genera el ID del caso de prueba a partir de la ruta relativa dentro del directorio de Casos de Prueba.
        
        Args:
            tc_file: Ruta al archivo .tc
            
        Returns:
            Ruta relativa como ID del caso de prueba
        """
        try:
            relative_path = tc_file.relative_to(self.testcases_path)
            # Elimina la extensión .tc y convierte al formato de ID
            test_case_id = str(relative_path.with_suffix(''))
            # Reemplaza los separadores de ruta con barras diagonales para mayor consistencia
            return test_case_id.replace('\\\\', '/')
        except ValueError:
            # Fallback al nombre del archivo si falla el cálculo de la ruta relativa
            return tc_file.stem
    
    def _get_element_text(self, root: ET.Element, tag_name: str) -> Optional[str]:
        """
        Obtiene el contenido de texto de un elemento hijo.
        
        Args:
            root: Elemento XML padre
            tag_name: Nombre del elemento hijo a buscar
            
        Returns:
            Contenido de texto o None si no se encuentra el elemento
        """
        element = root.find(tag_name)
        return element.text if element is not None else None
