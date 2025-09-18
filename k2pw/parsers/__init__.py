"""
Parsers package for different Katalon Studio file types.

Contains parsers for:
- Object Repository files (*.rs)
- Test Case files (*.tc, Groovy scripts)  
- Test Suite files (*.ts)
- Test Suite Collection files (*.tsc)
"""

from .repo_parser import ObjectRepositoryParser
from .testcase_parser import TestCaseParser
from .suite_parser import TestSuiteParser

__all__ = [
    "ObjectRepositoryParser",
    "TestCaseParser", 
    "TestSuiteParser"
]
