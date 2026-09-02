#!/usr/bin/env python3
"""
Blaxk Package Scrapper - Development Environment Migration Tool
A comprehensive package manager scanner and backup utility
"""

import os
import sys
import json
import subprocess
import platform
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import shutil

# Color codes for terminal output
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    UNDERLINE = '\033[4m'
    END = '\033[0m'

class PackageScrapper:
    def __init__(self):
        self.output_dir = Path("package_backups")
        self.timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        self.backup_dir = self.output_dir / self.timestamp
        self.packages = {}
        self.stats = {
            'total_packages': 0,
            'by_language': {},
            'scan_time': None
        }
        
    def clear_screen(self):
        """Clear terminal screen"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def print_banner(self):
        """Display application banner"""
        banner = f"""
{Colors.BOLD}{Colors.CYAN}
╔══════════════════════════════════════════════════════════╗
║                                                          ║
║           ██████╗ ██╗      █████╗ ██╗  ██╗██╗  ██╗     ║
║           ██╔══██╗██║     ██╔══██╗╚██╗██╔╝██║ ██╔╝     ║
║           ██████╔╝██║     ███████║ ╚███╔╝ █████╔╝      ║
║           ██╔══██╗██║     ██╔══██║ ██╔██╗ ██╔═██╗      ║
║           ██████╔╝███████╗██║  ██║██╔╝ ██╗██║  ██╗     ║
║           ╚═════╝ ╚══════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═╝     ║
║                                                          ║
║              PACKAGE SCRAPPER v1.0                       ║
║              for migration...                            ║
║                                                          ║
╚══════════════════════════════════════════════════════════╝
{Colors.END}
        """
        print(banner)
    
    def print_menu(self):
        """Display main menu"""
        menu = f"""
{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}

{Colors.GREEN}1.{Colors.END} List all packages
{Colors.GREEN}2.{Colors.END} List a specific language package
{Colors.GREEN}3.{Colors.END} List and export all
{Colors.GREEN}4.{Colors.END} Visit GitHub
{Colors.GREEN}5.{Colors.END} Compare with previous backup
{Colors.GREEN}6.{Colors.END} Check for package updates
{Colors.GREEN}7.{Colors.END} View statistics
{Colors.GREEN}8.{Colors.END} Settings
{Colors.GREEN}9.{Colors.END} Restore from backup
{Colors.GREEN}0.{Colors.END} Exit

