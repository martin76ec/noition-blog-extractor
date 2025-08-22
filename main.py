import os
import json
import requests
from bs4 import BeautifulSoup
from notion_client import Client
from dotenv import load_dotenv

load_dotenv()

def get_notion_data():
    """
    Connects to Notion and retrieves data from the specified database.
    """
    notion_api_key = os.getenv("NOTION_API_KEY")
    database_id = os.getenv("NOTION_DATABASE_ID")

    if not notion_api_key or not database_id:
        raise ValueError("Please set NOTION_API_KEY and NOTION_DATABASE_ID in your .env file")

    notion = Client(auth=notion_api_key)
    results = notion.databases.query(database_id=database_id)
    return results.get("results", [])

def extract_page_info(page):
    """
    Extracts title, description, and URL from a Notion page.
    """
    properties = page.get("properties", {})
    title = properties.get("title", {}).get("title", [{}])[0].get("text", {}).get("content")
    description = properties.get("description", {}).get("rich_text", [{}])[0].get("text", {}).get("content")
    url = properties.get("url", {}).get("url")
    return {"title": title, "description": description, "url": url}

def get_placeholder_image(url):
    """
    Extracts the placeholder image URL from a given website URL.
    """
    if not url:
        return None
    try:
        response = requests.get(url)
        response.raise_for_status()
        soup = BeautifulSoup(response.content, "html.parser")
        image = soup.find("meta", property="og:image")
        return image["content"] if image else None
    except requests.exceptions.RequestException as e:
        print(f"Error fetching image from {url}: {e}")
        return None

def download_image(url, folder="images"):
    """
    Downloads an image from a URL and saves it to a folder.
    """
    if not url:
        return None
    if not os.path.exists(folder):
        os.makedirs(folder)
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        filename = os.path.join(folder, url.split("/")[-1])
        with open(filename, "wb") as f:
            for chunk in response.iter_content(1024):
                f.write(chunk)
        return filename
    except requests.exceptions.RequestException as e:
        print(f"Error downloading image from {url}: {e}")
        return None

def main():
    """
    Main function to extract data from Notion, download images, and save data as JSON.
    """
    pages_data = []
    notion_pages = get_notion_data()

    for page in notion_pages:
        page_info = extract_page_info(page)
        if page_info["url"]:
            image_url = get_placeholder_image(page_info["url"])
            if image_url:
                download_image(image_url)
        pages_data.append(page_info)

    with open("pages.json", "w") as f:
        json.dump({"pages": pages_data}, f, indent=4)

if __name__ == "__main__":
    main()
