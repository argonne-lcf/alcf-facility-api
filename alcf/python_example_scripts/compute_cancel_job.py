import os
import requests
from resource_ids import RESOURCES_ID
from dotenv import load_dotenv
load_dotenv(override=True)

# Targeted resource
resource_id = RESOURCES_ID.get("crux")

# Request data
job_id = "78337"

# Build headers
headers = {
    "Authorization": f"Bearer {os.getenv('ACCESS_TOKEN', None)}",
    "Content-Type": "application/json"
}

# Build URL
url = f"{os.getenv('BASE_URL')}/compute/cancel/{resource_id}/{job_id}"

# Send request to Facility API
response = requests.delete(url, headers=headers)
print(response.status_code)
if response.status_code == 204:
    print("Canceled")
else:
    print(response.json())