{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}
"""
        print(menu)
    
    def run_command(self, command: List[str]) -> Tuple[bool, str]:
        """Execute shell command and return result"""
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=30
            )
            return result.returncode == 0, result.stdout
        except (subprocess.TimeoutExpired, FileNotFoundError, Exception):
            return False, ""
    
    def check_command_exists(self, command: str) -> bool:
        """Check if a command exists in system PATH"""
        return shutil.which(command) is not None
    
    def scan_pip_packages(self) -> Dict:
        """Scan Python pip packages"""
        print(f"{Colors.CYAN}[→] Scanning Python (pip) packages...{Colors.END}")
        packages = {'global': [], 'version': None}
        
        if not self.check_command_exists('pip'):
            print(f"{Colors.YELLOW}[!] pip not found{Colors.END}")
            return packages
        
        success, output = self.run_command(['pip', 'list', '--format=json'])
        if success and output:
            try:
                pkg_list = json.loads(output)
                packages['global'] = pkg_list
                print(f"{Colors.GREEN}[✓] Found {len(pkg_list)} pip packages{Colors.END}")
            except json.JSONDecodeError:
                pass
        
        return packages
    
    def scan_conda_packages(self) -> Dict:
        """Scan Conda packages"""
        print(f"{Colors.CYAN}[→] Scanning Conda packages...{Colors.END}")
        packages = {'environments': {}}
        
        if not self.check_command_exists('conda'):
            print(f"{Colors.YELLOW}[!] conda not found{Colors.END}")
            return packages
        
        success, output = self.run_command(['conda', 'list', '--json'])
        if success and output:
            try:
                pkg_list = json.loads(output)
                packages['environments']['base'] = pkg_list
                print(f"{Colors.GREEN}[✓] Found {len(pkg_list)} conda packages{Colors.END}")
            except json.JSONDecodeError:
                pass
        
        return packages
    
    def scan_npm_packages(self) -> Dict:
        """Scan Node.js npm packages - global and local projects"""
        print(f"{Colors.CYAN}[→] Scanning npm packages...{Colors.END}")
        packages = {'global': [], 'local_projects': [], 'version': None}
        
        # Scan global packages
        if self.check_command_exists('npm'):
            success, output = self.run_command(['npm', 'list', '-g', '--json', '--depth=0'])
            if success and output:
                try:
                    data = json.loads(output)
                    if 'dependencies' in data:
                        packages['global'] = [
                            {'name': k, 'version': v.get('version', 'unknown')}
                            for k, v in data['dependencies'].items()
                        ]
                except json.JSONDecodeError:
                    pass
        
        # Scan for local node_modules across the system
        print(f"{Colors.CYAN}[→] Scanning for local npm projects...{Colors.END}")
        home_dir = Path.home()
        search_paths = [
            home_dir / "Documents",
            home_dir / "Desktop",
            home_dir / "Projects",
            home_dir,
        ]
        
        # Add common development directories
        if platform.system() != "Windows":
            search_paths.extend([
                Path("/var/www"),
                Path("/opt"),
                home_dir / "dev",
                home_dir / "workspace"
            ])
        
        found_packages = set()
        for search_path in search_paths:
            if search_path.exists():
                try:
                    for package_json in search_path.rglob("package.json"):
                        # Skip node_modules directories
                        if "node_modules" in str(package_json):
                            continue
                        
                        try:
                            with open(package_json, 'r', encoding='utf-8') as f:
                                data = json.load(f)
                                
                                # Get dependencies
                                deps = []
                                for dep_type in ['dependencies', 'devDependencies', 'peerDependencies']:
                                    if dep_type in data:
                                        for name, version in data[dep_type].items():
                                            found_packages.add(f"{name}@{version}")
                                            deps.append({'name': name, 'version': version})
                                
                                if deps:
                                    packages['local_projects'].append({
                                        'project': data.get('name', 'unknown'),
                                        'path': str(package_json.parent),
                                        'dependencies': deps
                                    })
                        except (json.JSONDecodeError, PermissionError):
                            continue
                except (PermissionError, OSError):
                    continue
        
        total_local = len(found_packages)
        print(f"{Colors.GREEN}[✓] Found {len(packages['global'])} global npm packages{Colors.END}")
        print(f"{Colors.GREEN}[✓] Found {total_local} unique local npm packages across {len(packages['local_projects'])} projects{Colors.END}")
        
        return packages
    
    def scan_gem_packages(self) -> Dict:
        """Scan Ruby gem packages"""
        print(f"{Colors.CYAN}[→] Scanning Ruby gem packages...{Colors.END}")
        packages = {'global': []}
        
        if not self.check_command_exists('gem'):
            print(f"{Colors.YELLOW}[!] gem not found{Colors.END}")
            return packages
        
        success, output = self.run_command(['gem', 'list'])
        if success and output:
            for line in output.strip().split('\n'):
                if line and '(' in line:
                    parts = line.split('(')
                    name = parts[0].strip()
                    version = parts[1].rstrip(')').strip()
                    packages['global'].append({'name': name, 'version': version})
            print(f"{Colors.GREEN}[✓] Found {len(packages['global'])} gem packages{Colors.END}")
        
        return packages
    
    def scan_cargo_packages(self) -> Dict:
        """Scan Rust cargo packages"""
        print(f"{Colors.CYAN}[→] Scanning Rust cargo packages...{Colors.END}")
        packages = {'global': []}
        
        if not self.check_command_exists('cargo'):
            print(f"{Colors.YELLOW}[!] cargo not found{Colors.END}")
            return packages
        
        success, output = self.run_command(['cargo', 'install', '--list'])
        if success and output:
            for line in output.strip().split('\n'):
                if line and not line.startswith(' '):
                    parts = line.split()
                    if len(parts) >= 2:
                        name = parts[0]
                        version = parts[1].strip('v:')
                        packages['global'].append({'name': name, 'version': version})
            print(f"{Colors.GREEN}[✓] Found {len(packages['global'])} cargo packages{Colors.END}")
        
        return packages
    
    def scan_composer_packages(self) -> Dict:
        """Scan PHP composer packages"""
        print(f"{Colors.CYAN}[→] Scanning PHP composer packages...{Colors.END}")
        packages = {'global': []}
        
        if not self.check_command_exists('composer'):
            print(f"{Colors.YELLOW}[!] composer not found{Colors.END}")
            return packages
        
        success, output = self.run_command(['composer', 'global', 'show', '--format=json'])
        if success and output:
            try:
                data = json.loads(output)
                if 'installed' in data:
                    packages['global'] = data['installed']
                    print(f"{Colors.GREEN}[✓] Found {len(packages['global'])} composer packages{Colors.END}")
            except json.JSONDecodeError:
                pass
        
        return packages
    
    def scan_all_packages(self):
        """Scan all package managers"""
        start_time = datetime.now()
        print(f"\n{Colors.BOLD}{Colors.BLUE}Starting comprehensive package scan...{Colors.END}\n")
        
        self.packages = {
            'python_pip': self.scan_pip_packages(),
            'python_conda': self.scan_conda_packages(),
            'nodejs_npm': self.scan_npm_packages(),
            'ruby_gem': self.scan_gem_packages(),
            'rust_cargo': self.scan_cargo_packages(),
            'php_composer': self.scan_composer_packages(),
        }
        
        # Calculate statistics
        for lang, data in self.packages.items():
            if 'global' in data:
                count = len(data['global'])
            elif 'environments' in data:
                count = sum(len(env) for env in data['environments'].values())
            else:
                count = 0
            
            self.stats['by_language'][lang] = count
            self.stats['total_packages'] += count
        
        self.stats['scan_time'] = (datetime.now() - start_time).total_seconds()
        
        print(f"\n{Colors.GREEN}{Colors.BOLD}[✓] Scan complete!{Colors.END}")
        print(f"{Colors.CYAN}Total packages found: {self.stats['total_packages']}{Colors.END}")
        print(f"{Colors.CYAN}Time taken: {self.stats['scan_time']:.2f} seconds{Colors.END}\n")
    
    def list_all_packages(self):
        """Display all packages"""
        if not self.packages:
            self.scan_all_packages()
        
        self.clear_screen()
        print(f"\n{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}ALL INSTALLED PACKAGES{Colors.END}")
        print(f"{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}\n")
        
        for lang, data in self.packages.items():
            count = self.stats['by_language'].get(lang, 0)
            print(f"\n{Colors.BOLD}{Colors.GREEN}[{lang.upper()}] - {count} packages{Colors.END}")
            
            if 'global' in data and data['global']:
                for pkg in data['global'][:10]:  # Show first 10
                    name = pkg.get('name', 'unknown')
                    version = pkg.get('version', 'unknown')
                    print(f"  • {name} ({version})")
                
                if len(data['global']) > 10:
                    print(f"  {Colors.YELLOW}... and {len(data['global']) - 10} more{Colors.END}")
        
        input(f"\n{Colors.CYAN}Press Enter to continue...{Colors.END}")
    
    def list_specific_language(self):
        """Display packages for specific language"""
        if not self.packages:
            self.scan_all_packages()
        
        self.clear_screen()
        print(f"\n{Colors.BOLD}{Colors.CYAN}Select Language:{Colors.END}\n")
        
        languages = list(self.packages.keys())
        for idx, lang in enumerate(languages, 1):
            count = self.stats['by_language'].get(lang, 0)
            print(f"{Colors.GREEN}{idx}.{Colors.END} {lang} ({count} packages)")
        
        print(f"{Colors.GREEN}0.{Colors.END} Back to main menu")
        
        choice = input(f"\n{Colors.CYAN}Enter choice: {Colors.END}")
        
        try:
            choice = int(choice)
            if choice == 0:
                return
            if 1 <= choice <= len(languages):
                lang = languages[choice - 1]
                self.clear_screen()
                print(f"\n{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}")
                print(f"{Colors.BOLD}{Colors.CYAN}{lang.upper()} PACKAGES{Colors.END}")
                print(f"{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}\n")
                
                data = self.packages[lang]
                if 'global' in data and data['global']:
                    for pkg in data['global']:
                        name = pkg.get('name', 'unknown')
                        version = pkg.get('version', 'unknown')
                        print(f"  • {name} ({version})")
                else:
                    print(f"{Colors.YELLOW}No packages found{Colors.END}")
                
                input(f"\n{Colors.CYAN}Press Enter to continue...{Colors.END}")
        except ValueError:
            pass
    
    def export_all_packages(self):
        """Export all packages to files"""
        if not self.packages:
            self.scan_all_packages()
        
        # Create backup directory
        self.backup_dir.mkdir(parents=True, exist_ok=True)
        
        print(f"\n{Colors.BOLD}{Colors.BLUE}Exporting packages...{Colors.END}\n")
        
        # Export pip packages
        if self.packages['python_pip']['global']:
            pip_file = self.backup_dir / "requirements.txt"
            with open(pip_file, 'w') as f:
                for pkg in self.packages['python_pip']['global']:
                    f.write(f"{pkg['name']}=={pkg['version']}\n")
            print(f"{Colors.GREEN}[✓] Exported pip packages to {pip_file}{Colors.END}")
        
        # Export npm packages
        if self.packages['nodejs_npm']['global']:
            npm_file = self.backup_dir / "npm_packages.txt"
            with open(npm_file, 'w') as f:
                for pkg in self.packages['nodejs_npm']['global']:
                    f.write(f"{pkg['name']}@{pkg['version']}\n")
            print(f"{Colors.GREEN}[✓] Exported npm packages to {npm_file}{Colors.END}")
        
        # Export gem packages
        if self.packages['ruby_gem']['global']:
            gem_file = self.backup_dir / "Gemfile"
            with open(gem_file, 'w') as f:
                f.write("source 'https://rubygems.org'\n\n")
                for pkg in self.packages['ruby_gem']['global']:
                    f.write(f"gem '{pkg['name']}', '{pkg['version']}'\n")
            print(f"{Colors.GREEN}[✓] Exported gem packages to {gem_file}{Colors.END}")
        
        # Export cargo packages
        if self.packages['rust_cargo']['global']:
            cargo_file = self.backup_dir / "cargo_packages.txt"
            with open(cargo_file, 'w') as f:
                for pkg in self.packages['rust_cargo']['global']:
                    f.write(f"{pkg['name']} {pkg['version']}\n")
            print(f"{Colors.GREEN}[✓] Exported cargo packages to {cargo_file}{Colors.END}")
        
        # Export JSON manifest
        manifest_file = self.backup_dir / "manifest.json"
        manifest = {
            'timestamp': self.timestamp,
            'platform': platform.platform(),
            'python_version': platform.python_version(),
            'stats': self.stats,
            'packages': self.packages
        }
        with open(manifest_file, 'w') as f:
            json.dump(manifest, f, indent=2)
        print(f"{Colors.GREEN}[✓] Exported manifest to {manifest_file}{Colors.END}")
        
        # Create installation scripts
        self.create_install_scripts()
        
        # Create README
        readme_file = self.backup_dir / "README.md"
        with open(readme_file, 'w') as f:
            f.write(f"# Package Backup - {self.timestamp}\n\n")
            f.write(f"**Platform:** {platform.platform()}\n")
            f.write(f"**Total Packages:** {self.stats['total_packages']}\n\n")
            f.write("## Packages by Language\n\n")
            for lang, count in self.stats['by_language'].items():
                f.write(f"- **{lang}**: {count} packages\n")
            f.write("\n## Installation\n\n")
            f.write("Run the appropriate installation script for your needs:\n\n")
            f.write("- `install_all.sh` (Linux/Mac)\n")
            f.write("- `install_all.bat` (Windows)\n")
        print(f"{Colors.GREEN}[✓] Created README.md{Colors.END}")
        
        print(f"\n{Colors.BOLD}{Colors.GREEN}✓ All packages exported to: {self.backup_dir}{Colors.END}\n")
        input(f"{Colors.CYAN}Press Enter to continue...{Colors.END}")
    
    def create_install_scripts(self):
        """Create installation scripts for all platforms"""
        # Linux/Mac script
        bash_script = self.backup_dir / "install_all.sh"
        with open(bash_script, 'w') as f:
            f.write("#!/bin/bash\n")
            f.write("# Auto-generated installation script\n")
            f.write("# Generated by Blaxk Package Scrapper\n\n")
            f.write("echo 'Starting package installation...'\n\n")
            
            if self.packages['python_pip']['global']:
                f.write("# Install Python packages\n")
                f.write("if command -v pip &> /dev/null; then\n")
                f.write("    echo 'Installing pip packages...'\n")
                f.write("    pip install -r requirements.txt\n")
                f.write("fi\n\n")
            
            if self.packages['nodejs_npm']['global']:
                f.write("# Install npm packages\n")
                f.write("if command -v npm &> /dev/null; then\n")
                f.write("    echo 'Installing npm packages...'\n")
                f.write("    while read pkg; do npm install -g $pkg; done < npm_packages.txt\n")
                f.write("fi\n\n")
            
            if self.packages['ruby_gem']['global']:
                f.write("# Install Ruby gems\n")
                f.write("if command -v bundle &> /dev/null; then\n")
                f.write("    echo 'Installing gem packages...'\n")
                f.write("    bundle install\n")
                f.write("fi\n\n")
            
            f.write("echo 'Installation complete!'\n")
        
        bash_script.chmod(0o755)
        print(f"{Colors.GREEN}[✓] Created install_all.sh{Colors.END}")
        
        # Windows script
        bat_script = self.backup_dir / "install_all.bat"
        with open(bat_script, 'w') as f:
            f.write("@echo off\n")
            f.write("REM Auto-generated installation script\n")
            f.write("REM Generated by Blaxk Package Scrapper\n\n")
            f.write("echo Starting package installation...\n\n")
            
            if self.packages['python_pip']['global']:
                f.write("REM Install Python packages\n")
                f.write("where pip >nul 2>nul\n")
                f.write("if %ERRORLEVEL% EQU 0 (\n")
                f.write("    echo Installing pip packages...\n")
                f.write("    pip install -r requirements.txt\n")
                f.write(")\n\n")
            
            if self.packages['nodejs_npm']['global']:
                f.write("REM Install npm packages\n")
                f.write("where npm >nul 2>nul\n")
                f.write("if %ERRORLEVEL% EQU 0 (\n")
                f.write("    echo Installing npm packages...\n")
                f.write("    for /f \"tokens=*\" %%i in (npm_packages.txt) do npm install -g %%i\n")
                f.write(")\n\n")
            
            f.write("echo Installation complete!\n")
            f.write("pause\n")
        
        print(f"{Colors.GREEN}[✓] Created install_all.bat{Colors.END}")
    
    def view_statistics(self):
        """Display package statistics"""
        if not self.packages:
            self.scan_all_packages()
        
        self.clear_screen()
        print(f"\n{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}")
        print(f"{Colors.BOLD}{Colors.CYAN}PACKAGE STATISTICS{Colors.END}")
        print(f"{Colors.BOLD}{Colors.BLUE}═══════════════════════════════════════════════════════════{Colors.END}\n")
        
        print(f"{Colors.BOLD}Platform:{Colors.END} {platform.platform()}")
        print(f"{Colors.BOLD}Python Version:{Colors.END} {platform.python_version()}")
        print(f"{Colors.BOLD}Scan Time:{Colors.END} {self.stats['scan_time']:.2f} seconds")
        print(f"\n{Colors.BOLD}Total Packages:{Colors.END} {Colors.GREEN}{self.stats['total_packages']}{Colors.END}\n")
        
        print(f"{Colors.BOLD}Breakdown by Language:{Colors.END}\n")
        for lang, count in self.stats['by_language'].items():
            bar_length = int(count / max(self.stats['by_language'].values(), default=1) * 30)
            bar = '█' * bar_length
            print(f"  {lang:20} {bar} {Colors.GREEN}{count}{Colors.END}")
        
        input(f"\n{Colors.CYAN}Press Enter to continue...{Colors.END}")
    
    def compare_backups(self):
        """Compare current system with previous backup"""
        print(f"\n{Colors.YELLOW}Feature coming soon: Backup comparison{Colors.END}")
        input(f"{Colors.CYAN}Press Enter to continue...{Colors.END}")
    
    def check_updates(self):
        """Check for package updates"""
        print(f"\n{Colors.YELLOW}Feature coming soon: Update checker{Colors.END}")
        input(f"{Colors.CYAN}Press Enter to continue...{Colors.END}")
    
    def settings(self):
        """Application settings"""
        print(f"\n{Colors.YELLOW}Feature coming soon: Settings configuration{Colors.END}")
        input(f"{Colors.CYAN}Press Enter to continue...{Colors.END}")
    
    def restore_backup(self):
        """Restore packages from backup"""
        print(f"\n{Colors.YELLOW}Feature coming soon: Restore from backup{Colors.END}")
        input(f"{Colors.CYAN}Press Enter to continue...{Colors.END}")
    
    def visit_github(self):
        """Open GitHub profile in browser"""
        github_url = "https://github.com/black999-ng"
        print(f"\n{Colors.CYAN}Opening GitHub profile: {github_url}{Colors.END}")
        webbrowser.open(github_url)
        input(f"{Colors.GREEN}Profile opened in browser. Press Enter to continue...{Colors.END}")
    
    def run(self):
        """Main application loop"""
        while True:
            self.clear_screen()
            self.print_banner()
            self.print_menu()
            
            choice = input(f"{Colors.CYAN}Enter your choice: {Colors.END}")
            
            if choice == '1':
                self.list_all_packages()
            elif choice == '2':
                self.list_specific_language()
            elif choice == '3':
                self.export_all_packages()
            elif choice == '4':
                self.visit_github()
            elif choice == '5':
                self.compare_backups()
            elif choice == '6':
                self.check_updates()
            elif choice == '7':
                self.view_statistics()
            elif choice == '8':
                self.settings()
            elif choice == '9':
                self.restore_backup()
            elif choice == '0':
                self.clear_screen()
                print(f"\n{Colors.BOLD}{Colors.GREEN}Thank you for using Blaxk Package Scrapper!{Colors.END}")
                print(f"{Colors.CYAN}GitHub: https://github.com/black999-ng{Colors.END}\n")
                sys.exit(0)
            else:
                print(f"{Colors.RED}Invalid choice. Please try again.{Colors.END}")
                input(f"{Colors.CYAN}Press Enter to continue...{Colors.END}")

if __name__ == "__main__":
    try:
        scrapper = PackageScrapper()
        scrapper.run()
    except KeyboardInterrupt:
        print(f"\n\n{Colors.YELLOW}Operation cancelled by user.{Colors.END}")
        sys.exit(0)
    except Exception as e:
        print(f"\n{Colors.RED}Error: {str(e)}{Colors.END}")
        sys.exit(1)