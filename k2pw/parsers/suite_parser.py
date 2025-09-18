"""
Analizador de Test Suite para suites y colecciones de pruebas de Katalon Studio.

Analiza archivos .ts (Test Suite) y .tsc (Test Suite Collection) para extraer
la configuración de la suite y las referencias a los casos de prueba.
"""

import logging
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Optional

from ..ir import TestSuite, TestSuiteCollection

logger = logging.getLogger(__name__)


class TestSuiteParser:
    """
    Analizador para archivos de Test Suite y Test Suite Collection de Katalon.
    
    Maneja archivos XML .ts (Test Suite) y .tsc (Test Suite Collection)
    para crear representaciones IR completas de TestSuite y TestSuiteCollection.
    """
    
    def __init__(self, suites_path: Path):
        """Inicializa con la ruta del directorio de Test Suites o Test Suite Collections."""
        self.suites_path = Path(suites_path)
        
    def parse_all_test_suites(self) -> Dict[str, TestSuite]:
        """
        Analiza todas las suites de pruebas del directorio de Test Suites.
        
        Devuelve:
            Diccionario que mapea el ID de la suite de pruebas a instancias de TestSuite
        """
        test_suites = {}
        
        if not self.suites_path.exists():
            logger.warning(f"La ruta de Test Suites no existe: {self.suites_path}")
            return test_suites
        
        # Encuentra todos los archivos .ts recursivamente
        ts_files = list(self.suites_path.rglob("*.ts"))
        logger.debug(f"Se encontraron {len(ts_files)} archivos .ts en el directorio de Test Suites")
        
        for ts_file in ts_files:
            try:
                test_suite = self.parse_test_suite_file(ts_file)
                if test_suite:
                    test_suites[test_suite.id] = test_suite
                    
            except Exception as e:
                logger.error(f"Error al analizar {ts_file}: {str(e)}")
                continue
        
        return test_suites
    
    def parse_all_test_suite_collections(self) -> Dict[str, TestSuiteCollection]:
        """
        Analiza todas las colecciones de suites de pruebas del directorio de Test Suite Collections.
        
        Devuelve:
            Diccionario que mapea el ID de la colección a instancias de TestSuiteCollection
        """
        collections = {}
        
        if not self.suites_path.exists():
            logger.warning(f"La ruta de Test Suite Collections no existe: {self.suites_path}")
            return collections
        
        # Encuentra todos los archivos .tsc recursivamente
        tsc_files = list(self.suites_path.rglob("*.tsc"))
        logger.debug(f"Se encontraron {len(tsc_files)} archivos .tsc en el directorio de Test Suite Collections")
        
        for tsc_file in tsc_files:
            try:
                collection = self.parse_test_suite_collection_file(tsc_file)
                if collection:
                    collections[collection.id] = collection
                    
            except Exception as e:
                logger.error(f"Error al analizar {tsc_file}: {str(e)}")
                continue
        
        return collections
    
    def parse_test_suite_file(self, ts_file: Path) -> Optional[TestSuite]:
        """
        Analiza un solo archivo .ts en un TestSuite.
        
        Args:
            ts_file: Ruta al archivo .ts
            
        Returns:
            Instancia de TestSuite o None si el análisis falla
        """
        try:
            tree = ET.parse(ts_file)
            root = tree.getroot()
            
            # Extrae información básica
            suite_id = self._get_relative_path_id(ts_file)
            name = root.get('name', ts_file.stem)
            description = self._get_element_text(root, 'description')
            
            # Analiza la configuración de ejecución
            execution_mode = self._get_element_text(root, 'executionMode') or 'SEQUENTIAL'
            browser_type = self._get_element_text(root, 'browserType') or 'Chrome'
            
            # Analiza las referencias a los casos de prueba
            test_cases = self._parse_test_case_references(root)
            
            return TestSuite(
                id=suite_id,
                name=name,
                description=description,
                test_cases=test_cases,
                execution_mode=execution_mode,
                browser_type=browser_type
            )
            
        except ET.ParseError as e:
            logger.error(f"Error de análisis XML en {ts_file}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error inesperado al analizar {ts_file}: {str(e)}")
            return None
    
    def parse_test_suite_collection_file(self, tsc_file: Path) -> Optional[TestSuiteCollection]:
        """
        Analiza un solo archivo .tsc en un TestSuiteCollection.
        
        Args:
            tsc_file: Ruta al archivo .tsc
            
        Returns:
            Instancia de TestSuiteCollection o None si el análisis falla
        """
        try:
            tree = ET.parse(tsc_file)
            root = tree.getroot()
            
            # Extrae información básica
            collection_id = self._get_relative_path_id(tsc_file)
            name = root.get('name', tsc_file.stem)
            description = self._get_element_text(root, 'description')
            
            # Analiza la configuración de ejecución
            execution_mode = self._get_element_text(root, 'executionMode') or 'PARALLEL'
            
            # Analiza las referencias a las suites de pruebas
            test_suites = self._parse_test_suite_references(root)
            
            return TestSuiteCollection(
                id=collection_id,
                name=name,
                description=description,
                test_suites=test_suites,
                execution_mode=execution_mode
            )
            
        except ET.ParseError as e:
            logger.error(f"Error de análisis XML en {tsc_file}: {str(e)}")
            return None
        except Exception as e:
            logger.error(f"Error inesperado al analizar {tsc_file}: {str(e)}")
            return None
    
    def _parse_test_case_references(self, root: ET.Element) -> List[str]:
        """
        Analiza las referencias a los casos de prueba de un XML de suite de pruebas.
        
        Args:
            root: Elemento XML raíz de la suite de pruebas
            
        Returns:
            Lista de IDs de casos de prueba
        """
        test_cases = []
        
        # Busca entradas de casos de prueba
        test_case_entries = root.findall('.//testCaseEntry')
        
        for entry in test_case_entries:
            test_case_id = entry.get('testCaseId', '')
            if test_case_id:
                # Limpia el ID del caso de prueba (elimina el prefijo Test Cases/ si está presente)
                if test_case_id.startswith('Test Cases/'):
                    test_case_id = test_case_id[11:]  # Elimina el prefijo 'Test Cases/'
                test_cases.append(test_case_id)
        
        # Formato alternativo - elementos testcase
        testcase_elements = root.findall('.//testcase')
        
        for testcase in testcase_elements:
            # Comprueba diferentes atributos posibles
            for attr in ['id', 'path', 'name']:
                test_case_id = testcase.get(attr, '')
                if test_case_id:
                    if test_case_id.startswith('Test Cases/'):
                        test_case_id = test_case_id[11:]
                    if test_case_id not in test_cases:
                        test_cases.append(test_case_id)
                    break
        
        # Busca rutas de casos de prueba incrustadas
        test_paths = root.findall('.//testCasePath')
        for path_elem in test_paths:
            if path_elem.text:
                test_case_id = path_elem.text
                if test_case_id.startswith('Test Cases/'):
                    test_case_id = test_case_id[11:]
                if test_case_id not in test_cases:
                    test_cases.append(test_case_id)
        
        return test_cases
    
    def _parse_test_suite_references(self, root: ET.Element) -> List[str]:
        """
        Analiza las referencias a las suites de pruebas de un XML de colección de suites de pruebas.
        
        Args:
            root: Elemento XML raíz de la colección de suites de pruebas
            
        Returns:
            Lista de IDs de suites de pruebas
        """
        test_suites = []
        
        # Busca entradas de suites de pruebas
        test_suite_entries = root.findall('.//testSuiteEntry')
        
        for entry in test_suite_entries:
            test_suite_id = entry.get('testSuiteId', '')
            if test_suite_id:
                # Limpia el ID de la suite de pruebas (elimina el prefijo Test Suites/ si está presente)
                if test_suite_id.startswith('Test Suites/'):
                    test_suite_id = test_suite_id[12:]  # Elimina el prefijo 'Test Suites/'
                test_suites.append(test_suite_id)
        
        # Formato alternativo - elementos testsuite
        testsuite_elements = root.findall('.//testsuite')
        
        for testsuite in testsuite_elements:
            # Comprueba diferentes atributos posibles
            for attr in ['id', 'path', 'name']:
                test_suite_id = testsuite.get(attr, '')
                if test_suite_id:
                    if test_suite_id.startswith('Test Suites/'):
                        test_suite_id = test_suite_id[12:]
                    if test_suite_id not in test_suites:
                        test_suites.append(test_suite_id)
                    break
        
        # Busca rutas de suites de pruebas incrustadas
        suite_paths = root.findall('.//testSuitePath')
        for path_elem in suite_paths:
            if path_elem.text:
                test_suite_id = path_elem.text
                if test_suite_id.startswith('Test Suites/'):
                    test_suite_id = test_suite_id[12:]
                if test_suite_id not in test_suites:
                    test_suites.append(test_suite_id)
        
        return test_suites
    
    def _get_relative_path_id(self, suite_file: Path) -> str:
        """
        Genera el ID de la suite a partir de la ruta relativa dentro del directorio de suites.
        
        Args:
            suite_file: Ruta al archivo .ts o .tsc
            
        Returns:
            Ruta relativa como ID de la suite
        """
        try:
            relative_path = suite_file.relative_to(self.suites_path)
            # Elimina la extensión del archivo y convierte al formato de ID
            suite_id = str(relative_path.with_suffix(''))
            # Reemplaza los separadores de ruta con barras diagonales para mayor consistencia
            return suite_id.replace('\\\\', '/')
        except ValueError:
            # Fallback al nombre del archivo si falla el cálculo de la ruta relativa
            return suite_file.stem
    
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
