#!/bin/bash
# ============================================
# ZLECENIE.NET - Deployment Script
# ============================================
# Usage: ./scripts/deploy.sh [environment]
# Environments: staging, production

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
ENVIRONMENT=${1:-staging}
DOCKER_REGISTRY="ghcr.io/your-org"
IMAGE_TAG=$(git rev-parse --short HEAD)
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Zlecenie.net Deployment${NC}"
echo -e "${GREEN}  Environment: ${YELLOW}${ENVIRONMENT}${NC}"
echo -e "${GREEN}  Image Tag: ${YELLOW}${IMAGE_TAG}${NC}"
echo -e "${GREEN}========================================${NC}"

# Validate environment
if [[ "$ENVIRONMENT" != "staging" && "$ENVIRONMENT" != "production" ]]; then
    echo -e "${RED}Error: Invalid environment. Use 'staging' or 'production'${NC}"
    exit 1
fi

# Load environment variables
ENV_FILE=".env.${ENVIRONMENT}"
if [[ ! -f "$ENV_FILE" ]]; then
    echo -e "${RED}Error: Environment file $ENV_FILE not found${NC}"
    exit 1
fi

source "$ENV_FILE"

# Step 1: Run tests
echo -e "\n${YELLOW}Step 1: Running tests...${NC}"
docker-compose -f docker-compose.yml -f docker-compose.test.yml run --rm backend pytest -v
if [[ $? -ne 0 ]]; then
    echo -e "${RED}Tests failed! Aborting deployment.${NC}"
    exit 1
fi
echo -e "${GREEN}✓ Tests passed${NC}"

# Step 2: Build images
echo -e "\n${YELLOW}Step 2: Building Docker images...${NC}"
docker build -t ${DOCKER_REGISTRY}/zlecenie-backend:${IMAGE_TAG} -f backend/Dockerfile.prod backend/
docker build -t ${DOCKER_REGISTRY}/zlecenie-frontend:${IMAGE_TAG} \
    --build-arg VITE_API_URL=${VITE_API_URL} \
    --build-arg VITE_STRIPE_PUBLISHABLE_KEY=${VITE_STRIPE_PUBLISHABLE_KEY} \
    -f frontend/Dockerfile.prod frontend/
echo -e "${GREEN}✓ Images built${NC}"

# Step 3: Push to registry
echo -e "\n${YELLOW}Step 3: Pushing to registry...${NC}"
docker push ${DOCKER_REGISTRY}/zlecenie-backend:${IMAGE_TAG}
docker push ${DOCKER_REGISTRY}/zlecenie-frontend:${IMAGE_TAG}

# Tag as latest for this environment
docker tag ${DOCKER_REGISTRY}/zlecenie-backend:${IMAGE_TAG} ${DOCKER_REGISTRY}/zlecenie-backend:${ENVIRONMENT}
docker tag ${DOCKER_REGISTRY}/zlecenie-frontend:${IMAGE_TAG} ${DOCKER_REGISTRY}/zlecenie-frontend:${ENVIRONMENT}
docker push ${DOCKER_REGISTRY}/zlecenie-backend:${ENVIRONMENT}
docker push ${DOCKER_REGISTRY}/zlecenie-frontend:${ENVIRONMENT}
echo -e "${GREEN}✓ Images pushed${NC}"

# Step 4: Backup database (production only)
if [[ "$ENVIRONMENT" == "production" ]]; then
    echo -e "\n${YELLOW}Step 4: Backing up database...${NC}"
    ssh ${DEPLOY_HOST} "cd ${DEPLOY_PATH} && docker-compose exec -T postgres pg_dump -U ${POSTGRES_USER} ${POSTGRES_DB} > backups/pre_deploy_${TIMESTAMP}.sql"
    echo -e "${GREEN}✓ Database backed up${NC}"
fi

# Step 5: Deploy to server
echo -e "\n${YELLOW}Step 5: Deploying to server...${NC}"

# Copy compose file and .env
scp docker-compose.yml docker-compose.prod.yml ${DEPLOY_HOST}:${DEPLOY_PATH}/
scp ${ENV_FILE} ${DEPLOY_HOST}:${DEPLOY_PATH}/.env

# Pull new images and restart
ssh ${DEPLOY_HOST} << EOF
    cd ${DEPLOY_PATH}
    
    # Pull new images
    docker pull ${DOCKER_REGISTRY}/zlecenie-backend:${IMAGE_TAG}
    docker pull ${DOCKER_REGISTRY}/zlecenie-frontend:${IMAGE_TAG}
    
    # Update image tags in compose
    export IMAGE_TAG=${IMAGE_TAG}
    
    # Rolling restart
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps backend
    sleep 10
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps frontend
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps celery-worker
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps celery-beat
    docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d --no-deps nginx
    
    # Run migrations
    docker-compose exec -T backend alembic upgrade head
    
    # Clean up old images
    docker image prune -f
EOF

echo -e "${GREEN}✓ Deployed to server${NC}"

# Step 6: Health check
echo -e "\n${YELLOW}Step 6: Running health check...${NC}"
sleep 15

HEALTH_URL="https://${DOMAIN}/health"
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" ${HEALTH_URL})

if [[ "$HTTP_CODE" == "200" ]]; then
    echo -e "${GREEN}✓ Health check passed${NC}"
else
    echo -e "${RED}✗ Health check failed (HTTP ${HTTP_CODE})${NC}"
    echo -e "${YELLOW}Rolling back...${NC}"
    
    # Rollback to previous version
    ssh ${DEPLOY_HOST} << EOF
        cd ${DEPLOY_PATH}
        docker-compose -f docker-compose.yml -f docker-compose.prod.yml down
        docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
EOF
    
    echo -e "${RED}Deployment failed. Rolled back to previous version.${NC}"
    exit 1
fi

# Step 7: Notify
echo -e "\n${YELLOW}Step 7: Sending notifications...${NC}"

# Slack notification (if webhook configured)
if [[ -n "$SLACK_WEBHOOK_URL" ]]; then
    curl -X POST -H 'Content-type: application/json' \
        --data "{\"text\":\"✅ Zlecenie.net deployed to ${ENVIRONMENT}\\nVersion: ${IMAGE_TAG}\\nTime: $(date)\"}" \
        ${SLACK_WEBHOOK_URL}
fi

echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN}  ✅ Deployment completed successfully!${NC}"
echo -e "${GREEN}  Environment: ${ENVIRONMENT}${NC}"
echo -e "${GREEN}  Version: ${IMAGE_TAG}${NC}"
echo -e "${GREEN}  URL: https://${DOMAIN}${NC}"
echo -e "${GREEN}========================================${NC}"
