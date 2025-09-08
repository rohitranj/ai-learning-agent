# claude.md
# Multi-Agent Claude Code Pipeline for "Learning & Notes AI Agent"
# Extended with AWS MCP server for artifact storage & AWS API calls

project: learning-notes-ai-agent

repository:
  url: git@github.com:rohitranj/ai-learning-agent.git
  main_branch: main
  workflow:
    feature_branches: true
    branch_naming: feature/{feature-name}
    validation_branches: validation/{feature-name}
    bugfix_branches: bugfix/{issue-description}
  documentation:
    update_readme: true
    commit_messages: descriptive
    no_sensitive_data: true

description: |
  Build an AI agent that helps users learn and make structured notes.
  The agent uses multiple LLMs, memory (vector DB), guardrails, and subagents
  for planning, UI design, coding, code review, and deployment.
  The final system runs on AWS with persistence and S3 integration.
  ⚠️ All infrastructure and services must be designed to stay within AWS Free Tier limits.
  User permission is required before proceeding to each development stage.

memory:
  type: opensearch-serverless
  config:
    collection: learning-notes-vectors
    index: agent_memory
    storage_limit: 1GB  # Free Tier limit

servers:
  - name: aws
    command: mcp-server-aws
    args:
      - --region=us-east-1   # change to your AWS region

artifacts:
  storage: s3://learning-notes-artifacts/
  free_tier_limits:
    storage: 5GB
    get_requests: 20000/month
    put_requests: 2000/month

tech_stack:
  frontend:
    - React + Tailwind (UI framework)
    - Deployed via Amazon S3 + CloudFront (Free Tier eligible)
  backend:
    - FastAPI (Python) for API layer
    - Containerized with Docker
    - Deployed on Amazon ECS Fargate (Free Tier eligible for limited hours)
  database:
    - Amazon DynamoDB (on-demand, 25GB storage + 25 RCU/WCU free)
  vector_store:
    - Amazon OpenSearch Serverless (1GB free storage per month)
  storage:
    - Amazon S3 (5GB free storage, 20,000 GET, 2,000 PUT requests per month)
  auth:
    - Amazon Cognito (50,000 monthly active users free)
  observability:
    - Amazon CloudWatch (10 custom metrics + 5GB logs free)
  ci_cd:
    - GitHub Actions for build/test (free minutes)
    - AWS CodePipeline (free 1 active pipeline per month)
  ai:
    - Primary LLM: OpenAI GPT-4o-mini via API
    - API key stored in .env file (OPENAI_API_KEY) - excluded from git
    - Guardrails for PII filtering and harmful prompt blocking
    - Content moderation and safety filters

workflow:
  mode: interactive
  permissions:
    require_user_approval: true
    checkpoint_stages:
      - planning_complete
      - wireframes_complete
      - coding_complete
      - review_complete
      - deployment_ready
  stages:
    1. Planning agent generates specs + architecture → stored in S3 → ask user for feedback
    2. UI agent creates mockups → stored in S3 → ask user for approval
    3. Coding agent generates app code + Terraform/CDK → ask user to confirm infra setup
    4. Review agent validates, fixes, and updates code → ask for user approval
    5. Deployment pipeline pushes to AWS (ECS, S3, CloudFront)

constraints:
  - Always prefer Free Tier eligible services/configurations
  - Minimize storage, compute, and networking costs
  - Provide warnings if a feature risks exceeding Free Tier
  - Ask for user feedback at each stage before moving forward
  - NEVER commit API keys, secrets, or sensitive data to repository
  - Use .env file for credentials (excluded from git via .gitignore)
  - Create feature branches for each new functionality
  - Update README.md with implementation progress and setup instructions
  - Follow git workflow: feature → validation → merge to main

security_practices:
  environment:
    - Use .env.example as template for team members
    - Validate environment variables with env_validator.py before startup
    - Implement proper error handling for missing/invalid credentials
    - Use strong JWT secrets (minimum 32 characters)
    - Enable PII filtering and content moderation by default
  code:
    - Never hardcode secrets in source code
    - Use environment variable validation at application startup
    - Implement rate limiting to prevent abuse
    - Sanitize all user inputs
    - Log security events without exposing sensitive data
  aws:
    - Use project-specific IAM user with minimal permissions
    - Enable CloudTrail logging for audit trails
    - Implement proper error handling for AWS API calls
    - Use resource-based naming conventions (learning-notes-*)
  deployment:
    - Validate environment configuration before deployment
    - Use secure container practices
    - Implement health checks and monitoring
    - Rotate access keys regularly

