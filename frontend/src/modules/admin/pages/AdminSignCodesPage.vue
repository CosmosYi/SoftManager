<script setup lang="ts">
import { ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import QRCode from 'qrcode'
import { adminApi } from '../api'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { formatDateInput } from '../../../shared/utils/date'
import { useAuthStore } from '../../auth/store'

const auth = useAuthStore()
const form = ref({
  roomId: 10,
  date: formatDateInput(new Date()),
})
const signCode = ref('')
const qrCodeUrl = ref('')

async function generateCode() {
  try {
    const result = await adminApi.generateSignCode(auth.token, form.value.roomId, form.value.date)
    signCode.value = result.code
    ElMessage.success('签到码生成成功')

    // 生成二维码
    await generateQRCode(result.code)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '生成失败')
  }
}

async function generateQRCode(code: string) {
  try {
    // 生成二维码图片 URL
    qrCodeUrl.value = await QRCode.toDataURL(code, {
      width: 300,
      margin: 2,
      color: {
        dark: '#000000',
        light: '#FFFFFF'
      }
    })
  } catch (err) {
    console.error('二维码生成失败', err)
  }
}

// 监听签到码变化，自动生成二维码
watch(signCode, (newCode) => {
  if (newCode) {
    generateQRCode(newCode)
  }
})
</script>

<template>
  <div class="page">
    <PageHeader
      title="签到码管理"
      description="为指定自习室生成当日签到码，学生可扫描二维码或输入数字码完成签到。"
    />

    <el-card shadow="never" style="margin-bottom: 24px;">
      <el-form :model="form" label-width="100px">
        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="自习室 ID">
              <el-input-number
                v-model="form.roomId"
                :min="1"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="日期">
              <el-date-picker
                v-model="form.date"
                type="date"
                placeholder="选择日期"
                format="YYYY-MM-DD"
                value-format="YYYY-MM-DD"
                style="width: 100%;"
              />
            </el-form-item>
          </el-col>
        </el-row>
        <el-form-item>
          <el-button type="primary" @click="generateCode">
            生成签到码
          </el-button>
        </el-form-item>
      </el-form>
    </el-card>

    <el-card v-if="signCode" shadow="never">
      <div style="text-align: center;">
        <h2 style="margin-bottom: 24px;">当前签到码</h2>

        <!-- 二维码显示 -->
        <div style="margin-bottom: 24px;">
          <img
            v-if="qrCodeUrl"
            :src="qrCodeUrl"
            alt="签到二维码"
            style="border: 2px solid #e0e0e0; border-radius: 8px; padding: 16px;"
          />
        </div>

        <!-- 数字码显示 -->
        <div style="margin-bottom: 16px;">
          <el-tag size="large" type="success" style="font-size: 32px; padding: 16px 32px;">
            {{ signCode }}
          </el-tag>
        </div>

        <p style="color: #666; margin-top: 16px;">
          学生可扫描二维码或手动输入 6 位数字码完成签到
        </p>
      </div>
    </el-card>
  </div>
</template>

<style scoped>
.page {
  padding: 24px;
}
</style>
