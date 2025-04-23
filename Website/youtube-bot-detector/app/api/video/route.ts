import { type NextRequest, NextResponse } from "next/server"

export async function GET(request: NextRequest) {
  const searchParams = request.nextUrl.searchParams
  const videoId = searchParams.get("videoId")

  if (!videoId) {
    return NextResponse.json({ error: "Video ID is required" }, { status: 400 })
  }

  const apiKey = process.env.YOUTUBE_API_KEY

  if (!apiKey) {
    return NextResponse.json({ error: "YouTube API key is not configured" }, { status: 500 })
  }

  try {
    const response = await fetch(
      `https://www.googleapis.com/youtube/v3/videos?part=snippet,statistics&id=${videoId}&key=${apiKey}`,
    )

    if (!response.ok) {
      const errorData = await response.json()
      console.error("YouTube API error:", errorData)
      return NextResponse.json({ error: "Failed to fetch video details from YouTube" }, { status: response.status })
    }

    const data = await response.json()

    if (!data.items || data.items.length === 0) {
      return NextResponse.json({ error: "Video not found" }, { status: 404 })
    }

    const videoItem = data.items[0]
    const videoDetails = {
      title: videoItem.snippet.title,
      channelTitle: videoItem.snippet.channelTitle,
      publishedAt: videoItem.snippet.publishedAt,
      viewCount: videoItem.statistics.viewCount,
      likeCount: videoItem.statistics.likeCount,
    }

    return NextResponse.json({ videoDetails })
  } catch (error) {
    console.error("Error fetching video details:", error)
    return NextResponse.json({ error: "An error occurred while fetching video details" }, { status: 500 })
  }
}
