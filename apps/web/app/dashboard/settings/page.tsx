'use client'

import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default function SettingsPage() {
  return (
    <div>
      <h1 className="text-3xl font-bold text-gray-900 dark:text-white mb-6">设置</h1>
      <Card>
        <CardContent className="py-8 text-center text-gray-500 dark:text-gray-400">
          设置页面正在开发中...
          <br />
          将包括:AI 模型配置、通知设置、账户管理等
        </CardContent>
      </Card>
    </div>
  )
}
