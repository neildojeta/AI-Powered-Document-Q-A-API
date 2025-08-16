import requests

BASE_URL = "http://127.0.0.1:8000"

def login(username, password):
    response = requests.post(
        f"{BASE_URL}/login",
        data={"username": username, "password": password},
        headers={"Content-Type": "application/x-www-form-urlencoded"}
    )
    if response.status_code == 200:
        token = response.json().get("access_token")
        return token
    else:
        print("Login failed:", response.text)
        return None

def upload_file(token, filename):
    with open(filename, "rb") as f:
        response = requests.post(
            f"{BASE_URL}/upload/",
            headers={"Authorization": f"Bearer {token}"},
            files={"file": (filename, f)}
        )
    print(response.json())

def ask_question(token, question):
    response = requests.post(
        f"{BASE_URL}/ask/",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        },
        json={"query": question}
    )
    print(response.json())

if __name__ == "__main__":
    username = input("Enter username: ")
    password = input("Enter password: ")

    token = login(username, password)
    if not token:
        exit()

    filename = input("Enter filename to upload: ")
    upload_file(token, filename)

    question = input("Enter your question: ")
    ask_question(token, question)
