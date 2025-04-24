"use client"

import { useState, useEffect } from "react"
import { Avatar, AvatarFallback, AvatarImage } from "@/components/ui/avatar"
import { Card } from "@/components/ui/card"
import { Loader2, Bot, User, Filter } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Tooltip, TooltipContent, TooltipProvider, TooltipTrigger } from "@/components/ui/tooltip"
import { Button } from "@/components/ui/button"
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select"

interface ModelResult {
  isBot: boolean
  confidence: number
  reason?: string
}

interface Comment {
  id: string
  snippet: {
    topLevelComment: {
      snippet: {
        authorDisplayName: string
        authorProfileImageUrl: string
        textDisplay: string
        likeCount: number
        publishedAt: string
      }
    }
  }
  modelResults: {
    cnnModel: ModelResult
    rnnModel: ModelResult
    bertModel: ModelResult
  }
}

interface CommentsListProps {
  videoId: string
}

export function CommentsList({ videoId }: CommentsListProps) {
  const [comments, setComments] = useState<Comment[]>([])
  const [filteredComments, setFilteredComments] = useState<Comment[]>([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [stats, setStats] = useState({ total: 0, bots: 0, humans: 0 })
  const [filter, setFilter] = useState("all")

  useEffect(() => {
    const fetchComments = async () => {
      if (!videoId) return

      setLoading(true)
      setError(null)

      try {
        const FLASK_BASE_URL = process.env.NEXT_PUBLIC_FLASK_API_URL || 'http://localhost:5001';
    const response = await fetch(`${FLASK_BASE_URL}/api/comments?videoId=${videoId}`)

        if (!response.ok) {
          throw new Error("Failed to fetch comments")
        }

        const data = await response.json()
        console.log('API Response:', data); // Debug log
        
        // Check different possible structures of the response
        let commentsArr: Comment[] = [];
        if (Array.isArray(data)) {
          commentsArr = data;
        } else if (data.items && Array.isArray(data.items)) {
          commentsArr = data.items;
        } else if (data.comments && Array.isArray(data.comments)) {
          commentsArr = data.comments;
        }
        
        // Process comments to ensure they have the expected structure
        commentsArr = commentsArr.map(comment => {
          // If modelResults doesn't exist, create default ones
          if (!comment.modelResults) {
            comment.modelResults = {
              cnnModel: { isBot: false, confidence: 0 },
              rnnModel: { isBot: false, confidence: 0 },
              bertModel: { isBot: false, confidence: 0 }
            };
          }
          return comment;
        });
        setComments(commentsArr)
        setFilteredComments(commentsArr)

        // Calculate stats - a comment is considered a bot if at least 2 models say so
        const total = commentsArr.length
        const bots = commentsArr.filter((c: Comment) => {
          const botVotes = [
            c.modelResults.cnnModel.isBot,
            c.modelResults.rnnModel.isBot,
            c.modelResults.bertModel.isBot,
          ].filter(Boolean).length
          return botVotes >= 2
        }).length

        setStats({
          total,
          bots,
          humans: total - bots,
        })
      } catch (err) {
        setError("Error loading comments. Please try again.")
        console.error(err)
      } finally {
        setLoading(false)
      }
    }

    fetchComments()
  }, [videoId])

  useEffect(() => {
    if (filter === "all") {
      setFilteredComments(comments)
    } else if (filter === "bots") {
      setFilteredComments(
        comments.filter((comment) => {
          const botVotes = [
            comment.modelResults.cnnModel.isBot,
            comment.modelResults.rnnModel.isBot,
            comment.modelResults.bertModel.isBot,
          ].filter(Boolean).length
          return botVotes >= 2
        }),
      )
    } else if (filter === "humans") {
      setFilteredComments(
        comments.filter((comment) => {
          const botVotes = [
            comment.modelResults.cnnModel.isBot,
            comment.modelResults.rnnModel.isBot,
            comment.modelResults.bertModel.isBot,
          ].filter(Boolean).length
          return botVotes < 2
        }),
      )
    } else if (filter === "cnn") {
      setFilteredComments(comments.filter((comment) => comment.modelResults.cnnModel.isBot))
    } else if (filter === "rnn") {
      setFilteredComments(comments.filter((comment) => comment.modelResults.rnnModel.isBot))
    } else if (filter === "bert") {
      setFilteredComments(comments.filter((comment) => comment.modelResults.bertModel.isBot))
    }
  }, [filter, comments])

  if (loading) {
    return (
      <div className="flex justify-center items-center py-10">
        <Loader2 className="h-8 w-8 animate-spin text-primary mr-2" />
        <span>Loading comments...</span>
      </div>
    )
  }

  if (error) {
    return <div className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-md">{error}</div>
  }

  if (comments.length === 0 && !loading) {
    return <div className="text-center py-10 text-gray-500">No comments found for this video.</div>
  }

  const getBotScore = (comment: Comment) => {
    const botVotes = [
      comment.modelResults.cnnModel.isBot,
      comment.modelResults.rnnModel.isBot,
      comment.modelResults.bertModel.isBot,
    ].filter(Boolean).length
    return botVotes
  }

  return (
    <div className="space-y-6">
      <div className="bg-white p-4 rounded-lg shadow-sm">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
          <div>
            <h2 className="text-xl font-semibold">Comments ({stats.total})</h2>
            <div className="flex gap-4 mt-2">
              <div className="flex items-center">
                <div className="h-3 w-3 rounded-full bg-green-500 mr-2"></div>
                <span className="text-sm">Bots: {stats.bots}</span>
              </div>
              <div className="flex items-center">
                <div className="h-3 w-3 rounded-full bg-red-500 mr-2"></div>
                <span className="text-sm">Humans: {stats.humans}</span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <Filter className="h-4 w-4 text-gray-500" />
            <Select value={filter} onValueChange={setFilter}>
              <SelectTrigger className="w-[180px]">
                <SelectValue placeholder="Filter comments" />
              </SelectTrigger>
              <SelectContent>
                <SelectItem value="all">All Comments</SelectItem>
                <SelectItem value="bots">Likely Bots</SelectItem>
                <SelectItem value="humans">Likely Humans</SelectItem>
                <SelectItem value="cnn">CNN Detected</SelectItem>
                <SelectItem value="rnn">RNN Detected</SelectItem>
                <SelectItem value="bert">BERT Detected</SelectItem>
              </SelectContent>
            </Select>
          </div>
        </div>
      </div>

      <div className="space-y-4">
        {filteredComments.map((comment) => {
          const botScore = getBotScore(comment)
          const isLikelyBot = botScore >= 2

          return (
            <Card key={comment.id} className={`p-4 ${isLikelyBot ? "bot-indicator" : "human-indicator"}`}>
              <div className="flex gap-4">
                <Avatar className="h-10 w-10">
                  <AvatarImage
                    src={comment.snippet.topLevelComment.snippet.authorProfileImageUrl || "/placeholder.svg"}
                  />
                  <AvatarFallback>{comment.snippet.topLevelComment.snippet.authorDisplayName.charAt(0)}</AvatarFallback>
                </Avatar>

                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <span className="font-medium">{comment.snippet.topLevelComment.snippet.authorDisplayName}</span>
                    <span className="text-xs text-gray-500">
                      {new Date(comment.snippet.topLevelComment.snippet.publishedAt).toLocaleDateString()}
                    </span>

                    {isLikelyBot && (
                      <Badge variant="outline" className="bg-green-100 text-green-800 border-green-200 ml-auto">
                        <Bot className="h-3 w-3 mr-1" /> Likely Bot
                      </Badge>
                    )}
                  </div>

                  <div
                    className="mt-2 text-sm"
                    dangerouslySetInnerHTML={{
                      __html: comment.snippet.topLevelComment.snippet.textDisplay,
                    }}
                  />

                  <div className="mt-2 text-xs text-gray-500">
                    {comment.snippet.topLevelComment.snippet.likeCount > 0 && (
                      <span>👍 {comment.snippet.topLevelComment.snippet.likeCount}</span>
                    )}
                  </div>

                  <div className="mt-3 flex flex-wrap gap-2">
                    <TooltipProvider>
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Badge
                            variant={comment.modelResults.cnnModel.isBot ? "default" : "destructive"}
                            className="text-xs"
                          >
                            {comment.modelResults.cnnModel.isBot ? (
                              <span className="flex items-center">
                                <Bot className="h-3 w-3 mr-1" /> CNN
                              </span>
                            ) : (
                              <span className="flex items-center">
                                <User className="h-3 w-3 mr-1" /> CNN
                              </span>
                            )}
                          </Badge>
                        </TooltipTrigger>
                        <TooltipContent>
                          {comment.modelResults.cnnModel.isBot ? (
                            <p>
                              Bot confidence: {comment.modelResults.cnnModel.confidence.toFixed(1)}%
                              <br />
                              Reason: {comment.modelResults.cnnModel.reason}
                            </p>
                          ) : (
                            <p>This comment appears to be from a human user.</p>
                          )}
                        </TooltipContent>
                      </Tooltip>
                    </TooltipProvider>

                    <TooltipProvider>
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Badge
                            variant={comment.modelResults.rnnModel.isBot ? "default" : "destructive"}
                            className="text-xs"
                          >
                            {comment.modelResults.rnnModel.isBot ? (
                              <span className="flex items-center">
                                <Bot className="h-3 w-3 mr-1" /> RNN
                              </span>
                            ) : (
                              <span className="flex items-center">
                                <User className="h-3 w-3 mr-1" /> RNN
                              </span>
                            )}
                          </Badge>
                        </TooltipTrigger>
                        <TooltipContent>
                          {comment.modelResults.rnnModel.isBot ? (
                            <p>
                              Bot confidence: {comment.modelResults.rnnModel.confidence.toFixed(1)}%
                              <br />
                              Reason: {comment.modelResults.rnnModel.reason}
                            </p>
                          ) : (
                            <p>This comment appears to be from a human user.</p>
                          )}
                        </TooltipContent>
                      </Tooltip>
                    </TooltipProvider>

                    <TooltipProvider>
                      <Tooltip>
                        <TooltipTrigger asChild>
                          <Badge
                            variant={comment.modelResults.bertModel.isBot ? "default" : "destructive"}
                            className="text-xs"
                          >
                            {comment.modelResults.bertModel.isBot ? (
                              <span className="flex items-center">
                                <Bot className="h-3 w-3 mr-1" /> BERT
                              </span>
                            ) : (
                              <span className="flex items-center">
                                <User className="h-3 w-3 mr-1" /> BERT
                              </span>
                            )}
                          </Badge>
                        </TooltipTrigger>
                        <TooltipContent>
                          {comment.modelResults.bertModel.isBot ? (
                            <p>
                              Bot confidence: {comment.modelResults.bertModel.confidence.toFixed(1)}%
                              <br />
                              Reason: {comment.modelResults.bertModel.reason}
                            </p>
                          ) : (
                            <p>This comment appears to be from a human user.</p>
                          )}
                        </TooltipContent>
                      </Tooltip>
                    </TooltipProvider>
                  </div>
                </div>
              </div>
            </Card>
          )
        })}
      </div>

      {filteredComments.length === 0 && (
        <div className="text-center py-10 bg-white rounded-lg shadow-sm">
          <p className="text-gray-500">No comments match the current filter.</p>
          <Button variant="outline" className="mt-4" onClick={() => setFilter("all")}>
            Show all comments
          </Button>
        </div>
      )}
    </div>
  )
}
