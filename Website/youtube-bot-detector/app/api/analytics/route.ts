import { type NextRequest, NextResponse } from "next/server"

// Configuration for external API (Flask)
const FLASK_API_ENABLED = false // Set to true when Flask API is available
const FLASK_API_URL = process.env.FLASK_API_URL || "http://localhost:5000"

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
    // If Flask API is enabled, use it for analytics
    if (FLASK_API_ENABLED) {
      try {
        const flaskResponse = await fetch(`${FLASK_API_URL}/api/analytics?videoId=${videoId}`)

        if (!flaskResponse.ok) {
          throw new Error("Flask API error")
        }

        const flaskData = await flaskResponse.json()
        return NextResponse.json(flaskData)
      } catch (flaskError) {
        console.error("Flask API error:", flaskError)
        // Fall back to local processing if Flask API fails
      }
    }

    // First, fetch comments to analyze
    const response = await fetch(
      `https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId=${videoId}&maxResults=100&key=${apiKey}`,
    )

    if (!response.ok) {
      const errorData = await response.json()
      console.error("YouTube API error:", errorData)

      // Handle the case where comments are disabled
      if (response.status === 403) {
        return NextResponse.json(
          {
            analytics: [
              { name: "CNN Model", bots: 0, humans: 0 },
              { name: "RNN Model", bots: 0, humans: 0 },
              { name: "BERT Model", bots: 0, humans: 0 },
            ],
            message: "Comments are disabled for this video",
          },
          { status: 200 },
        )
      }

      return NextResponse.json({ error: "Failed to fetch comments from YouTube" }, { status: response.status })
    }

    const data = await response.json()
    const comments = data.items || []

    // Analyze comments with all three models
    const { cnnModelStats, rnnModelStats, bertModelStats } = analyzeComments(comments)

    // Format data for charts
    const analytics = [
      {
        name: "CNN Model",
        bots: cnnModelStats.bots,
        humans: cnnModelStats.humans,
      },
      {
        name: "RNN Model",
        bots: rnnModelStats.bots,
        humans: rnnModelStats.humans,
      },
      {
        name: "BERT Model",
        bots: bertModelStats.bots,
        humans: bertModelStats.humans,
      },
    ]

    return NextResponse.json({ analytics })
  } catch (error) {
    console.error("Error generating analytics:", error)
    return NextResponse.json({ error: "An error occurred while generating analytics" }, { status: 500 })
  }
}

function analyzeComments(comments: any[]) {
  // Initialize counters
  const cnnModelStats = { bots: 0, humans: 0 }
  const rnnModelStats = { bots: 0, humans: 0 }
  const bertModelStats = { bots: 0, humans: 0 }

  // Process each comment
  comments.forEach((comment) => {
    const commentText = comment.snippet.topLevelComment.snippet.textDisplay
    const likeCount = comment.snippet.topLevelComment.snippet.likeCount || 0
    const replyCount = comment.snippet.totalReplyCount || 0

    // CNN Model (pattern-based)
    const cnnResult = detectBotCNN(commentText)
    if (cnnResult.isBot) {
      cnnModelStats.bots++
    } else {
      cnnModelStats.humans++
    }

    // RNN Model (statistical)
    const rnnResult = detectBotRNN(commentText, likeCount, replyCount)
    if (rnnResult.isBot) {
      rnnModelStats.bots++
    } else {
      rnnModelStats.humans++
    }

    // BERT Model (NLP-based)
    const bertResult = detectBotBERT(commentText)
    if (bertResult.isBot) {
      bertModelStats.bots++
    } else {
      bertModelStats.humans++
    }
  })

  return { cnnModelStats, rnnModelStats, bertModelStats }
}

// CNN model for bot detection (pattern-based)
function detectBotCNN(commentText: string) {
  // Remove HTML tags for analysis
  const plainText = commentText.replace(/<[^>]*>/g, "")

  // Initialize score (0-100, higher means more likely to be a bot)
  let botScore = 0
  let reason = ""

  // Check for very short comments
  if (plainText.length < 5) {
    botScore += 30
    reason = "Very short comment"
  }

  // Check for excessive emojis or special characters
  const emojiRegex =
    /[\u{1F600}-\u{1F64F}\u{1F300}-\u{1F5FF}\u{1F680}-\u{1F6FF}\u{1F700}-\u{1F77F}\u{1F780}-\u{1F7FF}\u{1F800}-\u{1F8FF}\u{1F900}-\u{1F9FF}\u{1FA00}-\u{1FA6F}\u{1FA70}-\u{1FAFF}\u{2600}-\u{26FF}\u{2700}-\u{27BF}]/gu
  const emojiCount = (plainText.match(emojiRegex) || []).length
  const textLength = plainText.length

  if (emojiCount > 0 && emojiCount / textLength > 0.3) {
    botScore += 25
    reason = reason ? `${reason}, Excessive emojis` : "Excessive emojis"
  }

  // Check for suspicious links or spam patterns
  const spamPatterns = [
    /check out my channel/i,
    /subscribe to my/i,
    /follow me on/i,
    /check my profile/i,
    /make money/i,
    /earn \$\d+/i,
    /click here/i,
    /bit\.ly/i,
    /goo\.gl/i,
    /t\.co/i,
    /cutt\.ly/i,
    /tinyurl/i,
  ]

  for (const pattern of spamPatterns) {
    if (pattern.test(plainText)) {
      botScore += 35
      reason = reason ? `${reason}, Contains spam patterns` : "Contains spam patterns"
      break
    }
  }

  return {
    isBot: botScore >= 50,
    confidence: botScore,
    reason: reason || "No specific patterns detected",
  }
}

// RNN model for bot detection (statistical)
function detectBotRNN(commentText: string, likeCount: number, replyCount: number) {
  // Remove HTML tags for analysis
  const plainText = commentText.replace(/<[^>]*>/g, "")

  // Initialize score (0-100, higher means more likely to be a bot)
  let botScore = 0
  let reason = ""

  // Check comment length (very long comments might be spam)
  if (plainText.length > 500) {
    botScore += 20
    reason = "Unusually long comment"
  }

  // Check engagement metrics
  if (likeCount === 0 && replyCount === 0 && plainText.length > 20) {
    botScore += 25
    reason = reason ? `${reason}, No engagement` : "No engagement"
  }

  // Check for repetitive characters
  const repetitiveChars = /(.)\1{5,}/
  if (repetitiveChars.test(plainText)) {
    botScore += 30
    reason = reason ? `${reason}, Repetitive characters` : "Repetitive characters"
  }

  // Check for ALL CAPS
  if (plainText.length > 10 && plainText === plainText.toUpperCase()) {
    botScore += 25
    reason = reason ? `${reason}, ALL CAPS comment` : "ALL CAPS comment"
  }

  return {
    isBot: botScore >= 50,
    confidence: botScore,
    reason: reason || "No statistical anomalies detected",
  }
}

// BERT model for bot detection (NLP-based)
function detectBotBERT(commentText: string) {
  // Remove HTML tags for analysis
  const plainText = commentText.replace(/<[^>]*>/g, "")

  // Initialize score (0-100, higher means more likely to be a bot)
  let botScore = \
