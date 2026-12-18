import os
import requests
from resource_ids import RESOURCES_ID
from dotenv import load_dotenv
load_dotenv(override=True)

# Targeted resource
resource_id = RESOURCES_ID.get("home")

# Build input data
data = {
    "path": "/home/bcote/test.txt",
    "owner": "bcote",
    "group": "users",
}

# Build headers
headers = {
    "Authorization": f"Bearer {os.getenv('ACCESS_TOKEN', None)}",
    "Content-Type": "application/json"
}

# Build URL
url = f"{os.getenv('BASE_URL')}/filesystem/chown/{resource_id}"

# Send request to Facility API
response = requests.put(url, json=data, headers=headers)

# Print response
print(response.status_code)
print(response.json())
