#!/bin/bash

# Hospital AI Call Assistant - Production Deployment Script
# Usage: ./deploy_production.sh [docker|k8s]

TARGET=${1:-docker}

echo "🚀 Starting Production Deployment for Hospital AI Assistant..."

if [ "$TARGET" == "docker" ]; then
    echo "📦 Deploying with Docker Compose..."
    docker-compose -f docker-compose.yml up -d --build
    echo "✅ Docker deployment complete! Monitor with: docker logs -f hospital-ai-assistant"

elif [ "$TARGET" == "k8s" ]; then
    echo "☸️ Deploying to Kubernetes Cluster..."
    
    # Apply ConfigMap and Secrets first
    kubectl apply -f k8s/config.yaml
    
    # Apply Deployment, Service, and HPA
    kubectl apply -f k8s/deployment.yaml
    kubectl apply -f k8s/service.yaml
    kubectl apply -f k8s/hpa.yaml
    
    # Apply Ingress (Requires ingress-nginx and cert-manager)
    kubectl apply -f k8s/ingress.yaml
    
    echo "✅ Kubernetes deployment complete! Check status with: kubectl get pods"

else
    echo "❌ Invalid target. Use 'docker' or 'k8s'."
    exit 1
fi

echo "✨ Deployment sequence finished."
