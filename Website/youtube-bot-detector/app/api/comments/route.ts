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
    // First, fetch comments from YouTube API
    const response = await fetch(
      `https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId=${videoId}&maxResults=100&key=${apiKey}`,
    )

    if (!response.ok) {
      const errorData = await response.json()
      console.error("YouTube API error:", errorData)

      // Handle the case where comments are disabled
      if (response.status === 403) {
        return NextResponse.json({ comments: [], message: "Comments are disabled for this video" }, { status: 200 })
      }

      return NextResponse.json({ error: "Failed to fetch comments from YouTube" }, { status: response.status })
    }

    const data = await response.json()

    // If Flask API is enabled, use it for bot detection
    if (FLASK_API_ENABLED) {
      try {
        const flaskResponse = await fetch(`${FLASK_API_URL}/api/analyze-comments`, {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({ comments: data.items }),
        })

        if (!flaskResponse.ok) {
          throw new Error("Flask API error")
        }

        const flaskData = await flaskResponse.json()
        return NextResponse.json({ comments: flaskData.comments })
      } catch (flaskError) {
        console.error("Flask API error:", flaskError)
        // Fall back to local processing if Flask API fails
      }
    }

    // Process comments locally if Flask API is disabled or failed
    const commentsWithBotDetection = data.items.map((comment: any) => {
      const commentText = comment.snippet.topLevelComment.snippet.textDisplay
      const likeCount = comment.snippet.topLevelComment.snippet.likeCount || 0
      const replyCount = comment.snippet.totalReplyCount || 0

      // CNN Model (pattern-based)
      const cnnModel = detectBotCNN(commentText)

      // RNN Model (statistical)
      const rnnModel = detectBotRNN(commentText, likeCount, replyCount)

      // BERT Model (NLP-based)
      const bertModel = detectBotBERT(commentText)

      return {
        ...comment,
        modelResults: {
          cnnModel,
          rnnModel,
          bertModel,
        },
      }
    })

    return NextResponse.json({ comments: commentsWithBotDetection })
  } catch (error) {
    console.error("Error fetching comments:", error)
    return NextResponse.json({ error: "An error occurred while fetching comments" }, { status: 500 })
  }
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
  let botScore = 0
  let reason = ""

  // Check for common bot phrases (simulating NLP analysis)
  const botPhrases = [
    "check this out",
    "you won't believe",
    "click now",
    "free money",
    "make money fast",
    "work from home",
    "thank you for sharing",
    "nice video",
    "great content",
  ]

  for (const phrase of botPhrases) {
    if (plainText.toLowerCase().includes(phrase)) {
      botScore += 15
      reason = reason ? `${reason}, Contains bot phrases` : "Contains bot phrases"
    }
  }

  // Check for unnatural language patterns (simulating NLP)
  const words = plainText.toLowerCase().split(/\s+/)

  // Check for lack of stopwords (might indicate non-human text)
  const stopwords = ["the", "and", "is", "in", "to", "a", "of", "that", "this", "for", "with"]
  const hasStopwords = stopwords.some((word) => words.includes(word))

  if (words.length > 5 && !hasStopwords) {
    botScore += 20
    reason = reason ? `${reason}, Unnatural language` : "Unnatural language"
  }

  // Check for excessive punctuation
  const punctuationRatio = (plainText.match(/[!?.]/g) || []).length / plainText.length
  if (punctuationRatio > 0.15) {
    botScore += 20
    reason = reason ? `${reason}, Excessive punctuation` : "Excessive punctuation"
  }

  return {
    isBot: botScore >= 40, // Lower threshold for BERT model
    confidence: botScore,
    reason: reason || "No NLP indicators detected",
  }
}
