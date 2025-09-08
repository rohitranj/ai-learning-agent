"""
Configuration settings for the AI Learning Notes application.
Loads environment variables and provides application settings.
Supports AWS Secrets Manager for production/development environments.
"""
import json
import os
from typing import List, Optional, Dict, Any
from pydantic import Field, validator
from pydantic_settings import BaseSettings
import boto3
from botocore.exceptions import ClientError


def load_secrets_from_aws(secret_name: str, region_name: str = "us-east-1") -> Dict[str, Any]:
    """
    Load configuration from AWS Secrets Manager.
    
    Args:
        secret_name: Name of the secret in AWS Secrets Manager
        region_name: AWS region where the secret is stored
        
    Returns:
        Dictionary of configuration values
    """
    try:
        # Create a Secrets Manager client
        session = boto3.session.Session()
        client = session.client(
            service_name='secretsmanager',
            region_name=region_name
        )
        
        # Retrieve the secret value
        response = client.get_secret_value(SecretId=secret_name)
        
        # Parse the JSON secret
        secret = json.loads(response['SecretString'])
        
        print(f"✅ Successfully loaded configuration from AWS Secrets Manager: {secret_name}")
        return secret
        
    except ClientError as e:
        error_code = e.response['Error']['Code']
        if error_code == 'DecryptionFailureException':
            print(f"❌ Failed to decrypt secret {secret_name}")
        elif error_code == 'InternalServiceErrorException':
            print(f"❌ Internal service error accessing secret {secret_name}")
        elif error_code == 'InvalidParameterException':
            print(f"❌ Invalid parameter for secret {secret_name}")
        elif error_code == 'InvalidRequestException':
            print(f"❌ Invalid request for secret {secret_name}")
        elif error_code == 'ResourceNotFoundException':
            print(f"❌ Secret {secret_name} not found")
        else:
            print(f"❌ Unexpected error accessing secret {secret_name}: {e}")
        
        # Fall back to environment variables
        print("⚠️  Falling back to environment variables...")
        return {}
        
    except Exception as e:
        print(f"❌ Failed to load secrets from AWS: {e}")
        print("⚠️  Falling back to environment variables...")
        return {}


class Settings(BaseSettings):
    """Application settings loaded from environment variables or AWS Secrets Manager."""
    
    # Environment Detection
    ENVIRONMENT: str = Field(default="local", description="Environment name (local/development/production)")
    AWS_REGION: str = Field(default="us-east-1", description="AWS region for Secrets Manager")
    
    # Database Configuration
    DATABASE_URL: str = Field(
        default="postgresql://postgres:postgres@localhost:5432/ai_learning_notes",
        description="PostgreSQL database connection URL"
    )
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = Field(..., description="OpenAI API key for AI features")
    OPENAI_MODEL: str = Field(default="gpt-4o-mini", description="OpenAI model to use")
    OPENAI_MAX_TOKENS: int = Field(default=4096, description="Maximum tokens for OpenAI responses")
    OPENAI_TEMPERATURE: float = Field(default=0.7, description="Temperature for AI responses")
    
    # JWT Configuration
    JWT_SECRET: str = Field(..., description="Secret key for JWT token generation")
    JWT_ALGORITHM: str = Field(default="HS256", description="JWT algorithm")
    JWT_EXPIRATION: int = Field(default=24, description="JWT expiration in hours")
    
    # Security Configuration
    CORS_ORIGINS: List[str] = Field(
        default=["http://localhost:3000", "https://localhost:3000"],
        description="List of allowed CORS origins"
    )
    
    # Rate Limiting Configuration
    RATE_LIMIT_REQUESTS: int = Field(default=100, description="Requests per minute per user")
    RATE_LIMIT_WINDOW: int = Field(default=60, description="Rate limit window in seconds")
    
    # Application Configuration
    DEBUG: bool = Field(default=False, description="Debug mode")
    LOG_LEVEL: str = Field(default="INFO", description="Logging level")
    PORT: int = Field(default=8000, description="Application port")
    
    # Content Filtering
    ENABLE_PII_FILTERING: bool = Field(default=True, description="Enable PII filtering")
    ENABLE_CONTENT_MODERATION: bool = Field(default=True, description="Enable content moderation")
    MAX_INPUT_LENGTH: int = Field(default=10000, description="Maximum input length")
    
    # Pagination
    DEFAULT_PAGE_SIZE: int = Field(default=20, description="Default pagination size")
    MAX_PAGE_SIZE: int = Field(default=100, description="Maximum pagination size")
    
    def __init__(self, **kwargs):
        # Load from AWS Secrets Manager based on environment
        environment = os.getenv('ENVIRONMENT', 'local')
        
        if environment in ['development', 'production']:
            print(f"🔐 Loading configuration for {environment} environment from AWS Secrets Manager...")
            # Map environment names to secret names
            secret_env_map = {
                'development': 'dev',
                'production': 'prod'
            }
            secret_env = secret_env_map.get(environment, environment)
            secret_name = f"ai-learning-agent/{secret_env}/config"
            aws_region = os.getenv('AWS_REGION', 'us-east-1')
            
            # Load secrets from AWS
            secrets = load_secrets_from_aws(secret_name, aws_region)
            
            # Override kwargs with secrets
            for key, value in secrets.items():
                if key not in kwargs:  # Don't override explicitly provided values
                    kwargs[key] = value
        else:
            print("🏠 Using local environment - loading from .env file...")
        
        super().__init__(**kwargs)
    
    @validator('CORS_ORIGINS', pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return v.split(',')
        return v
    
    @validator('LOG_LEVEL', pre=True)
    def validate_log_level(cls, v):
        valid_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if isinstance(v, str) and v.upper() not in valid_levels:
            raise ValueError(f'LOG_LEVEL must be one of: {valid_levels}')
        return v.upper() if isinstance(v, str) else v
    
    @validator('DEBUG', pre=True)
    def parse_debug(cls, v):
        if isinstance(v, str):
            return v.lower() in ('true', '1', 'yes', 'on')
        return bool(v)
    
    @validator('ENABLE_PII_FILTERING', pre=True)
    def parse_pii_filtering(cls, v):
        if isinstance(v, str):
            return v.lower() in ('true', '1', 'yes', 'on')
        return bool(v)
    
    @validator('ENABLE_CONTENT_MODERATION', pre=True)
    def parse_content_moderation(cls, v):
        if isinstance(v, str):
            return v.lower() in ('true', '1', 'yes', 'on')
        return bool(v)
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


# Global settings instance
settings = Settings()

# Print configuration summary
print(f"""
🚀 AI Learning Agent Configuration Loaded:
   Environment: {settings.ENVIRONMENT}
   Debug Mode: {settings.DEBUG}
   Log Level: {settings.LOG_LEVEL}
   Database: {'✅ Connected' if settings.DATABASE_URL else '❌ Not configured'}
   OpenAI: {'✅ Configured' if settings.OPENAI_API_KEY else '❌ Missing API key'}
   JWT: {'✅ Configured' if settings.JWT_SECRET else '❌ Missing secret'}
   CORS Origins: {len(settings.CORS_ORIGINS)} origins configured
""")