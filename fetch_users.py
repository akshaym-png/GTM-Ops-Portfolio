import json
from urllib.request import urlopen

with urlopen("https://jsonplaceholder.typicode.com/users") as resp:
    users = json.load(resp)

for user in users:
    print(f"{user['name']} - {user['company']['name']}")


