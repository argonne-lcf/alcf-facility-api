import os
import requests
from resource_ids import RESOURCES_ID
from dotenv import load_dotenv
load_dotenv(override=True)

# Targeted resource
#resource_id = "0325fc07-6fb7-4453-b772-3d5030b2df72" # Aurora
#resource_id = "55c1c993-1124-47f9-b823-514ba3849a9a" # Polaris
resource_id = "8b9b42f7-572a-4909-8472-a0453436304c" # Crux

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
