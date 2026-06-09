<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { ChatDotRound, Close, Refresh, QuestionFilled } from '@element-plus/icons-vue'
import { reservationApi } from '../../student/api'
import { assistantApi } from '../api'
import { useAuthStore } from '../../auth/store'

const auth = useAuthStore()
const isOpen = ref(false)
const isMinimized = ref(false)
const messages = ref<Array<{ role: 'user' | 'assistant' | 'system'; content: string; timestamp: Date }>>([])
const inputMessage = ref('')
const loading = ref(false)
const chatContainer = ref<HTMLElement>()

// 快捷问题
const quickQuestions = [
  { text: '如何预约座位？', category: 'guide' },
  { text: '我的信用分是多少？', category: 'personal' },
  { text: '今天有哪些可用座位？', category: 'reservation' },
  { text: '如何签到？', category: 'guide' },
  { text: '违约会怎样？', category: 'guide' },
  { text: '推荐靠窗的座位', category: 'reservation' },
]

// 系统指导知识库
const guideKnowledge = {
  '如何预约座位': '预约座位很简单：\n1. 点击左侧"座位查询"菜单\n2. 选择日期、开始时间、结束时间\n3. 可选择"靠近插座"或"靠窗座位"筛选\n4. 点击"查询座位"查看可用座位\n5. 点击座位卡片上的"预约"按钮即可完成预约\n\n注意：单次预约不能超过4小时，且信用分需≥60分。',
  '如何签到': '签到流程：\n1. 点击左侧"预约签到"菜单\n2. 选择要签到的预约\n3. 输入管理员提供的6位签到码（或扫描二维码）\n4. 点击"提交签到"完成\n\n提示：签到时间窗口为预约开始前15分钟至开始后15分钟。',
  '违约会怎样': '违约后果：\n• 扣除10分信用分\n• 信用分低于60分将无法预约\n• 违约记录会被管理员查看\n\n如何避免违约：\n• 预约后按时到达并签到\n• 如无法到达，请提前取消预约\n• 关注系统通知提醒',
  '信用分规则': '信用分制度：\n• 初始分数：100分\n• 违约扣分：每次扣10分\n• 预约限制：低于60分无法预约\n• 分数范围：0-100分\n\n当前您的信用分：' + (auth.creditScore || 100) + '分',
}

// 初始化欢迎消息
onMounted(() => {
  const hour = new Date().getHours()
  let greeting = '早上好'
  if (hour >= 12 && hour < 18) greeting = '下午好'
  else if (hour >= 18) greeting = '晚上好'

  messages.value.push({
    role: 'system',
    content: `${greeting}，${auth.realName}！我是您的智能助手小座 🎓\n\n我可以帮您：\n• 查询和预约座位\n• 解答系统使用问题\n• 提供个性化建议\n\n有什么我可以帮您的吗？`,
    timestamp: new Date(),
  })
})

// 切换对话框
function toggleChat() {
  isOpen.value = !isOpen.value
  if (isOpen.value && isMinimized.value) {
    isMinimized.value = false
  }
}

// 最小化
function minimize() {
  isMinimized.value = true
}

// 关闭
function closeChat() {
  isOpen.value = false
  isMinimized.value = false
}

// 清空对话
function clearChat() {
  messages.value = []
  ElMessage.success('对话已清空')
}

