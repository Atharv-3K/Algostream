# In engine/agent.py
import os
import chromadb
from sentence_transformers import SentenceTransformer
import json
from groq import Groq

class Agent:
    def __init__(self, persona, ticker, portfolio, collection_name: str):
        self.persona = persona
        self.ticker = ticker
        self.portfolio = portfolio
        self.collection_name = collection_name

        groq_api_key = os.getenv("GROQ_API_KEY")
        if not groq_api_key: raise ValueError("GROQ_API_KEY environment variable not set.")
        self.llm_client = Groq(api_key=groq_api_key)
        self.model_name = "llama3-8b-8192"

        self.embedding_model = SentenceTransformer('all-MiniLM-L6-v2')
        self.chroma_client = chromadb.PersistentClient(path="./chroma_db")
        self.knowledge_base = self.chroma_client.get_collection(name=self.collection_name)

    def _recall_memories(self, query, n_results=5):
        query_embedding = self.embedding_model.encode([query])
        results = self.knowledge_base.query(query_embeddings=query_embedding.tolist(), n_results=n_results)
        return "\n- ".join(results['documents'][0]) if results['documents'] else "No relevant news found."

    def get_reasoned_decision(self, market_data):
        current_price = market_data.get(self.ticker)
        timestamp = market_data.get('timestamp')
        if not current_price or not timestamp: return None

        memory_query = f"Relevant news for {self.ticker} on {timestamp.date()}"
        relevant_news = self._recall_memories(memory_query)

        prompt = f"**Persona:** {self.persona}\n\n**Portfolio:** Cash: ${self.portfolio.cash:,.2f}, Holdings ({self.ticker}): {self.portfolio.positions.get(self.ticker, 0)}\n\n**Market Data for {timestamp.date()}:** Price of {self.ticker}: ${current_price:,.2f}\n\n**Retrieved Knowledge (News):**\n- {relevant_news}\n\n**Task:** Based on ALL of the above, what is your trading decision for {self.ticker} today? Your response MUST be a valid JSON object with two keys: 'decision' (one of 'BUY', 'SELL', 'HOLD') and 'reason' (a mandatory, single-sentence justification)."

        try:
            chat_completion = self.llm_client.chat.completions.create(
                messages=[{"role": "user", "content": prompt}],
                model=self.model_name,
                temperature=0.7,
                max_tokens=1024,
                response_format={"type": "json_object"},
            )
            response_content = chat_completion.choices[0].message.content
            return json.loads(response_content)
        except Exception as e:
            print(f"  > AI call failed for {timestamp.date()}: {e}")
            return {"decision": "HOLD", "reason": "AI decision process failed for this day."}

    def execute_decision(self, market_data, decision_data):
        decision = decision_data.get('decision'); reason = decision_data.get('reason'); current_price = market_data.get(self.ticker)
        if decision == "BUY" and self.portfolio.cash > current_price:
            self.portfolio.on_trade(self.ticker, 1, current_price, reason=reason)
        elif decision == "SELL" and self.portfolio.positions.get(self.ticker, 0) > 0:
            self.portfolio.on_trade(self.ticker, -1, current_price, reason=reason)