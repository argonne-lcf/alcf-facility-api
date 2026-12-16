import json
import os
import requests
from resource_ids import RESOURCES_ID
from dotenv import load_dotenv
load_dotenv(override=True)

# Targeted resource
resource_id = RESOURCES_ID.get("crux")

# Request data
job_id = "78335"
data = {
    "name": "updated_named",
    "attributes": {
        "account": "datascience",
    }
}

# Build headers
headers = {
    "Authorization": f"Bearer {os.getenv('ACCESS_TOKEN', None)}",
    "Content-Type": "application/json"
}

# Build URL
url = f"{os.getenv('BASE_URL')}/compute/job/{resource_id}/{job_id}"

# Send request to Facility API
response = requests.put(url, json=data, headers=headers)
print(response.status_code)
print(json.dumps(response.json(), indent=2))
