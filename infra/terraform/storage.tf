locals {
  tables = {
    Apartments         = { hash = "apartmentId", range = null }
    Members            = { hash = "apartmentId", range = "userId" }
    Flats              = { hash = "apartmentId", range = "flatId" }
    Expenses           = { hash = "apartmentId", range = "expenseKey" }
    MaintenanceCharges = { hash = "apartmentId", range = "chargeKey" }
  }
}

resource "aws_dynamodb_table" "entity" {
  for_each       = local.tables
  name           = "${var.name_prefix}-${each.key}"
  billing_mode   = "PROVISIONED"
  read_capacity  = 1
  write_capacity = 1
  hash_key       = each.value.hash
  range_key      = each.value.range

  attribute {
    name = each.value.hash
    type = "S"
  }
  dynamic "attribute" {
    for_each = each.value.range == null ? [] : [each.value.range]
    content {
      name = attribute.value
      type = "S"
    }
  }
  dynamic "attribute" {
    for_each = each.key == "Members" ? ["GSI1PK", "GSI1SK"] : each.key == "MaintenanceCharges" ? ["apartmentFlatKey", "chargePeriod"] : []
    content {
      name = attribute.value
      type = "S"
    }
  }
  dynamic "global_secondary_index" {
    for_each = each.key == "Members" ? ["Members"] : each.key == "MaintenanceCharges" ? ["MaintenanceCharges"] : []
    content {
      name            = "GSI1"
      hash_key        = each.key == "Members" ? "GSI1PK" : "apartmentFlatKey"
      range_key       = each.key == "Members" ? "GSI1SK" : "chargePeriod"
      projection_type = "ALL"
      read_capacity   = 1
      write_capacity  = 1
    }
  }
  point_in_time_recovery {
    enabled = var.enable_point_in_time_recovery
  }
  tags = { Entity = each.key }
}

resource "aws_s3_bucket" "site" {
  bucket_prefix = "${var.name_prefix}-site-"
}
resource "aws_s3_bucket_public_access_block" "site" {
  bucket                  = aws_s3_bucket.site.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_server_side_encryption_configuration" "site" {
  bucket = aws_s3_bucket.site.id
  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}
