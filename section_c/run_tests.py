"""
Section C Quick Test Runner
Automated script to run all Section C tests and verify results
"""

import subprocess
import sys
import time
import os
from pathlib import Path

def print_header(text):
    """Print formatted header"""
    print("\n" + "="*80)
    print(f"  {text}")
    print("="*80 + "\n")

def print_success(text):
    """Print success message"""
    print(f"✅ {text}")

def print_error(text):
    """Print error message"""
    print(f"❌ {text}")

def print_info(text):
    """Print info message"""
    print(f"ℹ️  {text}")

def check_backend_running():
    """Check if backend server is running"""
    import requests
    try:
        response = requests.get("http://localhost:5000/api/admin/dashboard", timeout=2)
        return response.status_code == 200
    except:
        return False

def run_command(command, description):
    """Run shell command and return success status"""
    print_info(f"Running: {description}")
    print(f"Command: {command}\n")
    
    result = subprocess.run(
        command,
        shell=True,
        capture_output=False,
        text=True
    )
    
    return result.returncode == 0

def main():
    """Main test runner"""
    print_header("SECTION C - INTEGRATION & TESTING")
    print("Automated Test Suite Runner")
    print("Test Case 13: End-to-End Journey (8 marks)")
    print("Test Case 14: Edge Case Handling (7 marks)")
    
    # Get project root
    script_dir = Path(__file__).parent
    project_root = script_dir.parent
    
    print_info(f"Project root: {project_root}")
    
    # Check if backend is running
    print_header("1. Backend Server Check")
    
    if check_backend_running():
        print_success("Backend server is running on http://localhost:5000")
    else:
        print_error("Backend server is NOT running!")
        print_info("Start backend with: python section_b/backend/app.py")
        print_info("Or continue anyway for standalone tests (y/n)?")
        
        choice = input().strip().lower()
        if choice != 'y':
            print("Exiting...")
            return
    
    # Install dependencies
    print_header("2. Dependency Check")
    
    print_info("Checking pytest...")
    try:
        import pytest
        print_success(f"pytest version: {pytest.__version__}")
    except ImportError:
        print_error("pytest not installed!")
        print_info("Installing pytest...")
        run_command(
            "pip install pytest pytest-asyncio",
            "Installing test dependencies"
        )
    
    # Test standalone components
    print_header("3. Standalone Component Tests")
    
    tests = [
        ("edge_case_manager.py", "Edge Case Manager"),
        ("health_monitor.py", "Health Monitor"),
        ("auto_recovery.py", "Auto Recovery System")
    ]
    
    standalone_results = []
    
    for script, name in tests:
        if "edge_case" in script:
            script_path = script_dir / "edge_case_handlers" / script
        elif "health" in script:
            script_path = script_dir / "monitoring" / script
        else:
            script_path = script_dir / "recovery" / script
        
        if script_path.exists():
            success = run_command(
                f"python {script_path}",
                f"Testing {name}"
            )
            standalone_results.append((name, success))
        else:
            print_error(f"Script not found: {script_path}")
            standalone_results.append((name, False))
    
    # Run Test Case 13
    print_header("4. Test Case 13: End-to-End Journey")
    
    test13_path = script_dir / "integration_tests" / "test_end_to_end_journey.py"
    
    if test13_path.exists():
        test13_success = run_command(
            f"pytest {test13_path} -v -s --tb=short",
            "Test Case 13 - Full Integration Test"
        )
    else:
        print_error(f"Test file not found: {test13_path}")
        test13_success = False
    
    # Run Test Case 14
    print_header("5. Test Case 14: Edge Case Handling")
    
    test14_path = script_dir / "integration_tests" / "test_edge_cases.py"
    
    if test14_path.exists():
        test14_success = run_command(
            f"pytest {test14_path} -v -s --tb=short",
            "Test Case 14 - Edge Case Tests"
        )
    else:
        print_error(f"Test file not found: {test14_path}")
        test14_success = False
    
    # Summary
    print_header("TEST RESULTS SUMMARY")
    
    print("\nStandalone Component Tests:")
    for name, success in standalone_results:
        if success:
            print_success(f"{name}: PASSED")
        else:
            print_error(f"{name}: FAILED")
    
    print("\nIntegration Tests:")
    if test13_success:
        print_success("Test Case 13 (End-to-End Journey): PASSED [8/8 marks]")
    else:
        print_error("Test Case 13 (End-to-End Journey): FAILED")
    
    if test14_success:
        print_success("Test Case 14 (Edge Case Handling): PASSED [7/7 marks]")
    else:
        print_error("Test Case 14 (Edge Case Handling): FAILED")
    
    # Overall result
    all_passed = (
        all(success for _, success in standalone_results) and
        test13_success and
        test14_success
    )
    
    print("\n" + "="*80)
    if all_passed:
        print("🎉 ALL TESTS PASSED! SECTION C: 15/15 MARKS 🎉")
        print("="*80)
        print("\n✨ System is production-ready and bulletproof!")
        print("✨ Ready for competition submission!")
    else:
        print("⚠️  SOME TESTS FAILED")
        print("="*80)
        print("\nPlease review the errors above and:")
        print("1. Ensure backend server is running")
        print("2. Check database is initialized")
        print("3. Verify all dependencies installed")
        print("4. Review test output for specific errors")
    
    print("\n" + "="*80)
    print("Test run complete!")
    print("="*80)

if __name__ == "__main__":
    main()