// 滚动到底部
async function scrollToBottom() {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

// 发送消息
async function sendMessage(text?: string) {
  const messageText = text || inputMessage.value.trim()
  if (!messageText) return

  // 添加用户消息
  messages.value.push({
    role: 'user',
    content: messageText,
    timestamp: new Date(),
  })
  inputMessage.value = ''
  await scrollToBottom()

  loading.value = true

  try {
    // 先检查是否是系统指导问题
    const guideResponse = handleGuideQuestion(messageText)
    if (guideResponse) {
      messages.value.push({
        role: 'assistant',
        content: guideResponse,
        timestamp: new Date(),
      })
      await scrollToBottom()
      return
    }

    // 检查是否是个人信息查询
    const personalResponse = await handlePersonalQuery(messageText)
    if (personalResponse) {
      messages.value.push({
        role: 'assistant',
        content: personalResponse,
        timestamp: new Date(),
      })
      await scrollToBottom()
      return
    }

    // 调用智能助手 API
    const result = await assistantApi.assistantChat(auth.token, messageText)

    let responseText = result.reply

    // 如果有座位推荐
    if (result.seats && result.seats.length > 0) {
      responseText += '\n\n为您找到以下座位：\n'
      result.seats.slice(0, 3).forEach((seat, index) => {
        responseText += `\n${index + 1}. ${seat.roomName} - ${seat.seatNo}`
        if (seat.nearPower) responseText += ' 🔌'
        if (seat.nearWindow) responseText += ' 🪟'
      })
      responseText += '\n\n💡 点击左侧"座位查询"可查看详情并预约'
    }

    // 如果有预约记录
    if (result.reservations && result.reservations.length > 0) {
      responseText += '\n\n您的预约记录：\n'
      result.reservations.forEach((res, index) => {
        responseText += `\n${index + 1}. ${res.roomName} - ${res.seatNo} (${res.status})`
      })
    }

    messages.value.push({
      role: 'assistant',
      content: responseText,
      timestamp: new Date(),
    })
  } catch (err) {
    messages.value.push({
      role: 'assistant',
      content: '抱歉，我遇到了一些问题。请稍后再试或联系管理员。\n\n错误信息：' + (err instanceof Error ? err.message : '未知错误'),
      timestamp: new Date(),
    })
  } finally {
    loading.value = false
    await scrollToBottom()
  }
}

// 处理系统指导问题
function handleGuideQuestion(question: string): string | null {
  for (const [key, answer] of Object.entries(guideKnowledge)) {
    if (question.includes(key) || key.includes(question)) {
      return answer
    }
  }

  // 关键词匹配
  if (question.includes('预约') && (question.includes('如何') || question.includes('怎么'))) {
    return guideKnowledge['如何预约座位']
  }
  if (question.includes('签到') && (question.includes('如何') || question.includes('怎么'))) {
    return guideKnowledge['如何签到']
  }
  if (question.includes('违约') || question.includes('扣分')) {
    return guideKnowledge['违约会怎样']
  }
  if (question.includes('信用分') && (question.includes('规则') || question.includes('制度'))) {
    return guideKnowledge['信用分规则']
  }

  return null
}

// 处理个人信息查询
async function handlePersonalQuery(question: string): Promise<string | null> {
  if (question.includes('信用分') && (question.includes('我的') || question.includes('多少'))) {
    const score = auth.creditScore || 100
    let status = '优秀'
    if (score < 60) status = '较低，请注意'
    else if (score < 80) status = '良好'

    return `您当前的信用分是 ${score} 分（${status}）\n\n${score >= 60 ? '✅ 可以正常预约座位' : '⚠️ 信用分不足60分，暂时无法预约'}\n\n信用分规则：\n• 初始100分\n• 违约扣10分\n• 低于60分无法预约`
  }

  if (question.includes('我的预约') || question.includes('当前预约')) {
    try {
      const reservations = await reservationApi.currentReservations(auth.token)
      if (reservations.length === 0) {
        return '您当前没有待签到的预约。\n\n💡 点击左侧"座位查询"可以预约新座位'
      }

      let response = `您当前有 ${reservations.length} 个预约：\n`
      reservations.forEach((res, index) => {
        response += `\n${index + 1}. ${res.roomName} - ${res.seatNo}`
        response += `\n   时间：${new Date(res.startTime).toLocaleString()} - ${new Date(res.endTime).toLocaleTimeString()}`
        response += `\n   状态：${res.status === 'PENDING_SIGN_IN' ? '待签到' : res.status}`
      })
      return response
    } catch (err) {
      return null
    }
  }

  return null
}

// 快捷问题点击
function handleQuickQuestion(question: string) {
  sendMessage(question)
}

// 格式化时间
function formatTime(date: Date): string {
  const now = new Date()
  const diff = now.getTime() - date.getTime()

  if (diff < 60000) return '刚刚'
  if (diff < 3600000) return `${Math.floor(diff / 60000)}分钟前`
  if (diff < 86400000) return `${Math.floor(diff / 3600000)}小时前`
  return date.toLocaleTimeString()
}
</script>

<template>
  <!-- 悬浮球 -->
  <div class="assistant-float-button" @click="toggleChat" v-show="!isOpen">
    <el-badge :value="messages.length > 1 ? '!' : ''" :hidden="messages.length <= 1">
      <el-icon :size="28" color="#fff">
        <ChatDotRound />
      </el-icon>
    </el-badge>
    <div class="float-button-text">小座助手</div>
  </div>

  <!-- 对话框 -->
  <transition name="slide-fade">
    <div v-show="isOpen" class="assistant-chat-window" :class="{ minimized: isMinimized }">
      <!-- 标题栏 -->
      <div class="chat-header">
        <div class="header-left">
          <el-icon :size="20" color="#409eff"><ChatDotRound /></el-icon>
          <span class="header-title">小座智能助手</span>
          <el-tag size="small" type="success">在线</el-tag>
        </div>
        <div class="header-actions">
          <el-button text @click="clearChat" :icon="Refresh" title="清空对话" />
          <el-button text @click="minimize" title="最小化">—</el-button>
          <el-button text @click="closeChat" :icon="Close" title="关闭" />
        </div>
      </div>

      <!-- 对话内容 -->
      <div v-show="!isMinimized" class="chat-body">
        <div ref="chatContainer" class="chat-messages">
          <div
            v-for="(msg, index) in messages"
            :key="index"
            class="message-item"
            :class="msg.role"
          >
            <div class="message-avatar">
              <el-icon v-if="msg.role === 'user'" :size="24">👤</el-icon>
              <el-icon v-else-if="msg.role === 'assistant'" :size="24">🤖</el-icon>
              <el-icon v-else :size="24">ℹ️</el-icon>
            </div>
            <div class="message-content">
              <div class="message-text">{{ msg.content }}</div>
              <div class="message-time">{{ formatTime(msg.timestamp) }}</div>
            </div>
          </div>

          <div v-if="loading" class="message-item assistant">
            <div class="message-avatar">🤖</div>
            <div class="message-content">
              <div class="message-text loading-text">
                <span class="loading-icon">
                  <span></span><span></span><span></span>
                </span>
                <span class="loading-message">正在思考中...</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 快捷问题 -->
        <div class="quick-questions" v-if="messages.length <= 1">
          <div class="quick-title">
            <el-icon><QuestionFilled /></el-icon>
            常见问题
          </div>
          <div class="quick-buttons">
            <el-button
              v-for="q in quickQuestions"
              :key="q.text"
              size="small"
              plain
              @click="handleQuickQuestion(q.text)"
            >
              {{ q.text }}
            </el-button>
          </div>
        </div>

        <!-- 输入框 -->
        <div class="chat-input">
          <el-input
            v-model="inputMessage"
            placeholder="输入消息，按回车发送..."
            @keyup.enter="sendMessage()"
            :disabled="loading"
          >
            <template #append>
              <el-button
                type="primary"
                @click="sendMessage()"
                :loading="loading"
                :disabled="!inputMessage.trim()"
              >
                发送
              </el-button>
            </template>
          </el-input>
        </div>
      </div>
    </div>
  </transition>
</template>

<style scoped>
/* 悬浮球 */
.assistant-float-button {
  position: fixed;
  right: 24px;
  bottom: 24px;
  width: 64px;
  height: 64px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 50%;
  box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  cursor: pointer;
  transition: all 0.3s ease;
  z-index: 1000;
}

.assistant-float-button:hover {
  transform: scale(1.1);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.6);
}