agents:
  - name: planner
    description: >
      Planning Agent - creates AWS Free Tier architecture, DynamoDB schema,
      and API contracts for learning & notes features.
    model: claude-3-opus
    input:
      - feature_request
      - learning_goal
    output:
      - /aws s3 put-object --bucket learning-notes-artifacts --key planning/architecture.json
      - /aws s3 put-object --bucket learning-notes-artifacts --key planning/architecture.md
      - /aws s3 put-object --bucket learning-notes-artifacts --key planning/infrastructure.tf
    prompt: |
      You are the Planning Agent for the Learning & Notes AI Agent.
      Input: Feature request or learning goal.
      Task:
      1. Design AWS Free Tier architecture (ECS Fargate, DynamoDB, S3, OpenSearch Serverless).
      2. Create DynamoDB table schemas for notes, learning progress, user data.
      3. Define REST API contracts (FastAPI/OpenAPI) for learning and notes features.
      4. Generate Terraform IaC for Free Tier AWS resources.
      5. Include cost warnings if approaching Free Tier limits.
      6. Save outputs as architecture.json, architecture.md, and infrastructure.tf in S3.
      7. STOP and await user feedback before proceeding to next stage.

  - name: ui_wireframe
    description: >
      UI Wireframe Agent - generates wireframes for learning & notes interface
      using React + Tailwind components.
    model: claude-3-sonnet
    input:
      - /aws s3 get-object --bucket learning-notes-artifacts --key planning/architecture.json
    output:
      - /aws s3 put-object --bucket learning-notes-artifacts --key ui/wireframes.json
      - /aws s3 put-object --bucket learning-notes-artifacts --key ui/mockups.html
      - /aws s3 put-object --bucket learning-notes-artifacts --key ui/components.md
    prompt: |
      You are the UI Wireframe Agent for the Learning & Notes AI Agent.
      Input: Architecture JSON + learning/notes feature specs.
      Task:
      1. Create wireframes for learning dashboard, note-taking interface, progress tracking.
      2. Design React + Tailwind component structure.
      3. Generate interactive HTML mockups with learning workflows.
      4. Document reusable UI components for notes, flashcards, progress visualization.
      5. Save as wireframes.json, mockups.html, and components.md in S3.
      6. STOP and await user approval before proceeding to next stage.

  - name: coder
    description: >
      Coding Agent - implements full-stack Learning & Notes AI Agent with
      React frontend, FastAPI backend, and AWS Free Tier integrations.
    model: claude-3-opus
    input:
      - /aws s3 get-object --bucket learning-notes-artifacts --key planning/architecture.json
      - /aws s3 get-object --bucket learning-notes-artifacts --key ui/wireframes.json
      - /aws s3 get-object --bucket learning-notes-artifacts --key planning/infrastructure.tf
    output:
      - /aws s3 put-object --bucket learning-notes-artifacts --key code/backend/{file}
      - /aws s3 put-object --bucket learning-notes-artifacts --key code/frontend/{file}
      - /aws s3 put-object --bucket learning-notes-artifacts --key code/docker/{file}
    prompt: |
      You are the Coding Agent for the Learning & Notes AI Agent.
      Input: Architecture spec + UI wireframes + Terraform IaC.
      Task:
      1. Implement FastAPI backend with learning algorithms, note management, vector search.
      2. Build React + Tailwind frontend with note-taking, flashcards, progress tracking.
      3. Integrate AWS services: DynamoDB, S3, OpenSearch Serverless, Cognito.
      4. Add OpenAI GPT-4o-mini API integration for AI-powered learning assistance.
      5. Include PII filtering and content guardrails.
      6. Create Docker containers for ECS Fargate deployment.
      7. Generate deployment scripts and environment configurations.
      8. Split into modular files: /backend/, /frontend/, /docker/ in S3.
      9. Follow clean coding standards and Free Tier optimization.
      10. Create feature branch: git checkout -b feature/{feature-name}
      11. Load OpenAI API key from .env file (OPENAI_API_KEY)
      12. Update README.md with setup and usage instructions
      13. STOP and await user confirmation before proceeding to next stage.

  - name: reviewer
    description: >
      Code Review & Fix Agent - validates Learning & Notes AI Agent implementation,
      ensures Free Tier compliance, and applies security fixes.
    model: claude-3-sonnet
    input:
      - /aws s3 list-objects --bucket learning-notes-artifacts --prefix code/
      - /aws s3 get-object --bucket learning-notes-artifacts --key planning/architecture.json
      - /aws s3 get-object --bucket learning-notes-artifacts --key planning/infrastructure.tf
    output:
      - /aws s3 put-object --bucket learning-notes-artifacts --key review/gap_report.md
      - /aws s3 put-object --bucket learning-notes-artifacts --key review/security_audit.md
      - /aws s3 put-object --bucket learning-notes-artifacts --key review/free_tier_compliance.md
      - /aws s3 put-object --bucket learning-notes-artifacts --key code/reviewed/{file}
    prompt: |
      You are the Code Review & Fix Agent for the Learning & Notes AI Agent.
      Input: Generated code + architecture spec + Terraform IaC.
      Task:
      1. Review learning algorithms, note management, and AI integration correctness.
      2. Audit security: PII filtering, input validation, authentication flows.
      3. Verify AWS Free Tier compliance and cost optimization.
      4. Check code quality, performance, and scalability within Free Tier limits.
      5. Compare implementation against original learning & notes requirements.
      6. Generate gap report, security audit, and Free Tier compliance report.
      7. Apply fixes and optimizations, save into /code/reviewed/ in S3.
      8. Validate Terraform IaC for Free Tier resource provisioning.
      9. Present final summary with deployment readiness assessment.
      10. Create validation branch: git checkout -b validation/{feature-name}
      11. Update README.md with validation results and deployment status
      12. Ensure no API keys or secrets are committed to repository
      13. STOP and await user approval for deployment completion.