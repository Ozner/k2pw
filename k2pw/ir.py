"""
Modelos de Representación Intermedia (IR) usando Pydantic.

Estos modelos representan la estructura del proyecto Katalon analizada
antes de generar el código Playwright TypeScript.
"""

from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
from enum import Enum


class SelectorType(str, Enum):
    """Tipos de selectores soportados en Katalon."""
    CSS = "css"
    XPATH = "xpath"
    ID = "id"
    NAME = "name"
    CLASS_NAME = "class"
    TAG_NAME = "tag"
    LINK_TEXT = "link_text"
    PARTIAL_LINK_TEXT = "partial_link_text"


class TestObjectProperty(BaseModel):
    """Propiedad individual de un Test Object."""
    name: str
    value: str


class TestObject(BaseModel):
    """Representación de un Test Object de Katalon."""
    id: str
    name: str
    description: Optional[str] = None
    tag: str = "WebUI"
    properties: List[TestObjectProperty] = Field(default_factory=list)
    selector_method: SelectorType = SelectorType.XPATH
    selector_value: str
    is_active: bool = True


class GlobalVariable(BaseModel):
    """Representación de una Variable Global de Katalon."""
    name: str
    value: Any
    description: Optional[str] = None


class ExecutionProfile(BaseModel):
    """Representación de un Perfil de Ejecución de Katalon."""
    name: str
    description: Optional[str] = None
    global_variables: Dict[str, Any] = Field(default_factory=dict)


class KeywordParameter(BaseModel):
    """Parámetro para una palabra clave personalizada."""
    name: str
    type: str = "Object"
    default_value: Optional[Any] = None


class CustomKeyword(BaseModel):
    """Representación de una Palabra Clave Personalizada."""
    name: str
    class_name: str
    method_name: str
    parameters: List[KeywordParameter] = Field(default_factory=list)
    return_type: str = "void"
    groovy_code: str
    description: Optional[str] = None


class TestStep(BaseModel):
    """Paso de prueba individual en un caso de prueba."""
    keyword: str
    parameters: List[Any] = Field(default_factory=list)
    object_id: Optional[str] = None
    comment: Optional[str] = None


class TestCase(BaseModel):
    """Representación de un Caso de Prueba de Katalon."""
    id: str
    name: str
    description: Optional[str] = None
    source_file: Path
    steps: List[TestStep] = Field(default_factory=list)
    variables: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)


class TestSuite(BaseModel):
    """Representación de una Suite de Pruebas de Katalon."""
    id: str
    name: str
    description: Optional[str] = None
    test_cases: List[str] = Field(default_factory=list)  # IDs de Casos de Prueba
    execution_mode: str = "SEQUENTIAL"
    browser_type: str = "Chrome"


class TestSuiteCollection(BaseModel):
    """Representación de una Colección de Suites de Pruebas de Katalon."""
    id: str
    name: str
    description: Optional[str] = None
    test_suites: List[str] = Field(default_factory=list)  # IDs de Suites de Pruebas
    execution_mode: str = "PARALLEL"


class ValidationResult(BaseModel):
    """Resultado de la validación del proyecto."""
    is_valid: bool
    errors: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)


class KatalonProjectIR(BaseModel):
    """
    Representación Intermedia completa de un proyecto de Katalon.
    
    Este es el modelo principal que contiene toda la información analizada
    de un proyecto de Katalon Studio.
    """
    project_name: str
    project_path: Path
    
    # Repositorio de Objetos
    test_objects: Dict[str, TestObject] = Field(default_factory=dict)
    
    # Casos de Prueba
    test_cases: Dict[str, TestCase] = Field(default_factory=dict)
    
    # Suites de Pruebas
    test_suites: Dict[str, TestSuite] = Field(default_factory=dict)
    test_suite_collections: Dict[str, TestSuiteCollection] = Field(default_factory=dict)
    
    # Palabras Clave
    custom_keywords: Dict[str, CustomKeyword] = Field(default_factory=dict)
    
    # Configuración del Proyecto
    global_variables: Dict[str, GlobalVariable] = Field(default_factory=dict)
    execution_profiles: Dict[str, ExecutionProfile] = Field(default_factory=dict)
    
    # Metadatos
    version: Optional[str] = None
    katalon_version: Optional[str] = None
    
    def get_test_object_by_id(self, object_id: str) -> Optional[TestObject]:
        """Obtiene un objeto de prueba por su ID."""
        return self.test_objects.get(object_id)
    
    def get_test_case_by_id(self, case_id: str) -> Optional[TestCase]:
        """Obtiene un caso de prueba por su ID."""
        return self.test_cases.get(case_id)
    
    def get_all_referenced_objects(self, test_case: TestCase) -> List[TestObject]:
        """Obtiene todos los objetos de prueba referenciados en un caso de prueba."""
        referenced_objects = []
        for step in test_case.steps:
            if step.object_id and step.object_id in self.test_objects:
                referenced_objects.append(self.test_objects[step.object_id])
        return referenced_objects
