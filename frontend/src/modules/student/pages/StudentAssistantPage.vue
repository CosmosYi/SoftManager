<script setup lang="ts">
import { ref } from 'vue'

import { assistantApi } from '../../assistant/api'
import type { AgentConfirmationPayload } from '../../../shared/types/api'
import { useAuthStore } from '../../auth/store'

type SeatCandidate = {
  seatId: number
  seatNo: string
  roomId: number
  roomName: string
  nearPower: boolean
  nearWindow: boolean
  startTime: string
  endTime: string
}

type ReservationResult = {
  reservationId: number
  seatId: number
  status: string
}

type ChatResult = {
  intent: string
  reply: string
  seats?: SeatCandidate[]
}

type AgentResult = {
  intent: string
  reply: string
  parsed?: {
    date: string
    startTime: string
    endTime: string
    nearPower: boolean
    nearWindow: boolean
  }
  candidates?: SeatCandidate[]
  recommendedSeat?: SeatCandidate
  confirmationRequired: boolean
  autoConfirmed: boolean
  confirmationPayload?: AgentConfirmationPayload
  reservation?: ReservationResult | null
}

const auth = useAuthStore()

const chatMessage = ref('今天晚上还有空座吗')
const agentMessage = ref('帮我明天晚上约一个有插座的靠窗座位')
const autoConfirm = ref(false)
const chatResult = ref<ChatResult | null>(null)
const agentResult = ref<AgentResult | null>(null)
const error = ref('')
const success = ref('')
const chatSubmitting = ref(false)
const agentSubmitting = ref(false)
const confirming = ref(false)

async function submitChat() {
  if (chatSubmitting.value) return
  error.value = ''
  success.value = ''
  chatSubmitting.value = true
  try {
    chatResult.value = (await assistantApi.assistantChat(auth.token, chatMessage.value)) as ChatResult
  } catch (err) {
    error.value = err instanceof Error ? err.message : '查询失败'
  } finally {
    chatSubmitting.value = false
  }
}

async function buildAgentPlan() {
  if (agentSubmitting.value) return
  error.value = ''
  success.value = ''
  agentSubmitting.value = true
  try {
    agentResult.value = (await assistantApi.agentReservePreview(
      auth.token,
      agentMessage.value,
      autoConfirm.value,
    )) as AgentResult
    if (agentResult.value?.autoConfirmed && agentResult.value?.reservation) {
      success.value = `已自动预约，预约编号 ${String(agentResult.value.reservation.reservationId)}`
    }
  } catch (err) {
    agentResult.value = null
    error.value = err instanceof Error ? err.message : '生成预约方案失败'
  } finally {
    agentSubmitting.value = false
  }
}

async function confirmAgentReservation() {
  if (!agentResult.value?.confirmationPayload) return
  error.value = ''
  success.value = ''
  confirming.value = true
  try {
    const reservation = (await assistantApi.agentReserveConfirm(
      auth.token,
      agentResult.value.confirmationPayload as AgentConfirmationPayload,
    )) as ReservationResult
    success.value = `预约成功，预约编号 ${String(reservation.reservationId)}`
    agentResult.value = {
      ...agentResult.value,
      autoConfirmed: true,
      confirmationRequired: false,
      reservation,
    }
  } catch (err) {
    error.value = err instanceof Error ? err.message : '确认预约失败'
  } finally {
    confirming.value = false
  }
}
</script>

