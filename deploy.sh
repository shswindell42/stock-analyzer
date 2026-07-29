#!/bin/bash
APP_SERVICE_NAME="stock-analyzer-app"
RESOURCE_GROUP_NAME="stock-analyzer-rg"

# Create requirements.txt
uv export --format requirements.txt --output-file requirements.txt

# zip the directory
zip -r stock-analyzer.zip . -x "infra/*" -x ".??*" -x "__pycache__/*"

# deploy to azure
az webapp deploy --src-path stock-analyzer.zip --name $APP_SERVICE_NAME --resource-group $RESOURCE_GROUP_NAME

# Restart the web app
#az webapp restart --name $APP_SERVICE_NAME --resource-group $RESOURCE_GROUP_NAME