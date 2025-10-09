"""
Generador de código Playwright TypeScript.

Genera proyectos de prueba completos de Playwright a partir de la representación IR de Katalon.
"""

import logging
import json
from pathlib import Path
from typing import Dict, List, Optional

import jinja2

from ..ir import KatalonProjectIR, TestCase, TestObject, TestStep, SelectorType
from ..utils.selectors import normalize_selector
from ..llm.groovy_to_ts import GroovyToTypeScriptTranslator

logger = logging.getLogger(__name__)


class PlaywrightGenerator:
    """
    Generador para crear proyectos de prueba de Playwright TypeScript.
    
    Convierte la representación IR de Katalon en un proyecto completo de Playwright
    con archivos de prueba TypeScript, objetos de página y configuración.
    """
    
    def __init__(self, output_path: Path, use_llm: bool = False):
        """
        Inicializa el generador.
        
        Args:
            output_path: Directorio donde se generará el proyecto Playwright
            use_llm: Si se debe usar LLM para la traducción avanzada de Groovy a TypeScript
        """
        self.output_path = Path(output_path)
        self.use_llm = use_llm
        
        # Inicializa el entorno Jinja2
        template_dir = Path(__file__).parent / "templates"
        self.jinja_env = jinja2.Environment(
            loader=jinja2.FileSystemLoader(str(template_dir)),
            autoescape=False,
            trim_blocks=True,
            lstrip_blocks=True
        )
        
        # Inicializa el traductor LLM si se solicita
        self.llm_translator = None
        if use_llm:
            try:
                self.llm_translator = GroovyToTypeScriptTranslator()
            except Exception as e:
                logger.warning(f"No se pudo inicializar el traductor LLM: {str(e)}")
                self.use_llm = False
    
    def generate_project(self, project_ir: KatalonProjectIR) -> None:
        """
        Genera un proyecto completo de Playwright a partir de Katalon IR.
        
        Args:
            project_ir: Representación intermedia del proyecto Katalon
        """
        logger.info(f"Generando proyecto Playwright en: {self.output_path}")
        
        # Crea la estructura de directorios de salida
        self._create_directory_structure()
        
        # Genera los archivos de configuración del proyecto
        self._generate_project_config(project_ir)
        
        # Genera modelos de objetos de página a partir de objetos de prueba
        self._generate_page_objects(project_ir.test_objects)
        
        # Genera archivos de prueba a partir de casos de prueba
        self._generate_test_files(project_ir)
        
        # Genera utilidades y ayudantes
        self._generate_utilities(project_ir)
        
        logger.info("✅ ¡La generación del proyecto Playwright se completó con éxito!")
    
    def _create_directory_structure(self) -> None:
        """Crea la estructura básica de directorios del proyecto Playwright."""
        directories = [
            self.output_path,
            self.output_path / "tests",
            self.output_path / "pages",
            self.output_path / "utils",
            self.output_path / "fixtures",
            self.output_path / "test-results",
            self.output_path / "playwright-report"
        ]
        
        for directory in directories:
            directory.mkdir(parents=True, exist_ok=True)
            logger.debug(f"Directorio creado: {directory}")
    
    def _generate_project_config(self, project_ir: KatalonProjectIR) -> None:
        """Genera los archivos de configuración de Playwright."""
        
        # Genera playwright.config.ts
        config_content = self._generate_playwright_config(project_ir)
        config_file = self.output_path / "playwright.config.ts"
        config_file.write_text(config_content, encoding='utf-8')
        logger.debug("playwright.config.ts generado")
        
        # Genera package.json
        package_content = self._generate_package_json(project_ir)
        package_file = self.output_path / "package.json"
        package_file.write_text(package_content, encoding='utf-8')
        logger.debug("package.json generado")
        
        # Genera .gitignore
        gitignore_content = self._generate_gitignore()
        gitignore_file = self.output_path / ".gitignore"
        gitignore_file.write_text(gitignore_content, encoding='utf-8')
        logger.debug(".gitignore generado")
        
        # Genera tsconfig.json
        tsconfig_content = self._generate_tsconfig()
        tsconfig_file = self.output_path / "tsconfig.json"
        tsconfig_file.write_text(tsconfig_content, encoding='utf-8')
        logger.debug("tsconfig.json generado")
    
    def _generate_page_objects(self, test_objects: Dict[str, TestObject]) -> None:
        """Genera modelos de objetos de página a partir de los objetos de prueba de Katalon."""
        
        # Agrupa los objetos de prueba por páginas lógicas (basado en la estructura de carpetas)
        page_groups = self._group_objects_by_page(test_objects)
        
        for page_name, objects in page_groups.items():
            page_content = self._generate_page_object_file(page_name, objects)
            
            # Crea el archivo de la página
            page_file = self.output_path / "pages" / f"{page_name}.page.ts"
            page_file.write_text(page_content, encoding='utf-8')
            logger.debug(f"Objeto de página generado: {page_file}")
    
    def _generate_test_files(self, project_ir: KatalonProjectIR) -> None:
        """Genera archivos de prueba de Playwright a partir de los casos de prueba de Katalon."""
        
        for test_case_id, test_case in project_ir.test_cases.items():
            test_content = self._generate_test_file(test_case, project_ir)
            
            # Crea la ruta del archivo de prueba basada en la estructura del caso de prueba
            test_file_path = self._get_test_file_path(test_case_id)
            test_file = self.output_path / "tests" / test_file_path
            
            # Asegúrate de que el directorio padre exista
            test_file.parent.mkdir(parents=True, exist_ok=True)
            
            test_file.write_text(test_content, encoding='utf-8')
            logger.debug(f"Archivo de prueba generado: {test_file}")
    
    def _generate_utilities(self, project_ir: KatalonProjectIR) -> None:
        """Genera archivos de utilidad y ayudantes."""
        
        # Genera utilidades de prueba base
        utils_content = self._generate_test_utils()
        utils_file = self.output_path / "utils" / "test-utils.ts"
        utils_file.write_text(utils_content, encoding='utf-8')
        logger.debug("test-utils.ts generado")
        
        # Genera fixtures
        fixtures_content = self._generate_fixtures(project_ir)
        fixtures_file = self.output_path / "fixtures" / "base.ts"
        fixtures_file.write_text(fixtures_content, encoding='utf-8')
        logger.debug("fixtures/base.ts generado")
    
    def _generate_playwright_config(self, project_ir: KatalonProjectIR) -> str:
        """Genera el contenido de playwright.config.ts."""
        return '''import { defineConfig, devices } from '@playwright/test';

/**
 * Configuración de Playwright generada a partir del proyecto de Katalon Studio.
 * Ver https://playwright.dev/docs/test-configuration.
 */
export default defineConfig({
  testDir: './tests',
  /* Ejecutar pruebas en archivos en paralelo */
  fullyParallel: true,
  /* Fallar la compilación en CI si accidentalmente dejaste test.only en el código fuente. */
  forbidOnly: !!process.env.CI,
  /* Reintentar solo en CI */
  retries: process.env.CI ? 2 : 0,
  /* Optar por no ejecutar pruebas en paralelo en CI. */
  workers: process.env.CI ? 1 : undefined,
  /* Reportero a usar. Ver https://playwright.dev/docs/test-reporters */
  reporter: 'html',
  /* Configuraciones compartidas para todos los proyectos a continuación. Ver https://playwright.dev/docs/api/class-testoptions. */
  use: {
    /* URL base para usar en acciones como `await page.goto('/')`. */
    baseURL: 'http://localhost:3000',
    /* Recopilar traza al reintentar la prueba fallida. Ver https://playwright.dev/docs/trace-viewer */
    trace: 'on-first-retry',
    /* Tomar captura de pantalla en caso de fallo */
    screenshot: 'only-on-failure',
  },

  /* Configurar proyectos para los principales navegadores */
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
    {
      name: 'webkit',
      use: { ...devices['Desktop Safari'] },
    },
    /* Probar contra vistas móviles. */
    {
      name: 'Mobile Chrome',
      use: { ...devices['Pixel 5'] },
    },
    {
      name: 'Mobile Safari',
      use: { ...devices['iPhone 12'] },
    },
  ],

  /* Ejecutar tu servidor de desarrollo local antes de iniciar las pruebas */
  // webServer: {
  //   command: 'npm run start',
  //   url: 'http://localhost:3000',
  //   reuseExistingServer: !process.env.CI,
  // },
});
'''
    
    def _generate_package_json(self, project_ir: KatalonProjectIR) -> str:
        """Genera el contenido de package.json."""
        package_data = {
            "name": f"{project_ir.project_name.lower().replace(' ', '-')}-playwright-tests",
            "version": "1.0.0",
            "description": f"Pruebas de Playwright convertidas del proyecto de Katalon Studio: {project_ir.project_name}",
            "main": "index.js",
            "scripts": {
                "test": "playwright test",
                "test:ui": "playwright test --ui",
                "test:headed": "playwright test --headed",
                "test:debug": "playwright test --debug",
                "report": "playwright show-report",
                "install:browsers": "playwright install"
            },
            "keywords": ["playwright", "testing", "e2e", "katalon-converted"],
            "author": "k2pw converter",
            "license": "ISC",
            "devDependencies": {
                "@playwright/test": "^1.40.0",
                "@types/node": "^20.0.0",
                "typescript": "^5.0.0"
            }
        }
        
        return json.dumps(package_data, indent=2)
    
    def _generate_gitignore(self) -> str:
        """Genera el contenido de .gitignore."""
        return '''# Dependencias
node_modules/

# Playwright
test-results/
playwright-report/
playwright/.cache/

# TypeScript
*.tsbuildinfo

# Variables de entorno
.env
.env.local

# Archivos generados por el SO
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# IDE
.vscode/
.idea/
*.swp
*.swo
*~

# Registros
*.log
npm-debug.log*
yarn-debug.log*
yarn-error.log*
'''
    
    def _generate_tsconfig(self) -> str:
        """Genera el contenido de tsconfig.json."""
        tsconfig_data = {
            "compilerOptions": {
                "target": "ES2020",
                "lib": ["ES2020"],
                "module": "commonjs",
                "moduleResolution": "node",
                "strict": True,
                "esModuleInterop": True,
                "skipLibCheck": True,
                "forceConsistentCasingInFileNames": True,
                "resolveJsonModule": True,
                "types": ["node", "@playwright/test"]
            },
            "include": ["tests/**/*", "pages/**/*", "utils/**/*", "fixtures/**/*"],
            "exclude": ["node_modules"]
        }
        
        return json.dumps(tsconfig_data, indent=2)
    
    def _generate_test_file(self, test_case: TestCase, project_ir: KatalonProjectIR) -> str:
        """Genera el contenido de un archivo de prueba individual."""
        template = self.jinja_env.get_template('spec.ts.jinja')
        
        # Prepara el contexto de la plantilla
        context = {
            'test_case': test_case,
            'project_ir': project_ir,
            'steps': self._convert_steps_to_playwright(test_case.steps, project_ir),
            'imports': self._get_required_imports(test_case, project_ir)
        }
        
        return template.render(**context)
    
    def _convert_steps_to_playwright(self, steps: List[TestStep], project_ir: KatalonProjectIR) -> List[Dict]:
        """Convierte los pasos de prueba de Katalon a acciones de Playwright."""
        playwright_steps = []
        
        for step in steps:
            pw_step = self._convert_single_step(step, project_ir)
            if pw_step:
                playwright_steps.append(pw_step)
        
        return playwright_steps
    
    def _convert_single_step(self, step: TestStep, project_ir: KatalonProjectIR) -> Optional[Dict]:
        """Convierte un solo paso de Katalon a una acción de Playwright."""
        
        # Obtiene el objeto de prueba si se hace referencia a él
        test_object = None
        if step.object_id:
            test_object = project_ir.get_test_object_by_id(step.object_id)
        
        # Mapea las palabras clave de Katalon a las acciones de Playwright
        keyword_mapping = {
            'click': self._generate_click_action,
            'setText': self._generate_set_text_action,
            'getText': self._generate_get_text_action,
            'navigateToUrl': self._generate_navigate_action,
            'verifyElementPresent': self._generate_verify_element_action,
            'verifyElementVisible': self._generate_verify_visible_action,
            'waitForElementPresent': self._generate_wait_action,
            'openBrowser': self._generate_open_browser_action,
            'closeBrowser': self._generate_close_browser_action
        }
        
        converter = keyword_mapping.get(step.keyword)
        if converter:
            return converter(step, test_object)
        else:
            # Fallback para palabras clave desconocidas
            return {
                'action': 'comment',
                'code': f"// TODO: Convertir la palabra clave de Katalon '{step.keyword}' - {step.comment or ''}",
                'comment': f"Paso original: {step.keyword}({', '.join(map(str, step.parameters))})"
            }
    
    def _generate_click_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción de clic para Playwright."""
        if test_object:
            selector = normalize_selector(test_object.selector_method, test_object.selector_value)
            return {
                'action': 'click',
                'code': f"await page.click('{selector}')",
                'comment': f"Hacer clic en {test_object.name}"
            }
        else:
            return {
                'action': 'comment',
                'code': f"// TODO: Acción de clic - falta el objeto de prueba",
                'comment': f"Original: {step.keyword}"
            }
    
    def _generate_set_text_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción de entrada de texto para Playwright."""
        text_value = step.parameters[1] if len(step.parameters) > 1 else "text_value"
        
        if test_object:
            selector = normalize_selector(test_object.selector_method, test_object.selector_value)
            return {
                'action': 'fill',
                'code': f"await page.fill('{selector}', '{text_value}')",
                'comment': f"Establecer texto en {test_object.name}"
            }
        else:
            return {
                'action': 'comment',
                'code': f"// TODO: Acción de establecer texto - falta el objeto de prueba",
                'comment': f"Original: {step.keyword}"
            }
    
    def _generate_navigate_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción de navegación para Playwright."""
        url = step.parameters[0] if step.parameters else "url"
        return {
            'action': 'goto',
            'code': f"await page.goto('{url}')",
            'comment': f"Navegar a {url}"
        }
    
    def _generate_verify_element_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una verificación de presencia de elemento para Playwright."""
        if test_object:
            selector = normalize_selector(test_object.selector_method, test_object.selector_value)
            return {
                'action': 'expect',
                'code': f"await expect(page.locator('{selector}')).toBeVisible()",
                'comment': f"Verificar que {test_object.name} esté presente"
            }
        else:
            return {
                'action': 'comment',
                'code': f"// TODO: Acción de verificar elemento - falta el objeto de prueba",
                'comment': f"Original: {step.keyword}"
            }
    
    def _generate_wait_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción de espera para Playwright."""
        if test_object:
            selector = normalize_selector(test_object.selector_method, test_object.selector_value)
            return {
                'action': 'wait',
                'code': f"await page.waitForSelector('{selector}')",
                'comment': f"Esperar a que {test_object.name} esté presente"
            }
        else:
            return {
                'action': 'comment',
                'code': f"// TODO: Acción de espera - falta el objeto de prueba",
                'comment': f"Original: {step.keyword}"
            }
    
    def _generate_open_browser_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción de apertura de navegador (generalmente manejada por la configuración de la prueba)."""
        return {
            'action': 'comment',
            'code': f"// Navegador abierto automáticamente por el fixture de prueba de Playwright",
            'comment': f"Original: openBrowser"
        }
    
    def _generate_close_browser_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción de cierre de navegador (generalmente manejada por el desmontaje de la prueba)."""
        return {
            'action': 'comment',
            'code': f"// Navegador cerrado automáticamente por el fixture de prueba de Playwright",
            'comment': f"Original: closeBrowser"
        }
    
    def _generate_get_text_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción para obtener texto de un elemento."""
        if test_object:
            selector = self._generate_selector(test_object)
            return {
                'action': 'get_text',
                'code': f"const text = await page.locator('{selector}').textContent();",
                'selector': selector,
                'comment': f"Obtiene el texto de {test_object.id}"
            }
        else:
            return {
                'action': 'comment',
                'code': f"// TODO: Implementar getText - objeto de prueba no encontrado",
                'comment': f"Original: getText"
            }
    
    def _group_objects_by_page(self, test_objects: Dict[str, TestObject]) -> Dict[str, List[TestObject]]:
        """Agrupa los objetos de prueba por páginas lógicas basadas en sus rutas."""
        page_groups = {}
        
        for obj_id, test_object in test_objects.items():
            # Extrae el nombre de la página de la ruta del objeto (primera parte de la ruta)
            page_name = obj_id.split('/')[0] if '/' in obj_id else 'common'
            page_name = self._sanitize_page_name(page_name)
            
            if page_name not in page_groups:
                page_groups[page_name] = []
            
            page_groups[page_name].append(test_object)
        
        return page_groups
    
    def _sanitize_page_name(self, page_name: str) -> str:
        """Sanea el nombre de la página para usarlo como nombre de clase en TypeScript."""
        # Convierte a PascalCase y elimina caracteres especiales
        sanitized = ''.join(word.capitalize() for word in page_name.replace('-', '_').split('_'))
        # Asegúrate de que comience con una letra
        if not sanitized or not sanitized[0].isalpha():
            sanitized = 'Page' + sanitized
        return sanitized
    
    def _generate_page_object_file(self, page_name: str, objects: List[TestObject]) -> str:
        """Genera el contenido del archivo de objeto de página."""
        return f'''import {{ Page, Locator }} from '@playwright/test';
import {{ normalize_selector }} from '../utils/test-utils';

/**
 * Modelo de Objeto de Página para {page_name}
 * Generado a partir de los objetos de prueba de Katalon Studio
 */
export class {page_name}Page {{
  readonly page: Page;
  
{self._generate_locator_properties(objects)}

  constructor(page: Page) {{
    this.page = page;
{self._generate_locator_initializations(objects)}
  }}

{self._generate_page_methods(objects)}
}}
'''
    
    def _generate_locator_properties(self, objects: List[TestObject]) -> str:
        """Genera las declaraciones de propiedades del localizador."""
        properties = []
        for obj in objects:
            prop_name = self._sanitize_property_name(obj.name)
            properties.append(f"  readonly {prop_name}: Locator;")
        return '\\n'.join(properties)
    
    def _generate_locator_initializations(self, objects: List[TestObject]) -> str:
        """Genera las inicializaciones del localizador en el constructor."""
        initializations = []
        for obj in objects:
            prop_name = self._sanitize_property_name(obj.name)
            selector = normalize_selector(obj.selector_method, obj.selector_value)
            initializations.append(f"    this.{prop_name} = page.locator('{selector}');")
        return '\\n'.join(initializations)
    
    def _generate_page_methods(self, objects: List[TestObject]) -> str:
        """Genera métodos comunes de interacción con la página."""
        return '''
  /**
   * Navegar a esta página
   */
  async goto(url: string): Promise<void> {
    await this.page.goto(url);
  }

  /**
   * Esperar a que la página se cargue
   */
  async waitForLoad(): Promise<void> {
    await this.page.waitForLoadState('networkidle');
  }
'''
    
    def _sanitize_property_name(self, name: str) -> str:
        """Sanea el nombre de la propiedad para TypeScript."""
        # Convierte a camelCase y elimina caracteres especiales
        sanitized = ''.join(
            word.capitalize() if i > 0 else word.lower()
            for i, word in enumerate(name.replace('-', '_').replace(' ', '_').split('_'))
        )
        # Elimina caracteres no alfanuméricos
        sanitized = ''.join(c for c in sanitized if c.isalnum())
        # Asegúrate de que comience con una letra
        if not sanitized or not sanitized[0].isalpha():
            sanitized = 'element' + sanitized.capitalize()
        return sanitized
    
    def _get_test_file_path(self, test_case_id: str) -> Path:
        """Obtiene la ruta de salida para un archivo de prueba basada en el ID del caso de prueba."""
        # Convierte el ID del caso de prueba a una ruta de archivo
        # Usa pathlib para manejar rutas de forma multiplataforma
        parts = test_case_id.split('/')
        file_path = Path(*parts).with_suffix('.spec.ts')
        return file_path
    
    def _get_required_imports(self, test_case: TestCase, project_ir: KatalonProjectIR) -> List[str]:
        """Obtiene las importaciones requeridas para un archivo de prueba."""
        imports = ["import { test, expect } from '@playwright/test';"]
        
        # Agrega las importaciones de objetos de página basadas en los objetos de prueba referenciados
        referenced_objects = project_ir.get_all_referenced_objects(test_case)
        page_names = set()
        
        for obj in referenced_objects:
            page_name = obj.id.split('/')[0] if '/' in obj.id else 'common'
            page_name = self._sanitize_page_name(page_name)
            page_names.add(page_name)
        
        for page_name in page_names:
            imports.append(f"import {{ {page_name}Page }} from '../pages/{page_name.lower()}.page';")
        
        return imports
    
    def _generate_test_utils(self) -> str:
        """Genera el archivo de utilidades de prueba."""
        return '''import { SelectorType } from '../types/selector-types';

/**
 * Funciones de utilidad para las pruebas de Playwright
 * Generado a partir de la conversión del proyecto de Katalon Studio
 */

/**
 * Normaliza el selector del formato de Katalon al formato de Playwright
 */
export function normalize_selector(method: SelectorType, value: string): string {
  switch (method) {
    case 'css':
      return value;
    case 'xpath':
      return `xpath=${value}`;
    case 'id':
      return `#${value}`;
    case 'name':
      return `[name="${value}"]`;
    case 'class':
      return `.${value}`;
    case 'tag':
      return value;
    case 'link_text':
      return `text="${value}"`;
    case 'partial_link_text':
      return `text*="${value}"`;
    default:
      return value;
  }
}

/**
 * Esperar a un elemento con tiempo de espera
 */
export async function waitForElement(page: any, selector: string, timeout = 30000) {
  await page.waitForSelector(selector, { timeout });
}

/**
 * Clic seguro con espera
 */
export async function safeClick(page: any, selector: string) {
  await waitForElement(page, selector);
  await page.click(selector);
}

/**
 * Entrada de texto segura con espera
 */
export async function safeType(page: any, selector: string, text: string) {
  await waitForElement(page, selector);
  await page.fill(selector, text);
}
'''
    
    def _generate_fixtures(self, project_ir: KatalonProjectIR) -> str:
        """Genera los fixtures de Playwright."""
        return '''import { test as base } from '@playwright/test';

/**
 * Fixtures personalizados para las pruebas de Playwright
 * Generado a partir de la conversión del proyecto de Katalon Studio
 */

// Extender la prueba básica proporcionando fixtures personalizados
export const test = base.extend<{
  // Agrega tus fixtures personalizados aquí
  // Ejemplo: customPage: CustomPage;
}>({
  // Define tus fixtures aquí
  // Ejemplo:
  // customPage: async ({ page }, use) => {
  //   const customPage = new CustomPage(page);
  //   await use(customPage);
  // },
});

export { expect } from '@playwright/test';
'''
    
    # Métodos de utilidad adicionales para una mejor generación de código
    def _get_get_text_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una acción de obtención de texto para Playwright."""
        if test_object:
            selector = normalize_selector(test_object.selector_method, test_object.selector_value)
            return {
                'action': 'getText',
                'code': f"const text = await page.locator('{selector}').textContent()",
                'comment': f"Obtener texto de {test_object.name}"
            }
        else:
            return {
                'action': 'comment', 
                'code': f"// TODO: Acción de obtener texto - falta el objeto de prueba",
                'comment': f"Original: {step.keyword}"
            }
    
    def _generate_verify_visible_action(self, step: TestStep, test_object: Optional[TestObject]) -> Dict:
        """Genera una verificación de visibilidad de elemento para Playwright."""
        if test_object:
            selector = normalize_selector(test_object.selector_method, test_object.selector_value)
            return {
                'action': 'expect',
                'code': f"await expect(page.locator('{selector}')).toBeVisible()",
                'comment': f"Verificar que {test_object.name} sea visible"
            }
        else:
            return {
                'action': 'comment',
                'code': f"// TODO: Acción de verificar visibilidad - falta el objeto de prueba",
                'comment': f"Original: {step.keyword}"
            }