<template>
  <div class="page">
    <div class="page-header">
      <div>
        <h2>智能助手</h2>
        <p>支持自然语言查询和 Agent 自动预约。默认先给方案，确认后下单。</p>
      </div>
    </div>

    <section class="panel">
      <h3>智能问答</h3>
      <div class="form-grid">
        <label class="field">
          <span>问题</span>
          <input v-model="chatMessage" :disabled="chatSubmitting" />
        </label>
      </div>
      <p class="hint-text">问答与推荐均按系统时间解析，相对时间请以上方系统时间为准。</p>
      <p v-if="chatSubmitting" class="status-hint">
        <span class="status-spinner" aria-hidden="true"></span>
        <span>智能助手正在处理中...</span>
      </p>
      <div class="button-row">
        <button class="primary-button" :disabled="chatSubmitting" @click="submitChat">
          {{ chatSubmitting ? '发送中...' : '发送问题' }}
        </button>
      </div>
    </section>

    <section class="panel">
      <h3>Agent 自动预约</h3>
      <div class="form-grid">
        <label class="field">
          <span>预约指令</span>
          <input v-model="agentMessage" :disabled="agentSubmitting" />
        </label>
        <label class="field-check">
          <input v-model="autoConfirm" type="checkbox" :disabled="agentSubmitting" />
          <span>符合条件时自动下单</span>
        </label>
      </div>
      <p v-if="agentSubmitting" class="status-hint">
        <span class="status-spinner" aria-hidden="true"></span>
        <span>正在生成预约方案...</span>
      </p>
      <div class="button-row">
        <button class="primary-button" :disabled="agentSubmitting" @click="buildAgentPlan">
          {{ agentSubmitting ? '生成中...' : '生成方案' }}
        </button>
        <button
          v-if="agentResult?.confirmationRequired"
          class="secondary-button"
          :disabled="confirming || agentSubmitting"
          @click="confirmAgentReservation"
        >
          {{ confirming ? '确认中...' : '确认预约' }}
        </button>
      </div>
    </section>

    <div v-if="error" class="error-box">{{ error }}</div>
    <p v-if="success" class="status-pill">{{ success }}</p>

    <section v-if="chatResult" class="panel">
      <h3>问答结果</h3>
      <div class="meta">
        <span>意图：{{ chatResult.intent }}</span>
        <span>回复：{{ chatResult.reply }}</span>
      </div>

      <template v-if="Array.isArray(chatResult.seats)">
        <table class="table" style="margin-top: 16px">
          <thead>
            <tr>
              <th>座位</th>
              <th>自习室</th>
              <th>插座</th>
              <th>靠窗</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in chatResult.seats" :key="String(item.seatId)">
              <td>{{ item.seatNo }}</td>
              <td>{{ item.roomName }}</td>
              <td>{{ item.nearPower ? '是' : '否' }}</td>
              <td>{{ item.nearWindow ? '是' : '否' }}</td>
            </tr>
          </tbody>
        </table>
      </template>
    </section>

    <section v-if="agentResult" class="panel">
      <h3>预约方案</h3>
      <div class="meta">
        <span>意图：{{ agentResult.intent }}</span>
        <span>回复：{{ agentResult.reply }}</span>
        <span>日期：{{ agentResult.parsed?.date }}</span>
        <span>时间：{{ agentResult.parsed?.startTime }} - {{ agentResult.parsed?.endTime }}</span>
        <span>是否自动下单：{{ agentResult.autoConfirmed ? '是' : '否' }}</span>
      </div>

      <div v-if="agentResult.recommendedSeat" class="meta" style="margin-top: 16px">
        <h3>推荐方案</h3>
        <span>座位：{{ agentResult.recommendedSeat.seatNo }}</span>
        <span>自习室：{{ agentResult.recommendedSeat.roomName }}</span>
        <span>插座：{{ agentResult.recommendedSeat.nearPower ? '是' : '否' }}</span>
        <span>靠窗：{{ agentResult.recommendedSeat.nearWindow ? '是' : '否' }}</span>
      </div>

      <template v-if="Array.isArray(agentResult.candidates)">
        <h3 style="margin-top: 16px">候选方案</h3>
        <table class="table">
          <thead>
            <tr>
              <th>座位</th>
              <th>自习室</th>
              <th>插座</th>
              <th>靠窗</th>
              <th>时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in agentResult.candidates" :key="String(item.seatId)">
              <td>{{ item.seatNo }}</td>
              <td>{{ item.roomName }}</td>
              <td>{{ item.nearPower ? '是' : '否' }}</td>
              <td>{{ item.nearWindow ? '是' : '否' }}</td>
              <td>{{ item.startTime }} ~ {{ item.endTime }}</td>
            </tr>
          </tbody>
        </table>
      </template>

      <div v-if="agentResult.reservation" class="meta" style="margin-top: 16px">
        <h3>已生成预约</h3>
        <span>预约编号：{{ agentResult.reservation.reservationId }}</span>
        <span>座位：{{ agentResult.reservation.seatId }}</span>
        <span>状态：{{ agentResult.reservation.status }}</span>
      </div>
    </section>
  </div>
</template>

<style scoped>
.hint-text {
  margin: 12px 0 0;
  color: #6b7280;
  font-size: 13px;
}
</style>

<style scoped>
.status-hint {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  margin: 12px 0 0;
  color: #475569;
  font-size: 14px;
}

.status-spinner {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(71, 85, 105, 0.2);
  border-top-color: #2563eb;
  border-radius: 50%;
  animation: status-spin 0.8s linear infinite;
  flex-shrink: 0;
}

@keyframes status-spin {
  from {
    transform: rotate(0deg);
  }

  to {
    transform: rotate(360deg);
  }
}
</style>
