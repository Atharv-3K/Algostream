import sqlalchemy

# --- Database Connection Details ---
# These should match your docker-compose.yml
DB_USER = 'admin'
DB_PASS = 'password'
DB_HOST = 'localhost'
DB_PORT = '5432'
DB_NAME = 'algostream'

def create_schema():
    """Connects to the database and creates the required tables and hypertables."""
    try:
        # Create a connection engine
        engine = sqlalchemy.create_engine(f"postgresql://{DB_USER}:{DB_PASS}@{DB_HOST}:{DB_PORT}/{DB_NAME}")

        with engine.connect() as conn:
            print("Connection successful. Creating schema...")

            # Create the securities table
            conn.execute(sqlalchemy.text("""
                CREATE TABLE IF NOT EXISTS securities (
                    id SERIAL PRIMARY KEY,
                    ticker TEXT NOT NULL UNIQUE,
                    name TEXT,
                    type TEXT
                );
            """))
            print("Table 'securities' created or already exists.")

            # Create the market_data_ticks table
            conn.execute(sqlalchemy.text("""
                CREATE TABLE IF NOT EXISTS market_data_ticks (
                    timestamp TIMESTAMPTZ NOT NULL,
                    security_id INTEGER NOT NULL,
                    price DOUBLE PRECISION,
                    volume BIGINT,
                    CONSTRAINT fk_security
                        FOREIGN KEY(security_id) 
                        REFERENCES securities(id)
                );
            """))
            print("Table 'market_data_ticks' created or already exists.")

            # IMPORTANT: Turn the market_data_ticks table into a TimescaleDB Hypertable
            # This is the magic of TimescaleDB for performance.
            conn.execute(sqlalchemy.text(
                "SELECT create_hypertable('market_data_ticks', 'timestamp', if_not_exists => TRUE);"
            ))
            print("Hypertable for 'market_data_ticks' created or already exists.")

            # Commit the changes
            conn.commit()
            print("Schema creation complete.")

    except Exception as e:
        print(f"An error occurred during schema creation: {e}")

if __name__ == "__main__":
    create_schema()