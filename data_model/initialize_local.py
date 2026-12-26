"""Create local DynamoDB tables and seed them only when the apartment table is empty."""

from data_model.config import dynamodb_resource, table_name
from data_model.create_tables import create_tables
from data_model.load_sample import load_sample


def initialize_local() -> bool:
    create_tables()
    apartments = dynamodb_resource().Table(table_name("Apartments")).scan(Limit=1).get("Items", [])
    if apartments:
        print("Existing local apartment data found; sample data was not reloaded.")
        return False
    load_sample()
    return True


if __name__ == "__main__":
    initialize_local()
