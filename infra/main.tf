terraform {
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~>4"
    }
  }
  required_version = ">=1.1"
}

provider "azurerm" {
  features {}
}

resource "azurerm_resource_group" "stock-analyzer-rg" {
  name     = "stock-analyzer-rg"
  location = "eastus"
}

resource "azurerm_cognitive_account" "stock-analyzer-ai" {
  name                = "stock-analyzer-ai"
  location            = azurerm_resource_group.stock-analyzer-rg.location
  resource_group_name = azurerm_resource_group.stock-analyzer-rg.name
  kind                = "AIServices"
  sku_name            = "S0"

  identity {
    type = "SystemAssigned"
  }

  project_management_enabled = true
  custom_subdomain_name      = "stock-analyzer"
}

resource "azurerm_cognitive_account_project" "stock-analyzer" {
  name                 = "stock-analyzer-project"
  location             = azurerm_resource_group.stock-analyzer-rg.location
  cognitive_account_id = azurerm_cognitive_account.stock-analyzer-ai.id
  description          = "Stock Analyzer Project"

  identity {
    type = "SystemAssigned"
  }
}

resource "azurerm_service_plan" "stock-analyzer-app-plan" {
  name                = "stock-analyzer-app-plan"
  location            = azurerm_resource_group.stock-analyzer-rg.location
  resource_group_name = azurerm_resource_group.stock-analyzer-rg.name
  os_type             = "Linux"
  sku_name            = "B1"
}

resource "azurerm_linux_web_app" "stock-analyzer-app" {
  name                = "stock-analyzer-app"
  location            = azurerm_resource_group.stock-analyzer-rg.location
  resource_group_name = azurerm_resource_group.stock-analyzer-rg.name
  service_plan_id     = azurerm_service_plan.stock-analyzer-app-plan.id

  site_config {
    application_stack {
      python_version = "3.12"
    }

    app_command_line = "uvicorn main:app --host 0.0.0.0 --port 8000"
    //app_command_line = "gunicorn -w 2 -b 0.0.0.0:8000 main:app"
  }

  app_settings = {
    "SCM_DO_BUILD_DURING_DEPLOYMENT" = true
  }

  identity {
    type = "SystemAssigned"
  }
}
