
import streamlit as st
from pymongo import MongoClient

@st.cache_resource
def get_database():

    client = MongoClient(
        "mongodb://localhost:27017/",
        serverSelectionTimeoutMS=5000
    )

    # Verify MongoDB connection
    client.admin.command("ping")

    # Select database
    db = client["ShopNexa"]

    return db


# Database connection
db = get_database()

# Collections
users_collection = db["users"]
products_collection = db["products"]
orders_collection = db["orders"]
