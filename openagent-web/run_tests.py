"""Quick test runner script for SmartAgent."""

import subprocess
import sys
import os


def run_command(cmd, description):
    """Run a command and print results."""
    print(f"\n{'='*60}")
    print(f"🧪 {description}")
    print(f"{'='*60}\n")
    
    result = subprocess.run(cmd, shell=True)
    return result.returncode == 0


def main():
    """Run different test suites."""
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    print("🚀 SmartAgent Test Runner")
    print("=" * 60)
    
    # Check if pytest is installed
    result = subprocess.run("pytest --version", shell=True, capture_output=True)
    if result.returncode != 0:
        print("❌ pytest not installed. Installing...")
        subprocess.run("pip install pytest pytest-asyncio", shell=True)
    
    # Menu
    print("\nSelect test suite to run:")
    print("1. Quick tests (unit + config only)")
    print("2. Basic tests (no slow tests)")
    print("3. SmartAgent tests only")
    print("4. OpenAgent tests only")
    print("5. Integration tests")
    print("6. All tests")
    print("7. All tests with coverage")
    print("0. Exit")
    
    choice = input("\nEnter choice (1-7): ").strip()
    
    commands = {
        "1": ("pytest tests/test_config.py -v", "Quick Unit Tests"),
        "2": ("pytest -m 'not slow' -v", "Basic Tests (Fast)"),
        "3": ("pytest tests/test_smartagent_*.py -v", "SmartAgent Tests"),
        "4": ("pytest tests/test_openagent_*.py -v", "OpenAgent Tests"),
        "5": ("pytest -m integration -v", "Integration Tests"),
        "6": ("pytest -v", "All Tests"),
        "7": ("pytest --cov=smartagent --cov-report=html --cov-report=term -v", "All Tests with Coverage"),
    }
    
    if choice == "0":
        print("👋 Goodbye!")
        return
    
    if choice in commands:
        cmd, desc = commands[choice]
        success = run_command(cmd, desc)
        
        if success:
            print("\n✅ Tests passed!")
            if choice == "7":
                print("\n📊 Coverage report generated in htmlcov/index.html")
        else:
            print("\n❌ Some tests failed!")
            sys.exit(1)
    else:
        print("❌ Invalid choice!")
        sys.exit(1)


if __name__ == "__main__":
    main()
