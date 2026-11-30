"""MongoDB manager for asset metadata persistence."""
from pymongo import MongoClient
from app.core.config import settings

class MongoManager:
    def __init__(self, mongo_uri: str = settings.MONGODB_URI, db_name: str = settings.MONGODB_NAME):
        self._client = MongoClient(mongo_uri)
        self._db = self._client[db_name]

    def insert(self, collection: str, data: dict):
        """Insert data into MongoDB without mongo's id."""
        copy_of_data = data.copy()
        self._db[collection].insert_one(copy_of_data)
        copy_of_data.pop("_id", None) #this is necessary because mongo automatically applies id that is not serializable and causes fastAPI to crash
        return copy_of_data

    def get_one(self, collection: str, query: dict):
        """Fetch a single document from MongoDB without mongo's id."""
        return self._db[collection].find_one(query, {"_id": 0})

    def get_all(self, collection: str, query: dict):
        """Fetch all documents from MongoDB without mongo's id."""
        return list(self._db[collection].find(query, {"_id": 0}))

    def get_collections(self, collections: list[str], query: dict):
        results = []
        for collection in collections:
            results.extend(self.get_all(collection, query))
        return results

    def exists(self, collection: str, query: dict):
        """Ensures and returns True if at least one document matches query in the collection."""
        return self._db[collection].count_documents(query, limit=1) > 0

    def delete_one(self, collection: str, query: dict):
        """Delete the first document matching the query."""
        return self._db[collection].delete_one(query).deleted_count

    def delete_all(self, collection: str, query: dict):
        return self._db[collection].delete_many(query).deleted_count