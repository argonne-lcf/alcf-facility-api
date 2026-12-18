import os
import requests
from resource_ids import RESOURCES_ID
from dotenv import load_dotenv
load_dotenv(override=True)

# Targeted resource
resource_id = RESOURCES_ID.get("home")

# Build input data
data = {
    "path": "/home/bcote/iri_dir_test",
    "parent": False
}

# Build headers
headers = {
    "Authorization": f"Bearer {os.getenv('ACCESS_TOKEN', None)}",
    "Content-Type": "application/json"
}

# Build URL
url = f"{os.getenv('BASE_URL')}/filesystem/mkdir/{resource_id}"

# Send request to Facility API
response = requests.post(url, json=data, headers=headers)

# Print response
print(response.status_code)
print(response.json())
