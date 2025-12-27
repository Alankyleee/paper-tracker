'use client'

import { useEffect, useState } from 'react'
import { api } from '@/lib/api-client'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { Plus, RefreshCw, Trash2 } from 'lucide-react'
import { formatDate } from '@/lib/utils'

interface Feed {
  id: string
  name: string
  url: string
  category: string | null
  is_active: boolean
  last_fetched_at: string | null
  recent_papers_count: number
}

export default function FeedsPage() {
  const [feeds, setFeeds] = useState<Feed[]>([])
  const [loading, setLoading] = useState(true)
  const [showAddForm, setShowAddForm] = useState(false)
  const [newFeed, setNewFeed] = useState({ name: '', url: '', category: '' })

  useEffect(() => {
    loadFeeds()
  }, [])

  const loadFeeds = async () => {
    setLoading(true)
    try {
      const data = await api.listFeeds()
      setFeeds(data)
    } catch (error) {
      console.error('Failed to load feeds:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleAddFeed = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await api.createFeed({
        name: newFeed.name,
        url: newFeed.url,
        category: newFeed.category || undefined,
      })
      setShowAddForm(false)
      setNewFeed({ name: '', url: '', category: '' })
      loadFeeds()
    } catch (error: any) {
      alert(error.response?.data?.detail || '添加失败')
    }
  }

  const handleDeleteFeed = async (feedId: string) => {
    if (!confirm('确定要删除此订阅吗?相关的论文也会被删除。')) return
    try {
      await api.deleteFeed(feedId)
      loadFeeds()
    } catch (error) {
      console.error('Failed to delete feed:', error)
    }
  }

  const handleFetch = async (feedId: string) => {
    try {
      await api.triggerFetch(feedId)
      alert('抓取任务已加入队列')
    } catch (error: any) {
      alert(error.response?.data?.detail || '触发抓取失败')
    }
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">RSS 订阅</h1>
        <Button onClick={() => setShowAddForm(!showAddForm)}>
          <Plus className="w-4 h-4 mr-2" />
          添加订阅
        </Button>
      </div>

      {showAddForm && (
        <Card className="mb-6">
          <CardHeader>
            <CardTitle>添加新订阅</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleAddFeed} className="space-y-4">
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-white">名称</label>
                <Input
                  value={newFeed.name}
                  onChange={(e) => setNewFeed({ ...newFeed, name: e.target.value })}
                  placeholder="例如:Nature 最新期刊"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-white">RSS URL</label>
                <Input
                  value={newFeed.url}
                  onChange={(e) => setNewFeed({ ...newFeed, url: e.target.value })}
                  placeholder="https://example.com/rss"
                  type="url"
                  required
                />
              </div>
              <div>
                <label className="block text-sm font-medium mb-1 dark:text-white">分类 (可选)</label>
                <Input
                  value={newFeed.category}
                  onChange={(e) => setNewFeed({ ...newFeed, category: e.target.value })}
                  placeholder="例如:计算机科学"
                />
              </div>
              <div className="flex gap-2">
                <Button type="submit">添加</Button>
                <Button type="button" variant="outline" onClick={() => setShowAddForm(false)}>
                  取消
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {loading ? (
        <p className="text-gray-600 dark:text-gray-300">加载中...</p>
      ) : feeds.length === 0 ? (
        <Card>
          <CardContent className="py-8 text-center text-gray-500 dark:text-gray-400">
            还没有订阅,点击上方按钮添加第一个订阅
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {feeds.map((feed) => (
            <Card key={feed.id}>
              <CardContent className="py-4">
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <h3 className="text-lg font-semibold dark:text-white">{feed.name}</h3>
                    <p className="text-sm text-gray-500 dark:text-gray-400 mt-1">
                      {feed.category && <span className="mr-4">分类: {feed.category}</span>}
                      <span>论文数: {feed.recent_papers_count}</span>
                      {feed.last_fetched_at && (
                        <span className="ml-4">
                          最后抓取: {formatDate(feed.last_fetched_at)}
                        </span>
                      )}
                    </p>
                    <p className="text-xs text-gray-400 mt-1 truncate max-w-xl">{feed.url}</p>
                  </div>
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleFetch(feed.id)}
                    >
                      <RefreshCw className="w-4 h-4" />
                    </Button>
                    <Button
                      size="sm"
                      variant="destructive"
                      onClick={() => handleDeleteFeed(feed.id)}
                    >
                      <Trash2 className="w-4 h-4" />
                    </Button>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  )
}
