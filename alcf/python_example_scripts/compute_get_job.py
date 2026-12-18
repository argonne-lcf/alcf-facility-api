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
historical = True
include_spec = False

# Build headers
headers = {
    "Authorization": f"Bearer {os.getenv('ACCESS_TOKEN', None)}",
    "Content-Type": "application/json"
}

# Build URL
historical = "true" if historical else "false"
url = f"{os.getenv('BASE_URL')}/compute/status/{resource_id}/{job_id}?historical={historical}&include_spec={include_spec}"

# Send request to Facility API
response = requests.get(url, headers=headers)
print(response.status_code)
print(json.dumps(response.json(), indent=2))
