import { computed, onBeforeUnmount, onMounted, ref } from 'vue'

import { systemApi } from '../api/system'

function toParts(date: Date, timezone: string) {
  const formatter = new Intl.DateTimeFormat('zh-CN', {
    timeZone: timezone,
    year: 'numeric',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  })

  return Object.fromEntries(
    formatter
      .formatToParts(date)
      .filter((item) => item.type !== 'literal')
      .map((item) => [item.type, item.value]),
  )
}

export function formatSystemDateTime(date: Date, timezone: string): string {
  const parts = toParts(date, timezone)
  return `${parts.year}-${parts.month}-${parts.day} ${parts.hour}:${parts.minute}:${parts.second}`
}

export function useSystemClock() {
  const timezone = ref('Asia/Shanghai')
  const currentTime = ref(new Date())
  const ready = ref(false)

  let anchorServerMs = Date.now()
  let anchorClientMs = Date.now()
  let timer: ReturnType<typeof setInterval> | null = null

  async function syncWithServer() {
    try {
      const snapshot = await systemApi.systemTime()
      timezone.value = snapshot.timezone
      anchorServerMs = Date.parse(snapshot.currentTime)
      anchorClientMs = Date.now()
      currentTime.value = new Date(anchorServerMs)
    } catch {
      anchorServerMs = Date.now()
      anchorClientMs = Date.now()
      currentTime.value = new Date(anchorServerMs)
    } finally {
      ready.value = true
    }
  }

  function tick() {
    currentTime.value = new Date(anchorServerMs + (Date.now() - anchorClientMs))
  }

  onMounted(async () => {
    await syncWithServer()
    timer = setInterval(tick, 1000)
  })

  onBeforeUnmount(() => {
    if (timer) {
      clearInterval(timer)
      timer = null
    }
  })

  const formattedCurrentTime = computed(() => formatSystemDateTime(currentTime.value, timezone.value))

  return {
    timezone,
    currentTime,
    formattedCurrentTime,
    ready,
  }
}
