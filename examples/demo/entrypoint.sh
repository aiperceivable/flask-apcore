#!/bin/bash
set -e

export APCORE_ACL_PATH="${APCORE_ACL_PATH:-/app/acl.yaml}"
export APCORE_SERVE_JWT_SECRET="${APCORE_SERVE_JWT_SECRET:-demo-secret-change-me}"

echo "=== Scanning Flask routes ==="
mkdir -p /app/apcore_modules
flask apcore scan --output yaml --dir /app/apcore_modules

echo ""
echo "=== Starting MCP server on port 9100 ==="
flask apcore serve --http --host 0.0.0.0 --port 9100 \
    --jwt-secret "$APCORE_SERVE_JWT_SECRET" \
    --validate-inputs \
    --log-level DEBUG \
    --explorer \
    --allow-execute \
    --explorer-title "Task Manager" \
    --explorer-project-name "flask-apcore demo"
