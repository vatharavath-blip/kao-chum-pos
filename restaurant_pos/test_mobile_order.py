import requests

url = "http://127.0.0.1:8000/orders/"
payload = {
    "table_number": "5",
    "items": [
        {"food_id": 1, "quantity": 2},
        {"food_id": 2, "quantity": 1}
    ]
}

try:
    response = requests.post(url, json=payload)
    print("Status Code:", response.status_code)
    print("Response:", response.json())
except Exception as e:
    print("Error:", e)
