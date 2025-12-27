'use client'

import { useEffect, useState } from 'react'
import { api } from '@/lib/api-client'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'
import { formatDate } from '@/lib/utils'
import { ExternalLink, Star, StarOff } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'

interface Paper {
  id: string
  title: string
  link: string
  authors: string[] | null
  abstract: string | null
  published_date: string | null
  is_favorite: boolean
  is_read: boolean
  journal_name: string | null
}

export default function PapersPage() {
  const [papers, setPapers] = useState<Paper[]>([])
  const [loading, setLoading] = useState(true)
  const [page, setPage] = useState(1)
  const [total, setTotal] = useState(0)
  const [search, setSearch] = useState('')

  useEffect(() => {
    loadPapers()
  }, [page, search])

  const loadPapers = async () => {
    setLoading(true)
    try {
      const data = await api.listPapers({
        page,
        size: 20,
        search: search || undefined,
      })
      setPapers(data.items)
      setTotal(data.total)
    } catch (error) {
      console.error('Failed to load papers:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleToggleFavorite = async (paperId: string, isFavorite: boolean) => {
    try {
      await api.updatePaper(paperId, { is_favorite: !isFavorite })
      loadPapers()
    } catch (error) {
      console.error('Failed to update paper:', error)
    }
  }

  const handleToggleRead = async (paperId: string, isRead: boolean) => {
    try {
      await api.updatePaper(paperId, { is_read: !isRead })
      loadPapers()
    } catch (error) {
      console.error('Failed to update paper:', error)
    }
  }

  return (
    <div>
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white">论文列表</h1>
        <div className="flex gap-2">
          <Input
            placeholder="搜索论文..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value)
              setPage(1)
            }}
            className="w-64"
          />
        </div>
      </div>

      {loading ? (
        <p className="text-gray-600 dark:text-gray-300">加载中...</p>
      ) : papers.length === 0 ? (
        <Card>
          <CardContent className="py-8 text-center text-gray-500 dark:text-gray-400">
            {search ? '没有找到匹配的论文' : '还没有论文,添加 RSS 订阅后系统会自动抓取'}
          </CardContent>
        </Card>
      ) : (
        <>
          <div className="space-y-4">
            {papers.map((paper) => (
              <Card key={paper.id} className={!paper.is_read ? 'border-l-4 border-l-primary' : ''}>
                <CardContent className="py-4">
                  <div className="flex items-start justify-between">
                    <div className="flex-1">
                      <h3 className={`text-lg font-semibold dark:text-white ${!paper.is_read ? 'font-bold' : ''}`}>
                        {paper.title}
                      </h3>
                      <div className="flex flex-wrap gap-2 mt-2 text-sm text-gray-500 dark:text-gray-400">
                        {paper.journal_name && (
                          <span className="bg-gray-100 dark:bg-gray-700 px-2 py-1 rounded">
                            {paper.journal_name}
                          </span>
                        )}
                        {paper.published_date && (
                          <span>{formatDate(paper.published_date)}</span>
                        )}
                        {paper.authors && paper.authors.length > 0 && (
                          <span>{paper.authors.slice(0, 3).join(', ')}
                            {paper.authors.length > 3 && ' 等'}
                          </span>
                        )}
                      </div>
                      {paper.abstract && (
                        <p className="text-sm text-gray-600 dark:text-gray-300 mt-2 line-clamp-3">
                          {paper.abstract}
                        </p>
                      )}
                    </div>
                    <div className="flex flex-col gap-2 ml-4">
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={() => handleToggleFavorite(paper.id, paper.is_favorite)}
                      >
                        {paper.is_favorite ? <Star className="w-4 h-4 fill-yellow-400 text-yellow-400" /> : <StarOff className="w-4 h-4" />}
                      </Button>
                      <a
                        href={paper.link}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        <Button size="sm" variant="ghost">
                          <ExternalLink className="w-4 h-4" />
                        </Button>
                      </a>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => handleToggleRead(paper.id, paper.is_read)}
                      >
                        {paper.is_read ? '标为未读' : '标为已读'}
                      </Button>
                    </div>
                  </div>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* 分页 */}
          {total > 20 && (
            <div className="flex justify-center gap-2 mt-6">
              <Button
                onClick={() => setPage(p => Math.max(1, p - 1))}
                disabled={page === 1}
                variant="outline"
              >
                上一页
              </Button>
              <span className="flex items-center px-4 text-sm dark:text-white">
                第 {page} 页 / 共 {Math.ceil(total / 20)} 页
              </span>
              <Button
                onClick={() => setPage(p => p + 1)}
                disabled={page >= Math.ceil(total / 20)}
                variant="outline"
              >
                下一页
              </Button>
            </div>
          )}
        </>
      )}
    </div>
  )
}
