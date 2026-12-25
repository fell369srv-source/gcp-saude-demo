# Infra Google Cloud do laboratório (executar quando houver projeto GCP com billing)
terraform {
  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 6"
    }
  }
}

variable "project_id" {
  type = string
}

variable "region" {
  type    = string
  default = "us-central1"
}

provider "google" {
  project = var.project_id
  region  = var.region
}

resource "google_sql_database_instance" "saude_demo" {
  name             = "saude-demo"
  database_version = "POSTGRES_16"

  settings {
    tier                        = "db-f1-micro"
    deletion_protection_enabled = false
  }
}

resource "google_sql_database" "db" {
  name     = "saude_demo"
  instance = google_sql_database_instance.saude_demo.name
}

resource "google_bigquery_dataset" "analytics" {
  dataset_id = "saude_demo_analytics"
  location   = "US"
}

resource "google_service_account" "pipeline" {
  account_id = "saude-demo-pipeline"
}

resource "google_project_iam_member" "roles_minimos" {
  for_each = toset(["roles/cloudsql.client", "roles/bigquery.dataViewer", "roles/logging.writer"])
  project  = var.project_id
  role     = each.value
  member   = "serviceAccount:${google_service_account.pipeline.email}"
}
