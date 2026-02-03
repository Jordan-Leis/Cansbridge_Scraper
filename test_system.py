"""
Test script to verify the installation and basic functionality.
"""
import sys
import os

def test_imports():
    """Test that all required packages can be imported."""
    print("Testing imports...")
    
    try:
        import flask
        print("✓ Flask imported")
    except ImportError as e:
        print(f"✗ Flask import failed: {e}")
        return False
    
    try:
        from google import genai
        print("✓ Google Genai imported")
    except ImportError as e:
        print(f"✗ Google Generative AI import failed: {e}")
        return False
    
    try:
        import pandas as pd
        print("✓ Pandas imported")
    except ImportError as e:
        print(f"✗ Pandas import failed: {e}")
        return False
    
    try:
        from dotenv import load_dotenv
        print("✓ python-dotenv imported")
    except ImportError as e:
        print(f"✗ python-dotenv import failed: {e}")
        return False
    
    return True


def test_modules():
    """Test that our custom modules can be imported."""
    print("\nTesting custom modules...")
    
    try:
        from data_processor import DataProcessor
        print("✓ DataProcessor imported")
    except ImportError as e:
        print(f"✗ DataProcessor import failed: {e}")
        return False
    
    try:
        from heuristic_filter import HeuristicFilter
        print("✓ HeuristicFilter imported")
    except ImportError as e:
        print(f"✗ HeuristicFilter import failed: {e}")
        return False
    
    try:
        from llm_classifier import LLMClassifier
        print("✓ LLMClassifier imported")
    except ImportError as e:
        print(f"✗ LLMClassifier import failed: {e}")
        return False
    
    try:
        from email_generator import EmailGenerator
        print("✓ EmailGenerator imported")
    except ImportError as e:
        print(f"✗ EmailGenerator import failed: {e}")
        return False

    try:
        from company_intelligence import CompanyIntelligence
        print("✓ CompanyIntelligence imported")
    except ImportError as e:
        print(f"✗ CompanyIntelligence import failed: {e}")
        return False
    
    return True


def test_csv_files():
    """Check if CSV files exist."""
    print("\nChecking for CSV files...")
    
    csv_files = [
        'Alumni Directory 2fb59c5fc4d081fab2a3c7ba25acf7ca_all.csv',
        'Alumni Directory 2fb59c5fc4d081fab2a3c7ba25acf7ca.csv'
    ]
    
    found = False
    for csv_file in csv_files:
        if os.path.exists(csv_file):
            print(f"✓ Found: {csv_file}")
            found = True
        else:
            print(f"✗ Not found: {csv_file}")
    
    return found


def test_data_processor():
    """Test basic data processing functionality."""
    print("\nTesting data processor...")
    
    try:
        from data_processor import DataProcessor
        
        csv_files = [
            'Alumni Directory 2fb59c5fc4d081fab2a3c7ba25acf7ca_all.csv',
            'Alumni Directory 2fb59c5fc4d081fab2a3c7ba25acf7ca.csv'
        ]
        
        # Filter to existing files
        existing_files = [f for f in csv_files if os.path.exists(f)]
        
        if not existing_files:
            print("⚠ No CSV files found to test")
            return True
        
        processor = DataProcessor(existing_files)
        data = processor.load_and_deduplicate()
        stats = processor.get_stats()
        
        print(f"✓ Loaded {stats['total_records']} records")
        print(f"  - With email: {stats['with_email']}")
        print(f"  - With LinkedIn: {stats['with_linkedin']}")
        print(f"  - With current position: {stats['with_current_position']}")
        
        return True
        
    except Exception as e:
        print(f"✗ Data processor test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_heuristic_filter():
    """Test heuristic filtering."""
    print("\nTesting heuristic filter...")
    
    try:
        from heuristic_filter import HeuristicFilter
        
        filter = HeuristicFilter(target_field="SWE", min_score=0.3)
        
        # Test with sample data
        sample_alumni = [
            {
                'Name': 'Test Person',
                'Current Position': 'Software Engineer',
                'Current Company': 'Google',
                'Past Jobs (Position @ Company)': '',
                'Degree(s)': 'Computer Science'
            }
        ]
        
        filtered = filter.filter_alumni(sample_alumni)
        
        if len(filtered) > 0:
            print(f"✓ Filtered {len(filtered)} alumni")
            print(f"  - Score: {filtered[0].get('heuristic_score', 0):.2f}")
        else:
            print("⚠ No alumni passed filter (might be too strict)")



        
        # Test available fields
        fields = filter.get_available_fields()
        print(f"✓ Available fields: {', '.join(fields)}")
        
        return True
        
    except Exception as e:
        print(f"✗ Heuristic filter test failed: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("Cansbridge Alumni Outreach Tool - System Test")
    print("=" * 60)
    
    all_passed = True
    
    # Run tests
    all_passed &= test_imports()
    all_passed &= test_modules()
    all_passed &= test_csv_files()
    all_passed &= test_data_processor()
    all_passed &= test_heuristic_filter()
    
    # Summary
    print("\n" + "=" * 60)
    if all_passed:
        print("✅ All tests passed!")
        print("\nYou're ready to run the app:")
        print("  ./start.sh")
        print("  OR")
        print("  source venv/bin/activate && python app.py")
    else:
        print("❌ Some tests failed.")
        print("\nPlease check the errors above and:")
        print("  1. Make sure you're in the virtual environment")
        print("  2. Install dependencies: pip install -r requirements.txt")
    print("=" * 60)
    
    return 0 if all_passed else 1


if __name__ == '__main__':
    sys.exit(main())
