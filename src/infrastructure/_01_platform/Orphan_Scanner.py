"""
Module: Orphan_Scanner.py

Tujuan:
    Pendeteksian file kode yang tidak digunakan (orphan code).

Masalah:
    Akumulasi file yang tidak terpakai meningkatkan technical debt dan kompleksitas pemeliharaan.

Solusi:
    Implementasi OrphanScanner yang melakukan static analysis pada impor dan referensi teks.
"""
import ast
import glob
import os
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional, Set, Tuple

# Platform imports
try:
    from src.infrastructure._01_platform._02_observability.Logger_Structured import logger
    from src.infrastructure._01_platform._01_config import config
except ImportError:
    # Fallback for development/testing
    import logging
    logger = logging.getLogger(__name__)
    config = type('Config', (), {'get': lambda key, default=None: default})()


@dataclass
class CodeAnalysisResult:
    """Result of code analysis for a single file."""
    file_path: str
    file_name: str
    is_orphan: bool
    dependencies: List[str]
    dependents: List[str]
    last_modified: datetime
    size: int
    reason: Optional[str] = None


class OrphanScanner:
    """
    Hybrid Traceability Analyzer (Orphan Detector).
    
    Performs static analysis to find unused code files by analyzing
    import relationships and text-based dependencies.
    
    Features:
    - Platform-standard logging and configuration
    - Text-based dependency detection
    - Configurable scan paths and thresholds
    """
    
    def __init__(
        self,
        scan_paths: Optional[List[str]] = None,
        exclude_patterns: Optional[List[str]] = None,
        entry_points: Optional[List[str]] = None,
        min_dependents_threshold: int = 0,
    ):
        """Initialize the orphan scanner with configuration."""
        # Get configuration from platform config or use defaults
        self.scan_paths = scan_paths or config.get('SANITATION_SCAN_PATHS', default=['./src'])
        self.exclude_patterns = exclude_patterns or [
            "**/__init__.py",
            "**/tests/**",
            "**/venv/**",
            "**/__pycache__/**",
            "**/.pytest_cache/**",
            "**/.tox/**",
        ]
        self.entry_points = entry_points or config.get(
            'SANITATION_ENTRY_POINTS', 
            default=['src/bootstrap/3a-dev/main_platform_demo.py']
        )
        self.min_dependents_threshold = min_dependents_threshold
        
        self.file_contents: Dict[str, str] = {}  # file_path -> file_content
        self.analysis_results: List[CodeAnalysisResult] = []
        
        logger.info(
            "OrphanScanner initialized",
            extra={
                "scan_paths": self.scan_paths,
                "entry_points_count": len(self.entry_points),
                "min_dependents_threshold": self.min_dependents_threshold
            }
        )
    
    async def analyze(self) -> List[CodeAnalysisResult]:
        """
        Main analysis entry point.
        
        Returns:
            List of orphan file analysis results
        """
        logger.info("Starting Hybrid Traceability Analysis...")
        
        files = self._collect_source_files()
        logger.info(f"Collected {len(files)} source files for analysis")
        
        await self._identify_orphan_files(files)
        
        orphans = [r for r in self.analysis_results if r.is_orphan]
        orphans.sort(key=lambda x: x.size, reverse=True)
        
        logger.info(
            "Analysis complete",
            total_files=len(files),
            orphan_files=len(orphans),
            orphan_size_total=sum(o.size for o in orphans)
        )
        
        return orphans
    
    def _collect_source_files(self) -> List[str]:
        """Collect all Python source files from scan paths."""
        files = []
        
        for path_prefix in self.scan_paths:
            # Normalize path
            if not os.path.isabs(path_prefix):
                path_prefix = os.path.abspath(path_prefix)
            
            # Recursive glob for Python files
            pattern = os.path.join(path_prefix, "**/*.py")
            found_files = glob.glob(pattern, recursive=True)
            
            # Filter excluded patterns
            for file_path in found_files:
                abs_path = os.path.abspath(file_path)
                should_exclude = False
                
                for exclude in self.exclude_patterns:
                    # Simple pattern matching for common exclusions
                    if exclude.endswith('/**'):
                        exclude_dir = exclude[:-3]
                        if abs_path.startswith(os.path.abspath(exclude_dir)):
                            should_exclude = True
                            break
                    elif exclude in abs_path or re.search(exclude.replace('**', '.*'), abs_path):
                        should_exclude = True
                        break
                
                if not should_exclude:
                    files.append(abs_path)
        
        logger.debug(f"Collected {len(files)} files after exclusions")
        return files
    
    def _get_module_name_from_path(self, file_path: str) -> Tuple[str, str]:
        """
        Extract module name and base name from file path.
        
        Returns:
            Tuple of (module_name, base_name)
        """
        # Get base name without extension
        base_name = os.path.splitext(os.path.basename(file_path))[0]
        
        # Convert file path to module-like name (simplified)
        module_name = base_name
        
        # Special handling for __init__.py
        if base_name == '__init__':
            dir_name = os.path.basename(os.path.dirname(file_path))
            module_name = dir_name
        
        return module_name, base_name
    
    def _extract_imports(self, file_path: str) -> List[str]:
        """Extract import statements from a Python file using AST."""
        imports = []
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            tree = ast.parse(content)
            
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imports.append(alias.name.split('.')[0])
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imports.append(node.module.split('.')[0])
        
        except (SyntaxError, UnicodeDecodeError) as e:
            logger.warning(f"Failed to parse {file_path} for imports: {str(e)}")
        
        return imports
    
    async def _identify_orphan_files(self, files: List[str]) -> None:
        """Identify orphan files using text-based dependency analysis."""
        logger.info("Identifying orphan files using text-based dependency analysis...")
        
        # Read all file contents
        for file_path in files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    self.file_contents[file_path] = f.read()
            except (UnicodeDecodeError, IOError) as e:
                logger.warning(f"Failed to read {file_path}: {str(e)}")
                self.file_contents[file_path] = ''
        
        # Analyze each file
        for i, file_path in enumerate(files):
            if i % 100 == 0:
                logger.debug(f"Analyzed {i}/{len(files)} files...")
            
            # Get file stats
            try:
                stats = os.stat(file_path)
                last_modified = datetime.fromtimestamp(stats.st_mtime)
                size = stats.st_size
            except OSError:
                last_modified = datetime.now()
                size = 0
            
            # Extract module and base names for dependency checking
            module_name, base_name = self._get_module_name_from_path(file_path)
            
            # Find dependents (files that reference this file)
            dependents = []
            
            for other_path, content in self.file_contents.items():
                if other_path == file_path:
                    continue  # Skip self
                
                # Check for references to this module
                references_found = False
                
                # Check by module name
                if module_name and module_name != '__init__':
                    # Look for import statements or usage
                    if re.search(rf'\b{re.escape(module_name)}\b', content):
                        references_found = True
                
                # Check by base name (for class/function names)
                if base_name and base_name != '__init__':
                    # Look for class/function definitions that might match
                    if re.search(rf'\b{re.escape(base_name)}\b', content):
                        references_found = True
                
                # Check for relative imports
                rel_path = os.path.relpath(file_path, os.path.dirname(other_path))
                if '..' not in rel_path:  # Only check upward references
                    rel_module = os.path.splitext(rel_path)[0].replace('/', '.')
                    if rel_module and rel_module in content:
                        references_found = True
                
                if references_found:
                    dependents.append(other_path)
            
            # Check if this file is an entry point
            is_entry_point = any(
                os.path.abspath(entry) == os.path.abspath(file_path) 
                for entry in self.entry_points
            )
            
            # Determine if orphan
            is_orphan = False
            reason = None
            
            if is_entry_point:
                reason = "Entry point file"
            elif len(dependents) <= self.min_dependents_threshold:
                is_orphan = True
                reason = f"No dependents found (threshold: {self.min_dependents_threshold})"
            
            # Extract dependencies from this file
            dependencies = self._extract_imports(file_path)
            
            # Create analysis result
            result = CodeAnalysisResult(
                file_path=file_path,
                file_name=os.path.basename(file_path),
                is_orphan=is_orphan,
                dependencies=dependencies,
                dependents=dependents,
                last_modified=last_modified,
                size=size,
                reason=reason
            )
            
            self.analysis_results.append(result)
            
            if is_orphan:
                logger.debug(
                    f"Found orphan file: {os.path.basename(file_path)}",
                    dependents_count=len(dependents),
                    size=size
                )
    
    def generate_report(self) -> str:
        """Generate a markdown report of the analysis results."""
        orphans = [r for r in self.analysis_results if r.is_orphan]
        
        report = "# Hybrid Traceability Analysis Report\n\n"
        report += f"Generated: {datetime.now().isoformat()}\n"
        report += f"Scanner: OrphanScanner v1.0\n"
        report += f"Total Files Analyzed: {len(self.analysis_results)}\n"
        report += f"Orphan Files Found: {len(orphans)}\n"
        report += f"Orphan Size Total: {sum(o.size for o in orphans) / 1024:.2f} KB\n"
        report += f"Configuration:\n"
        report += f"- Scan Paths: {', '.join(self.scan_paths)}\n"
        report += f"- Entry Points: {len(self.entry_points)}\n"
        report += f"- Min Dependents Threshold: {self.min_dependents_threshold}\n\n"
        
        if orphans:
            report += "## 🚨 Orphan Files (Zombie Code)\n\n"
            
            # Group by directory
            orphans_by_dir: Dict[str, List[CodeAnalysisResult]] = {}
            for orphan in orphans:
                dir_path = os.path.dirname(orphan.file_path)
                orphans_by_dir.setdefault(dir_path, []).append(orphan)
            
            for dir_path, dir_orphans in sorted(orphans_by_dir.items()):
                report += f"### 📁 {dir_path}\n\n"
                
                for i, orphan in enumerate(sorted(dir_orphans, key=lambda x: x.size, reverse=True), 1):
                    report += f"#### {i}. {orphan.file_name}\n"
                    report += f"- **Path:** `{orphan.file_path}`\n"
                    report += f"- **Size:** {orphan.size / 1024:.2f} KB\n"
                    report += f"- **Last Modified:** {orphan.last_modified.strftime('%Y-%m-%d %H:%M:%S')}\n"
                    report += f"- **Dependents:** {len(orphan.dependents)}\n"
                    report += f"- **Dependencies:** {', '.join(orphan.dependencies) if orphan.dependencies else 'None'}\n"
                    report += f"- **Reason:** {orphan.reason}\n\n"
                    
                    # Show a few dependents if they exist
                    if orphan.dependents:
                        report += "  **Referenced by:**\n"
                        for dep in orphan.dependents[:3]:  # Show max 3
                            report += f"  - `{dep}`\n"
                        if len(orphan.dependents) > 3:
                            report += f"  - ... and {len(orphan.dependents) - 3} more\n"
                        report += "\n"
        else:
            report += "🎉 No orphan files found! Codebase is clean.\n"
        
        report += "\n---\n"
        report += "*Report generated by Platform Sanitation Module*"
        
        return report
    
    async def scan_and_report(self) -> str:
        """Convenience method to run analysis and return report."""
        await self.analyze()
        report = self.generate_report()
        
        logger.info("Orphan scan report generated", report_length=len(report))
        return report


# Standalone execution function
async def run_orphan_scan():
    """Standalone function to run orphan scan and save report."""
    scanner = OrphanScanner()
    orphans = await scanner.analyze()
    
    report = scanner.generate_report()
    
    # Save report
    report_path = "orphan-scan-report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    
    logger.info(f"Report saved to {report_path}")
    
    # Log summary
    if orphans:
        logger.warning(
            f"Found {len(orphans)} orphan files",
            total_size_kb=sum(o.size for o in orphans) / 1024
        )
    else:
        logger.info("No orphan files found")
    
    return orphans
