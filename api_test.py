import csv
import json
import os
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

    youtube = googleapiclient.discovery.build(API_SERVICE_NAME, API_VERSION, developerKey=YOUTUBE_API_KEY) #use you

    comments_request = youtube.commentThreads().list(
        part="snippet, replies",
        videoId ="9bZkp7q19f0",         # gangdam style
        textFormat="plainText",         # You can also use 'html' if you prefer
        maxResults=1000,               # Adjust as needed; note that responses are paginated
        order="relevance"  # This will fetch the top (most relevant) comments
    )

    response = comments_request.execute()
    next_page = youtube.commentThreads().list_next(comments_request, response).execute()

    items = response["items"]
    items = items + next_page["items"]

    # Print the response to the console (optional)
    # print(response)

    print(type(response))
    # obj = json.loads(response)

    print(len(response["items"]))
    with open("validation_data.csv", "w", encoding="utf-8") as file:
        # writer = csv.writer(csvfile)
        file.write("COMMENT_ID,AUTHOR,DATE,CONTENT,VIDEO_NAME,CLASS\n")
        for comment in items:
            comment_id = comment["snippet"]["topLevelComment"]["id"]
            author = comment["snippet"]["topLevelComment"]["snippet"]["authorDisplayName"]
            date = comment["snippet"]["topLevelComment"]["snippet"]["publishedAt"]
            content = comment["snippet"]["topLevelComment"]["snippet"]["textDisplay"]
            video_name = comment["snippet"]["topLevelComment"]["snippet"]["videoId"]

            author = author.replace("@", "")
            content = content.replace(",", "")
            content = content.replace("\n", " ")
            line = f'{comment_id},{author},{date},{content},{video_name},2\n'
            file.write(line)
            # csvfile.write(comment_id + "," + author + "," + date + "," + content + "," + video_name + "\n")
            # print(f'{comment_id}, {author}, {date}, {content}, {video_name}')

    # # Write the response to a text file as formatted JSON
    # with open("validation_data.txt", "w", encoding="utf-8") as file:
    #     for item in response.get("items", []):
    #         # Dump the comment thread as formatted JSON
    #         file.write(json.dumps(item, indent=4))
    #         # Add extra newline to separate each comment thread
    #         file.write("\n\n\nNEW COMMENT\n")

if __name__ == "__main__":
    main()

