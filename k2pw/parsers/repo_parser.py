"""
Analizador del Repositorio de Objetos para archivos .rs de Katalon Studio.

Analiza los objetos de prueba de los archivos XML del Repositorio de Objetos y los convierte
a la representación IR interna.
"""

import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional

from ..ir import TestObject, TestObjectProperty, SelectorType

logger = logging.getLogger(__name__)


class ObjectRepositoryParser:
    """
    Analizador para los archivos del Repositorio de Objetos de Katalon (.rs).
    
    Katalon almacena los objetos de prueba como archivos XML con extensión .rs
    en el directorio del Repositorio de Objetos.
    """
    
    def __init__(self, repository_path: Path):
        """Inicializa con la ruta del directorio del Repositorio de Objetos."""
        self.repository_path = Path(repository_path)
        
    def parse_all_objects(self) -> Dict[str, TestObject]:
        """
        Analiza todos los objetos de prueba del Repositorio de Objetos.
        
        Devuelve:
            Diccionario que mapea el ID del objeto a instancias de TestObject
        """
        test_objects = {}
        
        if not self.repository_path.exists():
            logger.warning(f"La ruta del Repositorio de Objetos no existe: {self.repository_path}")
            return test_objects
        
        # Encuentra todos los archivos .rs recursivamente
        rs_files = list(self.repository_path.rglob("*.rs"))
        logger.debug(f"Se encontraron {len(rs_files)} archivos .rs en el Repositorio de Objetos")
        
        for rs_file in rs_files:
            try:
                test_object = self.parse_object_file(rs_file)
                if test_object:
                    test_objects[test_object.id] = test_object
                    
            except Exception as e:
                logger.error(f"Error al analizar {rs_file}: {str(e)}")
                continue
        
        return test_objects
    
    def parse_object_file(self, rs_file: Path) -> Optional[TestObject]:
        """
        Analiza un solo archivo .rs en un TestObject.
        
        Args:
            rs_file: Ruta al archivo .rs
            
        Returns:
            Instancia de TestObject o None si el análisis falla
        """
        try:
            tree = ET.parse(rs_file)
            root = tree.getroot()
            
            # Extrae información básica
            object_id = self._get_relative_path_id(rs_file)
            name = root.get('name', rs_file.stem)
            description = self._get_element_text(root, 'description')
            tag = root.get('tag', 'WebUI')
            
            # Analiza las propiedades
            properties = self._parse_properties(root)
            
            # Determina el método y el valor del selector
            selector_method, selector_value = self._extract_selector(root, properties)
            
            # Comprueba si el objeto está activo
            is_active = root.get('active', 'true').lower() == 'true'
            
            return TestObject(
                id=object_id,
                name=name,
                description=description,
                tag=tag,
                properties=properties,
                selector_method=selector_method,
                selector_value=selector_value,
                is_active=is_active
            )
            
        except ET.ParseError as e:
            logger.error(f"Error de análisis XML en {rs_file}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error inesperado al analizar {rs_file}: {str(e)}")
            return None
    
    def _get_relative_path_id(self, rs_file: Path) -> str:
        """
        Genera el ID del objeto a partir de la ruta relativa dentro del Repositorio de Objetos.
        
        Args:
            rs_file: Ruta al archivo .rs
            
        Returns:
            Ruta relativa como ID del objeto
        """
        try:
            relative_path = rs_file.relative_to(self.repository_path)
            # Elimina la extensión .rs y convierte al formato de ID de objeto
            object_id = str(relative_path.with_suffix(''))
            # Reemplaza los separadores de ruta con barras diagonales para mayor consistencia
            return object_id.replace('\\', '/')
        except ValueError:
            # Fallback al nombre del archivo si falla el cálculo de la ruta relativa
            return rs_file.stem
    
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
    
    def _parse_properties(self, root: ET.Element) -> List[TestObjectProperty]:
        """
        Analiza las propiedades del objeto de prueba desde XML.
        
        Args:
            root: Elemento XML raíz del objeto de prueba
            
        Returns:
            Lista de instancias de TestObjectProperty
        """
        properties = []
        
        # Encuentra todos los elementos de propiedad
        property_elements = root.findall('.//property')
        
        for prop_elem in property_elements:
            name = prop_elem.get('name', '')
            value = prop_elem.get('value', '')
            
            if name and value:
                properties.append(TestObjectProperty(name=name, value=value))
        
        return properties
    
    def _extract_selector(self, root: ET.Element, properties: List[TestObjectProperty]) -> tuple:
        """
        Extrae el método y el valor del selector del XML y las propiedades.
        
        Args:
            root: Elemento XML raíz
            properties: Lista de propiedades analizadas
            
        Returns:
            Tupla de (SelectorType, selector_value)
        """
        # Fallback por defecto
        default_method = SelectorType.XPATH
        default_value = "//*"
        
        # Busca primero en selectorCollection y selectorMethod (estructura Katalon estándar)
        selector_method_elem = root.find('selectorMethod')
        selector_collection_elem = root.find('selectorCollection')
        
        if selector_method_elem is not None and selector_collection_elem is not None:
            method_text = selector_method_elem.text
            if method_text:
                # Busca el valor correspondiente en selectorCollection
                for entry in selector_collection_elem.findall('entry'):
                    key_elem = entry.find('key')
                    value_elem = entry.find('value')
                    
                    if key_elem is not None and value_elem is not None:
                        if key_elem.text == method_text:
                            try:
                                # Mapea los tipos de Katalon a nuestro SelectorType
                                method_mapping = {
                                    'XPATH': SelectorType.XPATH,
                                    'CSS': SelectorType.CSS,
                                    'ID': SelectorType.ID,
                                    'NAME': SelectorType.NAME,
                                    'CLASS_NAME': SelectorType.CLASS_NAME,
                                    'TAG_NAME': SelectorType.TAG_NAME,
                                    'LINK_TEXT': SelectorType.LINK_TEXT,
                                    'PARTIAL_LINK_TEXT': SelectorType.PARTIAL_LINK_TEXT
                                }
                                
                                selector_type = method_mapping.get(method_text, SelectorType.XPATH)
                                return selector_type, value_elem.text or default_value
                            except ValueError:
                                logger.warning(f"Método de selector desconocido: {method_text}")
        
        # Busca primero el selector en las propiedades (fallback)
        for prop in properties:
            prop_name_lower = prop.name.lower()
            
            if prop_name_lower in ['xpath', 'css', 'id', 'name', 'class', 'tag']:
                try:
                    if prop_name_lower == 'xpath':
                        return SelectorType.XPATH, prop.value
                    elif prop_name_lower == 'css':
                        return SelectorType.CSS, prop.value
                    elif prop_name_lower == 'id':
                        return SelectorType.ID, prop.value
                    elif prop_name_lower == 'name':
                        return SelectorType.NAME, prop.value
                    elif prop_name_lower == 'class':
                        return SelectorType.CLASS_NAME, prop.value
                    elif prop_name_lower == 'tag':
                        return SelectorType.TAG_NAME, prop.value
                except ValueError:
                    continue
        
        # Busca el selector en elementos XML específicos
        selector_elem = root.find('.//selector')
        if selector_elem is not None:
            method = selector_elem.get('method', 'xpath')
            value = selector_elem.get('value', default_value)
            
            try:
                selector_type = SelectorType(method.lower())
                return selector_type, value
            except ValueError:
                logger.warning(f"Método de selector desconocido: {method}")
        
        # Busca el elemento objectLocator (común en Katalon)
        locator_elem = root.find('.//objectLocator')
        if locator_elem is not None:
            method = locator_elem.get('locatorMethod', 'xpath')
            value = locator_elem.get('locatorValue', default_value)
            
            try:
                # Mapea los métodos de localizador de Katalon a nuestro SelectorType
                method_mapping = {
                    'xpath': SelectorType.XPATH,
                    'css': SelectorType.CSS,
                    'id': SelectorType.ID,
                    'name': SelectorType.NAME,
                    'class': SelectorType.CLASS_NAME,
                    'tagname': SelectorType.TAG_NAME,
                    'linktext': SelectorType.LINK_TEXT,
                    'partiallinktext': SelectorType.PARTIAL_LINK_TEXT
                }
                
                selector_type = method_mapping.get(method.lower(), SelectorType.XPATH)
                return selector_type, value
                
            except Exception as e:
                logger.warning(f"Error al analizar el localizador de objetos: {str(e)}")
        
        return default_method, default_value
