'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import Link from 'next/link'
import { useAuthStore } from '@/lib/store'
import { Button } from '@/components/ui/button'

export default function HomePage() {
  const router = useRouter()
  const isAuthenticated = useAuthStore((state) => state.isAuthenticated)

  useEffect(() => {
    if (isAuthenticated) {
      router.push('/dashboard')
    }
  }, [isAuthenticated, router])

  return (
    <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-blue-50 to-indigo-100 dark:from-gray-900 dark:to-gray-800">
      <div className="max-w-4xl mx-auto px-4 text-center">
        <h1 className="text-5xl font-bold text-gray-900 dark:text-white mb-6">
          {process.env.NEXT_PUBLIC_APP_NAME || '期刊RSS追踪'}
        </h1>
        <p className="text-xl text-gray-600 dark:text-gray-300 mb-8">
          追踪最新期刊论文,AI 智能摘要与对话检索
        </p>
        <div className="flex gap-4 justify-center">
          <Button asChild size="lg">
            <Link href="/auth/login">登录</Link>
          </Button>
          <Button asChild size="lg" variant="outline">
            <Link href="/auth/register">注册</Link>
          </Button>
        </div>
        <div className="mt-16 grid grid-cols-1 md:grid-cols-3 gap-8">
          <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow-md">
            <div className="text-3xl mb-4">📚</div>
            <h3 className="text-lg font-semibold mb-2 dark:text-white">RSS 订阅</h3>
            <p className="text-gray-600 dark:text-gray-300">订阅您关注的期刊,自动获取最新论文</p>
          </div>
          <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow-md">
            <div className="text-3xl mb-4">🤖</div>
            <h3 className="text-lg font-semibold mb-2 dark:text-white">AI 摘要</h3>
            <p className="text-gray-600 dark:text-gray-300">AI 自动生成结构化摘要,快速了解论文要点</p>
          </div>
          <div className="bg-white dark:bg-gray-800 p-6 rounded-lg shadow-md">
            <div className="text-3xl mb-4">💬</div>
            <h3 className="text-lg font-semibold mb-2 dark:text-white">智能对话</h3>
            <p className="text-gray-600 dark:text-gray-300">基于 RAG 的对话式检索,从论文中找到答案</p>
          </div>
        </div>
      </div>
    </div>
  )
}
