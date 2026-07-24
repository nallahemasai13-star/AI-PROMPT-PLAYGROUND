from dotenv import load_dotenv
import os

print(load_dotenv())

print(os.getenv("GROQ_API_KEY"))