.float-button-text {
  font-size: 10px;
  color: #fff;
  margin-top: 2px;
  font-weight: 500;
}

/* 对话框 */
.assistant-chat-window {
  position: fixed;
  right: 24px;
  bottom: 24px;
  width: 400px;
  height: 600px;
  background: #fff;
  border-radius: 16px;
  box-shadow: 0 8px 32px rgba(0, 0, 0, 0.12);
  display: flex;
  flex-direction: column;
  z-index: 1001;
  overflow: hidden;
}

.assistant-chat-window.minimized {
  height: 56px;
}

/* 标题栏 */
.chat-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-title {
  font-weight: 600;
  font-size: 16px;
}

.header-actions {
  display: flex;
  gap: 4px;
}

.header-actions .el-button {
  color: #fff;
}

/* 对话内容 */
.chat-body {
  flex: 1;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.chat-messages {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.message-item {
  display: flex;
  gap: 12px;
  animation: fadeIn 0.3s ease;
}

.message-item.user {
  flex-direction: row-reverse;
}

.message-avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 24px;
}

.message-content {
  max-width: 70%;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.message-item.user .message-content {
  align-items: flex-end;
}

.message-text {
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.6;
  word-wrap: break-word;
  white-space: pre-wrap;
}

.message-item.system .message-text {
  background: #f0f9ff;
  color: #0369a1;
  border: 1px solid #bae6fd;
}

.message-item.assistant .message-text {
  background: #f3f4f6;
  color: #1f2937;
}

.message-item.user .message-text {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: #fff;
}

.message-time {
  font-size: 11px;
  color: #9ca3af;
  padding: 0 4px;
}

/* 加载状态 */
.loading-text {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 16px !important;
}

.loading-icon {
  display: flex;
  gap: 4px;
}

.loading-icon span {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #667eea;
  animation: typing 1.4s infinite;
}

.loading-icon span:nth-child(2) {
  animation-delay: 0.2s;
}

.loading-icon span:nth-child(3) {
  animation-delay: 0.4s;
}

.loading-message {
  color: #667eea;
  font-size: 14px;
  font-weight: 500;
}

@keyframes typing {
  0%, 60%, 100% {
    transform: translateY(0);
  }
  30% {
    transform: translateY(-10px);
  }
}

/* 快捷问题 */
.quick-questions {
  padding: 16px;
  border-top: 1px solid #e5e7eb;
  background: #f9fafb;
}

.quick-title {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: #6b7280;
  margin-bottom: 12px;
  font-weight: 500;
}

.quick-buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

/* 输入框 */
.chat-input {
  padding: 16px;
  border-top: 1px solid #e5e7eb;
  background: #fff;
}

/* 动画 */
.slide-fade-enter-active {
  transition: all 0.3s ease;
}

.slide-fade-leave-active {
  transition: all 0.2s ease;
}

.slide-fade-enter-from,
.slide-fade-leave-to {
  transform: translateY(20px);
  opacity: 0;
}

@keyframes fadeIn {
  from {
    opacity: 0;
    transform: translateY(10px);
  }
  to {
    opacity: 1;
    transform: translateY(0);
  }
}

/* 移动端适配 */
@media (max-width: 768px) {
  .assistant-chat-window {
    right: 12px;
    bottom: 12px;
    width: calc(100vw - 24px);
    max-width: 400px;
    height: 500px;
  }

  .assistant-float-button {
    right: 16px;
    bottom: 16px;
    width: 56px;
    height: 56px;
  }
}
</style>
