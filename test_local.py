#!/usr/bin/env python3
"""
Local test script for PDF Processor Actor
Run this before deploying to Apify to validate functionality
"""

import json
import asyncio
import os
from pathlib import Path

# Create test environment
os.environ['APIFY_LOCAL_STORAGE_DIR'] = './apify_storage'
os.environ['APIFY_TOKEN'] = 'test_token'

async def test_actor():
    """Test the actor with various inputs"""
    
    # Create test storage directory
    Path('./apify_storage').mkdir(exist_ok=True)
    
    test_cases = [
        {
            "name": "Test 1: Extract Text",
            "input": {
                "operation": "extract-text",
                "pdfUrl": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf"
            }
        },
        {
            "name": "Test 2: Merge Pages",
            "input": {
                "operation": "merge-pages",
                "pdfUrl": "https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf",
                "pageNumbers": "0,1",
                "saveToKeyValueStore": True
            }
        }
    ]
    
    for test in test_cases:
        print(f"\n{'='*50}")
        print(f"Running: {test['name']}")
        print(f"Input: {json.dumps(test['input'], indent=2)}")
        print(f"{'='*50}")
        
        # Write input to storage
        input_path = Path('./apify_storage/key_value_stores/default/INPUT.json')
        input_path.parent.mkdir(parents=True, exist_ok=True)
        input_path.write_text(json.dumps(test['input']))
        
        try:
            # Import and run main function
            from main import main
            await main()
            
            print("✅ Test passed!")
            
            # Check dataset output
            dataset_path = Path('./apify_storage/datasets/default')
            if dataset_path.exists():
                for item_file in dataset_path.glob('*.json'):
                    output = json.loads(item_file.read_text())
                    print(f"Output: {json.dumps(output, indent=2)[:500]}...")
                    
        except Exception as e:
            print(f"❌ Test failed: {e}")
    
    print(f"\n{'='*50}")
    print("All tests completed!")


if __name__ == '__main__':
    print("PDF Processor Actor - Local Test Suite")
    print("=======================================")
    asyncio.run(test_actor())
