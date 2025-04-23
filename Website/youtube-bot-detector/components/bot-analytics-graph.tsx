"use client"

import { useState, useEffect } from "react"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Loader2 } from "lucide-react"
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip as RechartsTooltip,
  Cell,
  PieChart as RechartsPieChart,
  Pie,
} from "recharts"
import { ChartContainer } from "@/components/ui/chart"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"

interface BotAnalyticsGraphProps {
  videoId: string
}

interface AnalyticsData {
  name: string
  bots: number
  humans: number
}

interface AgreementData {
  name: string
  value: number
  color: string
}

export function BotAnalyticsGraph({ videoId }: BotAnalyticsGraphProps) {
  const [analyticsData, setAnalyticsData] = useState<AnalyticsData[]>([])
  const [agreementData, setAgreementData] = useState<AgreementData[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    const fetchAnalytics = async () => {
      setLoading(true)
      setError(null)

      try {
        const FLASK_BASE_URL = process.env.NEXT_PUBLIC_FLASK_API_URL || 'http://localhost:5001';
    const response = await fetch(`${FLASK_BASE_URL}/api/analytics?videoId=${videoId}`)

        if (!response.ok) {
          throw new Error("Failed to fetch analytics data")
        }

        const data = await response.json()
        setAnalyticsData(data.analytics)

        // Generate mock agreement data (this would come from the backend in a real implementation)
        setAgreementData([
          { name: "All Models Agree (Bot)", value: 25, color: "#22c55e" },
          { name: "All Models Agree (Human)", value: 45, color: "#ef4444" },
          { name: "2 Models Agree (Bot)", value: 15, color: "#84cc16" },
          { name: "2 Models Agree (Human)", value: 10, color: "#f87171" },
          { name: "No Agreement", value: 5, color: "#f59e0b" },
        ])
      } catch (err) {
        setError("Error loading analytics data. Please try again.")
        console.error(err)
      } finally {
        setLoading(false)
      }
    }

    fetchAnalytics()
  }, [videoId])

  if (loading) {
    return (
      <div className="flex justify-center items-center py-10">
        <Loader2 className="h-8 w-8 animate-spin text-primary mr-2" />
        <span>Loading analytics data...</span>
      </div>
    )
  }

  if (error) {
    return <div className="bg-red-50 border border-red-200 text-red-700 p-4 rounded-md">{error}</div>
  }

  return (
    <div className="grid gap-6">
      <Tabs defaultValue="bar" className="w-full">
        <TabsList className="grid w-full grid-cols-2 mb-4">
          <TabsTrigger value="bar">Bot Detection by Model</TabsTrigger>
          <TabsTrigger value="agreement">Model Agreement</TabsTrigger>
        </TabsList>

        <TabsContent value="bar" className="py-4">
          <Card>
            <CardHeader>
              <CardTitle>Bot Detection by Model</CardTitle>
              <CardDescription>Comparison of bot detection results across different AI models</CardDescription>
            </CardHeader>
            <CardContent>
              <ChartContainer
                config={{
                  bots: {
                    label: "Bots",
                    color: "hsl(var(--bot-color))",
                  },
                  humans: {
                    label: "Humans",
                    color: "hsl(var(--human-color))",
                  },
                }}
                className="h-[350px]"
              >
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analyticsData} margin={{ top: 20, right: 30, left: 20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
                    <XAxis dataKey="name" />
                    <YAxis />
                    <RechartsTooltip />
                    <Legend />
                    <Bar dataKey="bots" fill="hsl(var(--bot-color))" name="Bots" />
                    <Bar dataKey="humans" fill="hsl(var(--human-color))" name="Humans" />
                  </BarChart>
                </ResponsiveContainer>
              </ChartContainer>

              <div className="mt-4 grid grid-cols-1 md:grid-cols-3 gap-4">
                {(Array.isArray(analyticsData) ? analyticsData : []).map((model, index) => (
                  <div key={index} className="bg-gray-50 p-3 rounded-lg">
                    <h3 className="font-medium text-gray-800">{model.name}</h3>
                    <div className="mt-2 flex justify-between">
                      <div className="flex items-center">
                        <div className="h-3 w-3 rounded-full bg-green-500 mr-2"></div>
                        <span className="text-sm">Bots: {model.bots}</span>
                      </div>
                      <div className="flex items-center">
                        <div className="h-3 w-3 rounded-full bg-red-500 mr-2"></div>
                        <span className="text-sm">Humans: {model.humans}</span>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="agreement" className="py-4">
          <Card>
            <CardHeader>
              <CardTitle>Model Agreement Analysis</CardTitle>
              <CardDescription>How often the models agree on bot detection</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="h-[350px]">
                <ResponsiveContainer width="100%" height="100%">
                  <RechartsPieChart>
                    <Pie
                      data={agreementData}
                      cx="50%"
                      cy="50%"
                      labelLine={false}
                      outerRadius={140}
                      fill="#8884d8"
                      dataKey="value"
                      label={({ name, percent }) => `${name}: ${(percent * 100).toFixed(0)}%`}
                    >
                      {(Array.isArray(agreementData) ? agreementData : []).map((entry, index) => (
                        <Cell key={`cell-${index}`} fill={entry.color} />
                      ))}
                    </Pie>
                    <RechartsTooltip />
                  </RechartsPieChart>
                </ResponsiveContainer>
              </div>

              <div className="mt-4 grid grid-cols-2 md:grid-cols-5 gap-2">
                {(Array.isArray(agreementData) ? agreementData : []).map((item, index) => (
                  <div key={index} className="flex items-center">
                    <div className="h-3 w-3 rounded-full mr-2" style={{ backgroundColor: item.color }}></div>
                    <span className="text-xs">{item.name}</span>
                  </div>
                ))}
              </div>
            </CardContent>
          </Card>
        </TabsContent>
      </Tabs>
    </div>
  )
}
