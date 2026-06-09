import type { ApiEnvelope } from './types'

type RequestOptions = {
  method?: string
  token?: string
  query?: Record<string, string | number | boolean | undefined>
  body?: unknown
}

// 请求管理器：自动取消重复请求
const pendingRequests = new Map<string, AbortController>()

export function resolveApiBaseUrl(envValue?: string): string {
  if (envValue && envValue.trim()) {
    return envValue
  }
  if (typeof window !== 'undefined' && window.location.origin) {
    return window.location.origin
  }
  return 'http://localhost:8000'
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const baseUrl = resolveApiBaseUrl(import.meta.env.VITE_API_BASE_URL)
  const url = new URL(path, baseUrl)
  if (options.query) {
    Object.entries(options.query).forEach(([key, value]) => {
      if (value !== undefined && value !== '') {
        url.searchParams.set(key, String(value))
      }
    })
  }

  // 生成请求唯一标识
  const requestKey = `${options.method ?? 'GET'}:${url.pathname}${url.search}`

  // 取消同一路径的旧请求
  const oldController = pendingRequests.get(requestKey)
  if (oldController) {
    oldController.abort()
  }

  // 创建新的 AbortController
  const controller = new AbortController()
  pendingRequests.set(requestKey, controller)

  try {
    const response = await fetch(url, {
      method: options.method ?? 'GET',
      headers: {
        'Content-Type': 'application/json',
        ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      },
      body: options.body ? JSON.stringify(options.body) : undefined,
      signal: controller.signal,
    })

    // 请求完成，从管理器中移除
    pendingRequests.delete(requestKey)

    const payload = (await response.json()) as ApiEnvelope<T>

    // 处理业务错误码
    if (payload.code === 1001) {
      throw new Error('登录已过期，请重新登录')
    }
    // 处理 HTTP 状态码
    if (response.status === 401) {
      throw new Error(payload.message || '登录已过期，请重新登录')
    }
    if (response.status === 403) {
      throw new Error(payload.message || '没有权限执行此操作')
    }
    if (response.status >= 500) {
      throw new Error('服务器错误，请稍后重试')
    }

    if (!response.ok || payload.code !== 0) {
      throw new Error(payload.message || '请求失败')
    }
    return payload.data
  } catch (err) {
    // 请求失败，从管理器中移除
    pendingRequests.delete(requestKey)

    if (err instanceof Error) {
      // 忽略被取消的请求错误
      if (err.name === 'AbortError') {
        throw new Error('请求已取消')
      }
      if (err.name === 'TimeoutError' || err.message.includes('timeout')) {
        throw new Error('请求超时，请稍后重试')
      }
      if (err.message === 'Failed to fetch') {
        throw new Error('网络连接失败，请检查后端服务是否正常')
      }
      throw err
    }
    throw new Error('服务器内部错误，请稍后重试')
  }
}
