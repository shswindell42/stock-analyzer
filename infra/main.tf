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

resource "azurerm_cognitive_deployment" "gpt-54-nano" {
  name                 = "gpt-5.4-nano"
  cognitive_account_id = azurerm_cognitive_account.stock-analyzer-ai.id
  model {
    format = "OpenAI"
    name   = "gpt-5.4-nano"
  }
  sku {
    name = "Standard"
  }
}
