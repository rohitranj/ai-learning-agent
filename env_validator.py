#!/usr/bin/env python3
"""
Environment Variable Validator for AI Learning Agent
Validates required environment variables and provides security checks
"""
import os
import sys
import re
from typing import Dict, List, Optional

class EnvValidator:
    """Validates environment variables for security and completeness"""
    
    REQUIRED_VARS = {
        'OPENAI_API_KEY': r'^sk-proj-[A-Za-z0-9\-_]{20,}$',
        'AWS_ACCESS_KEY_ID': r'^[A-Z0-9]{20}$',
        'AWS_SECRET_ACCESS_KEY': r'^[A-Za-z0-9/+=]{40}$',
        'AWS_REGION': r'^[a-z0-9\-]+$'
    }
    
    OPTIONAL_VARS = {
        'OPENAI_MODEL': r'^gpt-[a-zA-Z0-9\-]+$',
        'DEBUG': r'^(true|false)$',
        'LOG_LEVEL': r'^(debug|info|warning|error)$',
        'PORT': r'^\d{4,5}$',
        'JWT_SECRET': r'^.{32,}$'  # At least 32 characters
    }
    
    SECURITY_PATTERNS = {
        'exposed_key': r'(AKIA[0-9A-Z]{16})',
        'suspicious_urls': r'(http://[^/\s]+(?:/[^\s]*)?)',
        'hardcoded_secrets': r'(password|secret|key)\s*[:=]\s*["\'][^"\']+["\']'
    }
    
    def __init__(self, env_file: str = '.env'):
        self.env_file = env_file
        self.errors: List[str] = []
        self.warnings: List[str] = []
        
    def load_env_file(self) -> Dict[str, str]:
        """Load environment variables from file"""
        env_vars = {}
        
        if not os.path.exists(self.env_file):
            self.errors.append(f"Environment file {self.env_file} not found")
            return env_vars
            
        try:
            with open(self.env_file, 'r') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line and not line.startswith('#'):
                        if '=' in line:
                            key, value = line.split('=', 1)
                            env_vars[key.strip()] = value.strip()
                        else:
                            self.warnings.append(f"Line {line_num}: Invalid format - {line}")
        except Exception as e:
            self.errors.append(f"Failed to read {self.env_file}: {str(e)}")
            
        return env_vars
    
    def validate_required_vars(self, env_vars: Dict[str, str]) -> bool:
        """Validate required environment variables"""
        is_valid = True
        
        for var_name, pattern in self.REQUIRED_VARS.items():
            if var_name not in env_vars:
                self.errors.append(f"Missing required environment variable: {var_name}")
                is_valid = False
            elif not re.match(pattern, env_vars[var_name]):
                self.errors.append(f"Invalid format for {var_name}")
                is_valid = False
        
        return is_valid
    
    def validate_optional_vars(self, env_vars: Dict[str, str]) -> None:
        """Validate optional environment variables if present"""
        for var_name, pattern in self.OPTIONAL_VARS.items():
            if var_name in env_vars and not re.match(pattern, env_vars[var_name]):
                self.warnings.append(f"Invalid format for optional variable: {var_name}")
    
    def check_security_issues(self, env_vars: Dict[str, str]) -> None:
        """Check for common security issues"""
        # Check for exposed keys in any value
        for var_name, value in env_vars.items():
            for issue_name, pattern in self.SECURITY_PATTERNS.items():
                if re.search(pattern, value, re.IGNORECASE):
                    self.warnings.append(f"Potential {issue_name} detected in {var_name}")
        
        # Check for weak JWT secrets
        if 'JWT_SECRET' in env_vars:
            jwt_secret = env_vars['JWT_SECRET']
            if len(jwt_secret) < 32:
                self.errors.append("JWT_SECRET must be at least 32 characters long")
            elif jwt_secret in ['your-jwt-secret-key-here', 'secret', 'password']:
                self.errors.append("JWT_SECRET appears to be a placeholder or weak value")
    
    def validate(self) -> bool:
        """Run complete validation"""
        print(f"🔍 Validating environment configuration from {self.env_file}...")
        
        env_vars = self.load_env_file()
        if not env_vars and self.errors:
            return False
        
        # Run all validations
        is_valid = self.validate_required_vars(env_vars)
        self.validate_optional_vars(env_vars)
        self.check_security_issues(env_vars)
        
        # Print results
        if self.errors:
            print("❌ VALIDATION ERRORS:")
            for error in self.errors:
                print(f"  • {error}")
        
        if self.warnings:
            print("⚠️  WARNINGS:")
            for warning in self.warnings:
                print(f"  • {warning}")
        
        if not self.errors and not self.warnings:
            print("✅ Environment configuration is valid and secure!")
        elif not self.errors:
            print("✅ Environment configuration is valid (with warnings)")
        
        return len(self.errors) == 0

def main():
    """Main validation function"""
    validator = EnvValidator()
    
    if not validator.validate():
        print("\n❌ Environment validation failed. Please fix the errors above.")
        sys.exit(1)
    else:
        print("\n✅ Environment validation passed!")
        sys.exit(0)

if __name__ == "__main__":
    main()