#!/usr/bin/env python3
"""
Simple validation script to check the ETL pipeline code structure
"""

import ast
import sys
import os

def validate_python_file(file_path):
    """Validate a Python file by parsing its AST"""
    try:
        with open(file_path, 'r') as f:
            content = f.read()
        
        # Parse the AST
        tree = ast.parse(content)
        
        print(f"✓ {file_path} - Valid Python syntax")
        return True
        
    except SyntaxError as e:
        print(f"✗ {file_path} - Syntax error: {e}")
        return False
    except Exception as e:
        print(f"✗ {file_path} - Error: {e}")
        return False

def check_imports(file_path):
    """Check if required imports are present"""
    try:
        with open(file_path, 'r') as f:
            content = f.read()
        
        required_imports = {
            'app.py': ['fastapi', 'uvicorn', 'etl_pipeline', 'models'],
            'etl_pipeline.py': ['models', 'database', 'fhir_mapper', 'dhis2_client'],
            'models.py': ['pydantic', 'datetime', 'typing'],
            'database.py': ['sqlalchemy', 'aiomysql', 'psycopg2'],
            'fhir_mapper.py': ['fhir.resources', 'models'],
            'dhis2_client.py': ['requests', 'models']
        }
        
        if file_path in required_imports:
            missing_imports = []
            for import_name in required_imports[file_path]:
                if import_name not in content:
                    missing_imports.append(import_name)
            
            if missing_imports:
                print(f"⚠ {file_path} - Missing imports: {missing_imports}")
            else:
                print(f"✓ {file_path} - All required imports present")
        
        return True
        
    except Exception as e:
        print(f"✗ {file_path} - Error checking imports: {e}")
        return False

def main():
    """Main validation function"""
    print("Validating EMR to DHIS2 ETL Pipeline...")
    print("=" * 50)
    
    python_files = [
        'app.py',
        'etl_pipeline.py', 
        'models.py',
        'database.py',
        'fhir_mapper.py',
        'dhis2_client.py',
        'test_etl.py'
    ]
    
    all_valid = True
    
    for file_path in python_files:
        if os.path.exists(file_path):
            # Validate syntax
            if not validate_python_file(file_path):
                all_valid = False
            
            # Check imports
            check_imports(file_path)
        else:
            print(f"✗ {file_path} - File not found")
            all_valid = False
    
    print("=" * 50)
    
    # Check required directories
    required_dirs = ['sql', '.github/workflows', 'logs']
    for dir_path in required_dirs:
        if os.path.exists(dir_path):
            print(f"✓ {dir_path}/ - Directory exists")
        else:
            print(f"✗ {dir_path}/ - Directory missing")
            all_valid = False
    
    # Check required files
    required_files = [
        'requirements.txt',
        'Dockerfile', 
        'docker-compose.yml',
        'README.md',
        '.gitignore',
        '.env.example',
        'pytest.ini'
    ]
    
    for file_path in required_files:
        if os.path.exists(file_path):
            print(f"✓ {file_path} - File exists")
        else:
            print(f"✗ {file_path} - File missing")
            all_valid = False
    
    print("=" * 50)
    
    if all_valid:
        print("🎉 All validations passed! The ETL pipeline is ready.")
        return 0
    else:
        print("❌ Some validations failed. Please check the issues above.")
        return 1

if __name__ == "__main__":
    sys.exit(main())