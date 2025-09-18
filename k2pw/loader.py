"""
Cargador de proyectos para proyectos de Katalon Studio.

Maneja la detección de rutas, la validación de proyectos y orquesta el proceso de análisis.
"""

import logging
from pathlib import Path
from typing import List, Optional

from .ir import KatalonProjectIR, ValidationResult
from .parsers.repo_parser import ObjectRepositoryParser
from .parsers.testcase_parser import TestCaseParser
from .parsers.suite_parser import TestSuiteParser

logger = logging.getLogger(__name__)


class ProjectLoader:
    """
    Clase principal del cargador para proyectos de Katalon Studio.
    
    Responsable de:
    - Detectar y validar la estructura del proyecto
    - Orquestar el análisis de los diferentes componentes del proyecto
    - Construir la representación IR completa
    """
    
    def __init__(self, project_path: Path):
        """Inicializa el cargador con una ruta de proyecto."""
        self.project_path = Path(project_path).resolve()
        self.project_name = self.project_path.name
        
    def validate_project(self) -> ValidationResult:
        """
        Valida que la ruta dada contenga un proyecto válido de Katalon Studio.
        
        Devuelve:
            ValidationResult con el estado de validación y cualquier error/advertencia
        """
        errors = []
        warnings = []
        
        # Comprueba si el directorio del proyecto existe
        if not self.project_path.exists():
            errors.append(f"La ruta del proyecto no existe: {self.project_path}")
            return ValidationResult(is_valid=False, errors=errors)
        
        if not self.project_path.is_dir():
            errors.append(f"La ruta del proyecto no es un directorio: {self.project_path}")
            return ValidationResult(is_valid=False, errors=errors)
        
        # Comprueba los archivos/directorios esenciales del proyecto Katalon
        required_paths = [
            "Object Repository",
            "Test Cases",
            ".project"
        ]
        
        for req_path in required_paths:
            full_path = self.project_path / req_path
            if not full_path.exists():
                errors.append(f"Falta la ruta requerida: {req_path}")
        
        # Comprueba los directorios opcionales pero comunes
        optional_paths = [
            "Test Suites",
            "Test Suite Collections",
            "Keywords",
            "Profiles",
            "Data Files",
            "Libs"
        ]
        
        for opt_path in optional_paths:
            full_path = self.project_path / opt_path
            if not full_path.exists():
                warnings.append(f"Directorio opcional no encontrado: {opt_path}")
        
        # Comprueba el contenido del archivo .project (validación XML básica)
        project_file = self.project_path / ".project"
        if project_file.exists():
            try:
                content = project_file.read_text(encoding='utf-8')
                if '<nature>org.eclipse.jdt.groovy.core.groovyNature</nature>' not in content:
                    warnings.append("El proyecto puede no ser un proyecto Groovy/Katalon")
            except Exception as e:
                warnings.append(f"No se pudo leer el archivo .project: {str(e)}")
        
        is_valid = len(errors) == 0
        return ValidationResult(is_valid=is_valid, errors=errors, warnings=warnings)
    
    def load_project(self) -> KatalonProjectIR:
        """
        Carga y analiza todo el proyecto de Katalon.
        
        Devuelve:
            Representación completa de KatalonProjectIR del proyecto
            
        Lanza:
            ValueError: Si la validación del proyecto falla
            Exception: Si el análisis falla
        """
        # Primero valida el proyecto
        validation_result = self.validate_project()
        if not validation_result.is_valid:
            error_msg = "La validación del proyecto falló:\\n" + "\\n".join(validation_result.errors)
            raise ValueError(error_msg)
        
        # Registra advertencias si las hay
        for warning in validation_result.warnings:
            logger.warning(warning)
        
        # Inicializa el IR
        project_ir = KatalonProjectIR(
            project_name=self.project_name,
            project_path=self.project_path
        )
        
        # Analiza los diferentes componentes
        try:
            self._parse_object_repository(project_ir)
            self._parse_test_cases(project_ir)
            self._parse_test_suites(project_ir)
            self._parse_keywords(project_ir)
            self._parse_profiles(project_ir)
            self._parse_project_metadata(project_ir)
            
        except Exception as e:
            logger.error(f"Error durante el análisis del proyecto: {str(e)}")
            raise
        
        logger.info(f"Proyecto Katalon cargado con éxito: {self.project_name}")
        logger.info(f"  - Objetos de prueba: {len(project_ir.test_objects)}")
        logger.info(f"  - Casos de prueba: {len(project_ir.test_cases)}")
        logger.info(f"  - Suites de pruebas: {len(project_ir.test_suites)}")
        logger.info(f"  - Palabras clave personalizadas: {len(project_ir.custom_keywords)}")
        
        return project_ir
    
    def _parse_object_repository(self, project_ir: KatalonProjectIR) -> None:
        """Analiza los archivos del Repositorio de Objetos."""
        repo_path = self.project_path / "Object Repository"
        if not repo_path.exists():
            logger.warning("Directorio del Repositorio de Objetos no encontrado")
            return
        
        parser = ObjectRepositoryParser(repo_path)
        test_objects = parser.parse_all_objects()
        project_ir.test_objects.update(test_objects)
        
        logger.debug(f"Analizados {len(test_objects)} objetos de prueba del Repositorio de Objetos")
    
    def _parse_test_cases(self, project_ir: KatalonProjectIR) -> None:
        """Analiza los Casos de Prueba."""
        testcases_path = self.project_path / "Test Cases"
        if not testcases_path.exists():
            logger.warning("Directorio de Casos de Prueba no encontrado")
            return
        
        parser = TestCaseParser(testcases_path)
        test_cases = parser.parse_all_test_cases()
        project_ir.test_cases.update(test_cases)
        
        logger.debug(f"Analizados {len(test_cases)} casos de prueba")
    
    def _parse_test_suites(self, project_ir: KatalonProjectIR) -> None:
        """Analiza las Suites de Pruebas y las Colecciones de Suites de Pruebas."""
        suites_path = self.project_path / "Test Suites"
        collections_path = self.project_path / "Test Suite Collections"
        
        if suites_path.exists():
            parser = TestSuiteParser(suites_path)
            test_suites = parser.parse_all_test_suites()
            project_ir.test_suites.update(test_suites)
            logger.debug(f"Analizadas {len(test_suites)} suites de pruebas")
        
        if collections_path.exists():
            parser = TestSuiteParser(collections_path)
            test_suite_collections = parser.parse_all_test_suite_collections()
            project_ir.test_suite_collections.update(test_suite_collections)
            logger.debug(f"Analizadas {len(test_suite_collections)} colecciones de suites de pruebas")
    
    def _parse_keywords(self, project_ir: KatalonProjectIR) -> None:
        """Analiza las Palabras Clave personalizadas."""
        keywords_path = self.project_path / "Keywords"
        if not keywords_path.exists():
            logger.debug("Directorio de Palabras Clave no encontrado")
            return
        
        # El análisis de palabras clave personalizadas se implementará
        # Por ahora, solo registra que encontramos el directorio
        logger.debug("Directorio de Palabras Clave encontrado pero el análisis aún no está implementado")
    
    def _parse_profiles(self, project_ir: KatalonProjectIR) -> None:
        """Analiza los Perfiles de Ejecución y las Variables Globales."""
        profiles_path = self.project_path / "Profiles"
        if not profiles_path.exists():
            logger.debug("Directorio de Perfiles no encontrado")
            return
        
        # El análisis de perfiles se implementará
        # Por ahora, solo registra que encontramos el directorio
        logger.debug("Directorio de Perfiles encontrado pero el análisis aún no está implementado")
    
    def _parse_project_metadata(self, project_ir: KatalonProjectIR) -> None:
        """Analiza los metadatos del proyecto desde .project y otros archivos de configuración."""
        project_file = self.project_path / ".project"
        
        if project_file.exists():
            try:
                # Extracción básica de metadatos del archivo .project
                content = project_file.read_text(encoding='utf-8')
                # Esto podría mejorarse con un análisis XML adecuado
                logger.debug("Archivo de metadatos del proyecto encontrado")
            except Exception as e:
                logger.warning(f"No se pudieron analizar los metadatos del proyecto: {str(e)}")
    
    def get_project_paths(self) -> dict:
        """
        Obtiene un diccionario de rutas importantes del proyecto.
        
        Devuelve:
            Dict que mapea nombres de rutas a objetos Path
        """
        return {
            'root': self.project_path,
            'object_repository': self.project_path / "Object Repository",
            'test_cases': self.project_path / "Test Cases", 
            'test_suites': self.project_path / "Test Suites",
            'test_suite_collections': self.project_path / "Test Suite Collections",
            'keywords': self.project_path / "Keywords",
            'profiles': self.project_path / "Profiles",
            'data_files': self.project_path / "Data Files",
            'libs': self.project_path / "Libs",
        }
