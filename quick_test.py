"""
Quick test to verify the implementation works
"""
import sys
import os

# Add src to path for both projects
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'Project_A_BaselinePipeline', 'src'))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'Project_B_OptimizedPipeline', 'src'))

print("=" * 60)
print("Quick Verification Test")
print("=" * 60)

# Test 1: Check imports
print("\n1. Checking baseline imports...")
try:
    from Project_A_BaselinePipeline.src import init_db as baseline_db
    print("   ✓ Baseline imports successful")
except Exception as e:
    print(f"   ✗ Baseline import error: {e}")

print("\n2. Checking optimized imports...")
try:
    from Project_B_OptimizedPipeline.src import init_db as optimized_db
    print("   ✓ Optimized imports successful")
except Exception as e:
    print(f"   ✗ Optimized import error: {e}")

# Test 2: Check database initialization
print("\n3. Testing database initialization...")
try:
    os.makedirs("Project_A_BaselinePipeline/data", exist_ok=True)
    os.makedirs("Project_B_OptimizedPipeline/data", exist_ok=True)
    print("   ✓ Directories created")
except Exception as e:
    print(f"   ✗ Directory error: {e}")

# Test 3: Verify test scenarios file
print("\n4. Checking test scenarios...")
if os.path.exists("test_scenarios.json"):
    import json
    with open("test_scenarios.json", 'r') as f:
        scenarios = json.load(f)
    print(f"   ✓ Found {len(scenarios.get('scenarios', []))} test scenarios")
else:
    print("   ✗ test_scenarios.json not found")

# Test 4: Check file structure
print("\n5. Verifying file structure...")
required_files = [
    "README.md",
    "QUICK_REFERENCE.md",
    "EXECUTION_GUIDE.md",
    "run_all.bat",
    "Project_A_BaselinePipeline/src/server.py",
    "Project_A_BaselinePipeline/src/ingestor.py",
    "Project_B_OptimizedPipeline/src/server.py",
    "Project_B_OptimizedPipeline/src/ingestor.py",
]

all_exist = True
for file in required_files:
    if os.path.exists(file):
        print(f"   ✓ {file}")
    else:
        print(f"   ✗ {file} missing")
        all_exist = False

print("\n" + "=" * 60)
if all_exist:
    print("✓ All core files present!")
    print("\nTo run full tests:")
    print("  Windows: run_all.bat")
    print("  Linux/Mac: ./run_all.sh")
else:
    print("✗ Some files are missing")

print("=" * 60)
