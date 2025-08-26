# In build_knowledge_base.py
import chromadb
from sentence_transformers import SentenceTransformer

# --- Sample News Data ---
# In a real system, this would come from a live news API.
news_headlines = [
    "Tech stocks rally as inflation fears subside.",
    "Apple announces record-breaking iPhone sales, shares soar.",
    "Federal Reserve signals potential interest rate hikes, causing market jitters.",
    "Google's parent company, Alphabet, beats earnings expectations.",
    "Supply chain issues continue to plague the automotive sector.",
    "Oil prices surge amid geopolitical tensions.",
    "NVIDIA unveils new AI chip, sending stock to all-time high.",
    "Biotech firm reports promising results from clinical trial.",
    "Retail sales data comes in weaker than expected.",
    "Despite strong profits, Apple faces antitrust lawsuit from regulators."
]

def build_and_store_embeddings():
    """
    Creates embeddings for sample news and stores them in a local vector database.
    """
    print("Initializing embedding model...")
    # Use a powerful, open-source model to create the embeddings
    model = SentenceTransformer('all-MiniLM-L6-v2')

    print("Generating embeddings for news headlines...")
    embeddings = model.encode(news_headlines)

    # Initialize ChromaDB client. It will store data locally in a folder.
    client = chromadb.PersistentClient(path="./chroma_db")

    # Create a collection (like a table in a SQL DB)
    # The get_or_create method is helpful to avoid errors on subsequent runs
    print("Creating or getting 'financial_news' collection...")
    collection = client.get_or_create_collection(name="financial_news")

    # Store the embeddings in the collection
    print("Storing embeddings in ChromaDB...")
    collection.add(
        embeddings=embeddings,
        documents=news_headlines,
        ids=[f"news_{i}" for i in range(len(news_headlines))]
    )

    print("\nKnowledge base build complete!")
    print(f"Total documents in collection: {collection.count()}")

if __name__ == "__main__":
    build_and_store_embeddings()