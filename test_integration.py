#!/usr/bin/env python3
"""Quick test script to check if integration structure is valid."""

import sys
import os

# Add the custom_components directory to Python path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'custom_components'))

def test_imports():
    """Test if all integration modules can be imported."""
    try:
        # Test const import
        from vigi_alarm_server.const import DOMAIN, DEFAULT_PORT
        print(f"✓ const.py imported successfully. DOMAIN: {DOMAIN}, DEFAULT_PORT: {DEFAULT_PORT}")
        
        # Test if manifest.json can be loaded
        import json
        with open('custom_components/vigi_alarm_server/manifest.json', 'r') as f:
            manifest = json.load(f)
        print(f"✓ manifest.json loaded successfully. Domain: {manifest['domain']}")
        
        # Check if domain matches
        if manifest['domain'] == DOMAIN:
            print("✓ Domain consistency check passed")
        else:
            print(f"✗ Domain mismatch: manifest={manifest['domain']}, const={DOMAIN}")
            
        # Test config flow import (this will fail due to Home Assistant dependencies, but we can catch syntax errors)
        try:
            import ast
            with open('custom_components/vigi_alarm_server/config_flow.py', 'r') as f:
                config_flow_code = f.read()
            ast.parse(config_flow_code)
            print("✓ config_flow.py syntax check passed")
        except SyntaxError as e:
            print(f"✗ config_flow.py syntax error: {e}")
            return False
            
        # Test __init__.py syntax
        try:
            with open('custom_components/vigi_alarm_server/__init__.py', 'r') as f:
                init_code = f.read()
            ast.parse(init_code)
            print("✓ __init__.py syntax check passed")
        except SyntaxError as e:
            print(f"✗ __init__.py syntax error: {e}")
            return False
            
        # Test sensor.py syntax
        try:
            with open('custom_components/vigi_alarm_server/sensor.py', 'r') as f:
                sensor_code = f.read()
            ast.parse(sensor_code)
            print("✓ sensor.py syntax check passed")
        except SyntaxError as e:
            print(f"✗ sensor.py syntax error: {e}")
            return False
            
        print("\n✓ All basic checks passed! The integration structure appears to be correct.")
        print("\nNext steps:")
        print("1. Restart Home Assistant completely")
        print("2. Clear the Home Assistant cache (delete the .storage folder if necessary)")
        print("3. Check Home Assistant logs for any specific error messages")
        print("4. Try adding the integration again")
        
        return True
        
    except Exception as e:
        print(f"✗ Import test failed: {e}")
        return False

if __name__ == "__main__":
    test_imports()