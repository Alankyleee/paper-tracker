'use client'

import { useEffect, useState } from 'react'
import { api } from '@/lib/api-client'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Rss, BookOpen, MessageSquare } from 'lucide-react'

export default function DashboardPage() {
  const [stats, setStats] = useState({
    feedsCount: 0,
    papersCount: 0,
    chatSessionsCount: 0,
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    loadStats()
  }, [])

  const loadStats = async () => {
    try {
      const [feeds, papers, chats] = await Promise.all([
        api.listFeeds(),
        api.listPapers({ page: 1, size: 1 }),
        api.listChatSessions(),
      ])
      setStats({
        feedsCount: feeds.length || 0,
        papersCount: papers.total || 0,
        chatSessionsCount: chats.length || 0,
      })
    } catch (error) {
      console.error('Failed to load stats:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-6">
        欢迎回来
      </h1>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-8">
        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">RSS 订阅</CardTitle>
            <Rss className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{loading ? '...' : stats.feedsCount}</div>
            <p className="text-xs text-muted-foreground">活跃订阅源</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">论文总数</CardTitle>
            <BookOpen className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{loading ? '...' : stats.papersCount}</div>
            <p className="text-xs text-muted-foreground">已保存的论文</p>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0 pb-2">
            <CardTitle className="text-sm font-medium">对话会话</CardTitle>
            <MessageSquare className="h-4 w-4 text-muted-foreground" />
          </CardHeader>
          <CardContent>
            <div className="text-2xl font-bold">{loading ? '...' : stats.chatSessionsCount}</div>
            <p className="text-xs text-muted-foreground">AI 对话记录</p>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>快速开始</CardTitle>
        </CardHeader>
        <CardContent className="space-y-2">
          <p className="text-sm text-muted-foreground">
            1. 在 <strong>RSS 订阅</strong> 页面添加期刊订阅源
          </p>
          <p className="text-sm text-muted-foreground">
            2. 系统会自动抓取最新论文
          </p>
          <p className="text-sm text-muted-foreground">
            3. 在 <strong>论文列表</strong> 页面浏览和管理论文
          </p>
          <p className="text-sm text-muted-foreground">
            4. 使用 <strong>AI 对话</strong> 功能进行智能检索和问答
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
