"""
Interfaz de línea de comandos para k2pw usando Typer.
"""

import typer
from pathlib import Path
from typing import Optional

from .loader import ProjectLoader
from .codegen.generator import PlaywrightGenerator

app = typer.Typer(
    name="k2pw",
    help="Convert Katalon Studio projects to Playwright TypeScript"
)


@app.command()
def convert(
    katalon_path: Path = typer.Argument(
        ..., 
        help="Path to Katalon Studio project directory",
        exists=True,
        file_okay=False,
        dir_okay=True
    ),
    output_path: Path = typer.Option(
        Path("./outputs/playwright_project"),
        "--output", "-o",
        help="Output directory for Playwright project"
    ),
    use_llm: bool = typer.Option(
        False,
        "--use-llm",
        help="Use LLM for advanced Groovy to TypeScript translation"
    ),
    verbose: bool = typer.Option(
        False,
        "--verbose", "-v",
        help="Enable verbose logging"
    )
) -> None:
    """
    Convierte un proyecto de Katalon Studio a Playwright TypeScript.
    """
    typer.echo(f"Converting Katalon project from: {katalon_path}")
    typer.echo(f"Output directory: {output_path}")
    
    try:
        # Cargar y analizar el proyecto Katalon
        loader = ProjectLoader(katalon_path)
        project_ir = loader.load_project()
        
        # Generar el proyecto Playwright
        generator = PlaywrightGenerator(output_path, use_llm=use_llm)
        generator.generate_project(project_ir)
        
        typer.echo(f"✅ Conversion completed successfully!")
        typer.echo(f"Playwright project generated at: {output_path}")
        
    except Exception as e:
        typer.echo(f"❌ Error during conversion: {str(e)}", err=True)
        raise typer.Exit(1)


@app.command()
def validate(
    katalon_path: Path = typer.Argument(
        ...,
        help="Path to Katalon Studio project directory",
        exists=True,
        file_okay=False,
        dir_okay=True
    )
) -> None:
    """
    Valida la estructura de un proyecto de Katalon Studio.
    """
    typer.echo(f"Validating Katalon project: {katalon_path}")
    
    try:
        loader = ProjectLoader(katalon_path)
        validation_result = loader.validate_project()
        
        if validation_result.is_valid:
            typer.echo("✅ Project structure is valid")
        else:
            typer.echo("❌ Project validation failed:")
            for error in validation_result.errors:
                typer.echo(f"  - {error}")
            raise typer.Exit(1)
            
    except Exception as e:
        typer.echo(f"❌ Error during validation: {str(e)}", err=True)
        raise typer.Exit(1)


if __name__ == "__main__":
    app()
