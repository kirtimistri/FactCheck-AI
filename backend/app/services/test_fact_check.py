# test_fact_check.py
import requests
import json

# Test URL
url = "https://example.com/article"  # Replace with real URL

# Test the endpoint
response = requests.post(
    "http://localhost:8001/api/v1/fact-check/verify",
    json={"url": url, "language": "en", "max_claims": 5}
)

print(json.dumps(response.json(), indent=2))