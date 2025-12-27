'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function ChatPage() {
  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-6">AI 对话</h1>
      <Card>
        <CardContent className="py-8 text-center text-gray-500 dark:text-gray-400">
          AI 对话功能正在开发中...
          <br />
          敬请期待:基于 RAG 的智能检索和对话式问答
        </CardContent>
      </Card>
    </div>
  )
}
