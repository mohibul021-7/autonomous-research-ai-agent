
import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("Groq API key not found!")

llm = ChatGroq(
    model=os.getenv(
        "GROQ_MODEL",
        "openai/gpt-oss-20b"
    ),
    temperature=0,
    api_key=api_key
)

response = llm.invoke(
    "Explain autonomous AI agents in 3 sentences."
)

print("\nGROQ API CONNECTED SUCCESSFULLY!")
print(response.content)
