"""
Mock MongoDB client for local development.
Uses in-memory dictionary with ObjectId simulation.
"""

from datetime import datetime, timezone
from bson import ObjectId
import uuid


class MockMongoCollection:
    """In-memory mock of MongoDB collection."""

    def __init__(self, name):
        self.name = name
        self._data = {}
        self._unique_indexes = {}

    def insert_one(self, doc):
        """Insert a document."""
        doc_id = ObjectId()
        doc["_id"] = doc_id
        
        # Check unique constraints
        for field in self._unique_indexes:
            if field in doc:
                for existing_id, existing_doc in self._data.items():
                    if existing_doc.get(field) == doc[field]:
                        raise Exception(f"duplicate key: {field}")
        
        self._data[str(doc_id)] = doc.copy()
        
        class Result:
            def __init__(self, idx):
                self.inserted_id = idx
        
        return Result(doc_id)

    def find_one(self, query):
        """Find a single document."""
        for doc in self._data.values():
            if self._matches_query(doc, query):
                return doc.copy()
        return None

    def update_one(self, query, update):
        """Update a single document."""
        for key, doc in self._data.items():
            if self._matches_query(doc, query):
                if "$set" in update:
                    doc.update(update["$set"])
                self._data[key] = doc
                return
        return None

    def find(self, query):
        """Find multiple documents."""
        results = []
        for doc in self._data.values():
            if self._matches_query(doc, query):
                results.append(doc.copy())
        return results

    def create_index(self, index_list, unique=False):
        """Create an index (mock - just track for duplicate checks)."""
        for field_tuple in index_list:
            field = field_tuple[0] if isinstance(field_tuple, tuple) else field_tuple
            if unique:
                self._unique_indexes[field] = True
        return True

    def _matches_query(self, doc, query):
        """Check if document matches MongoDB query."""
        if not query:
            return True
        
        for key, value in query.items():
            if key.startswith("$"):
                continue
            
            if key not in doc:
                return False
            
            # Handle ObjectId comparison
            if isinstance(value, ObjectId):
                if doc[key] != value:
                    return False
            elif doc[key] != value:
                return False
        
        return True


class MockMongoDB:
    """In-memory mock MongoDB database."""

    def __init__(self, name="mock_db"):
        self.name = name
        self._collections = {}

    def __getitem__(self, collection_name):
        """Get or create a collection."""
        if collection_name not in self._collections:
            self._collections[collection_name] = MockMongoCollection(collection_name)
        return self._collections[collection_name]


class MockMongoClient:
    """In-memory mock MongoDB client."""

    def __init__(self, uri=""):
        self._databases = {}

    def __getitem__(self, db_name):
        """Get or create a database."""
        if db_name not in self._databases:
            self._databases[db_name] = MockMongoDB(db_name)
        return self._databases[db_name]

    def admin(self):
        """Admin commands."""
        class Admin:
            def command(self, cmd):
                if cmd == "ping":
                    return True
        return Admin()


# Create single instance
_mock_client = MockMongoClient()


def get_mock_mongo_client():
    """Get the mock MongoDB client."""
    return _mock_client


def get_mock_mongo_db(db_name="banking_2fa"):
    """Get a mock database."""
    return _mock_client[db_name]
