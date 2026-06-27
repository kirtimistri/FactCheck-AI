import os
from dotenv import load_dotenv

print("Before load_dotenv:")
print("DATABASE_URL:", os.getenv("DATABASE_URL"))

load_dotenv()
print("\nAfter load_dotenv:")
print("DATABASE_URL:", os.getenv("DATABASE_URL"))
