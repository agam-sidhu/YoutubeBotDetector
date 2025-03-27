import json
import os
import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors

from dotenv import load_dotenv


# Load environment variables. (API keys).
load_dotenv()

YOUTUBE_API_KEY = os.getenv("API_KEY")
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"

scopes = ["https://www.googleapis.com/auth/youtube.readonly"]

def main():
    # flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(".env", scopes)
    # credentials = flow.run_console()
    # print(f'key: {YOUTUBE_API_KEY}')
    # print(f'service name: {API_SERVICE_NAME}')
    # print(f'version: {API_VERSION}')
    youtube = googleapiclient.discovery.build(API_SERVICE_NAME, API_VERSION, developerKey="AIzaSyAiPecVj0SD41x480zXT-nTVSVtm3RY8rs") #use you

    request = youtube.commentThreads().list(
        part="snippet, replies",
        videoId ="CH1XGdu-hzQ",         #Gangum style vid
        textFormat="plainText",         # You can also use 'html' if you prefer
        maxResults=20,               # Adjust as needed; note that responses are paginated
        order="relevance"  # This will fetch the top (most relevant) comments

)

    response = request.execute()
    
    # Print the response to the console (optional)
    # print(response)
    
    # Write the response to a text file as formatted JSON
    with open("comments.txt", "w", encoding="utf-8") as file:
        for item in response.get("items", []):
            # Dump the comment thread as formatted JSON
            file.write(json.dumps(item, indent=4))
            # Add extra newline to separate each comment thread
            file.write("\n\n\nNEW COMMENT\n")

if __name__ == "__main__":
    main()

