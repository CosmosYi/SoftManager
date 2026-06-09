<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Refresh, Plus, Edit, Check, Close, Delete } from '@element-plus/icons-vue'
import { adminApi } from '../api'
import PageHeader from '../../../shared/components/common/PageHeader.vue'
import { filterRooms } from '../../../features/admin/adminFilters'
import { validateRoomForm } from '../../../features/admin/formValidation'
import { useAuthStore } from '../../auth/store'
import type { RoomFormPayload, RoomItem } from '../../../shared/types/api'

const auth = useAuthStore()
const rooms = ref<RoomItem[]>([])
const form = ref<RoomFormPayload>({
  name: '教学楼 C301',
  campus: '主校区',
  building: '教学楼C',
  roomNo: '301',
  openScope: 'ALL',
  ownerDepartmentId: undefined as number | undefined,
  status: 'ENABLED',
})
const editingId = ref<number | null>(null)
const loading = ref(false)
const dialogVisible = ref(false)
const filters = ref({
  keyword: '',
  campus: '',
  openScope: '',
  status: '',
})

const filteredRooms = computed(() => filterRooms(rooms.value, filters.value))

async function load() {
  loading.value = true
  try {
    rooms.value = await adminApi.listRooms(auth.token)
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '加载自习室列表失败')
  } finally {
    loading.value = false
  }
}

async function submit() {
  const errors = validateRoomForm(form.value)
  if (errors.length > 0) {
    ElMessage.error(errors[0])
    return
  }

  try {
    if (editingId.value) {
      await adminApi.updateRoom(auth.token, editingId.value, form.value)
      ElMessage.success('自习室已更新')
    } else {
      await adminApi.createRoom(auth.token, form.value)
      ElMessage.success('自习室已创建')
    }
    dialogVisible.value = false
    editingId.value = null
    resetForm()
    await load()
  } catch (err) {
    ElMessage.error(err instanceof Error ? err.message : '操作失败')
  }
}

async function changeStatus(room: RoomItem, status: string) {
  try {
    await ElMessageBox.confirm(`确定要将 ${room.name} 的状态改为 ${status} 吗？`, '确认操作', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    })

    await adminApi.updateRoomStatus(auth.token, room.id, { status })
    ElMessage.success(`自习室 ${room.name} 状态已更新`)
    await load()
  } catch (err) {
    if (err !== 'cancel') {
      ElMessage.error(err instanceof Error ? err.message : '更新状态失败')
    }
  }
}

function edit(room: RoomItem) {
  editingId.value = room.id
  form.value = {
    name: room.name,
    campus: room.campus,
    building: room.building,
    roomNo: room.roomNo,
    openScope: room.openScope,
    ownerDepartmentId: room.ownerDepartmentId,
    status: room.status,
  }
  dialogVisible.value = true
}

function openCreateDialog() {
  editingId.value = null
  resetForm()
  dialogVisible.value = true
}

function resetForm() {
  form.value = {
    name: '教学楼 C301',
    campus: '主校区',
    building: '教学楼C',
    roomNo: '301',
    openScope: 'ALL',
    ownerDepartmentId: undefined,
    status: 'ENABLED',
  }
}

const campusOptions = computed(() => [...new Set(rooms.value.map((room) => room.campus))])

function getStatusType(status: string) {
  const map: Record<string, 'success' | 'warning' | 'danger' | 'info'> = {
    'ENABLED': 'success',
    'DISABLED': 'warning',
    'RETIRED': 'info'
  }
  return map[status] || 'info'
}

function getStatusText(status: string) {
  const map: Record<string, string> = {
    'ENABLED': '启用',
    'DISABLED': '停用',
    'RETIRED': '注销'
  }
  return map[status] || status
}

onMounted(load)
</script>

<template>
  <div class="page">
    <PageHeader title="自习室管理" description="新增和编辑自习室基础信息。">
      <el-button type="primary" :icon="Plus" @click="openCreateDialog">新增自习室</el-button>
      <el-button :icon="Refresh" @click="load">刷新</el-button>
    </PageHeader>

    <el-card shadow="never">
      <div class="admin-toolbar">
        <el-input v-model="filters.keyword" placeholder="搜索名称 / 校区 / 楼栋 / 房间号 / ID" clearable />
        <el-select v-model="filters.campus" placeholder="校区" clearable>
          <el-option v-for="campus in campusOptions" :key="campus" :label="campus" :value="campus" />
        </el-select>
        <el-select v-model="filters.openScope" placeholder="开放范围" clearable>
          <el-option label="全部开放" value="ALL" />
          <el-option label="院系限制" value="DEPARTMENT" />
        </el-select>
        <el-select v-model="filters.status" placeholder="状态" clearable>
          <el-option label="启用" value="ENABLED" />
          <el-option label="停用" value="DISABLED" />
          <el-option label="注销" value="RETIRED" />
        </el-select>
      </div>

      <el-table
        v-loading="loading"
        :data="filteredRooms"
        stripe
   style="width: 100%"
      >
        <el-table-column prop="id" label="ID" width="80" />
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="campus" label="校区" width="120" />
        <el-table-column prop="building" label="楼栋" width="120" />
        <el-table-column prop="roomNo" label="房间号" width="100" />
        <el-table-column prop="openScope" label="开放范围" width="120">
          <template #default="{ row }">
            <el-tag size="small" :type="row.openScope === 'ALL' ? 'success' : 'warning'">
              {{ row.openScope === 'ALL' ? '全部' : '院系' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="280" fixed="right">
          <template #default="{ row }">
            <el-button-group>
              <el-button type="primary" size="small" :icon="Edit" @click="edit(row)">
                编辑
              </el-button>
              <el-button
                v-if="row.status !== 'ENABLED'"
                type="success"
                size="small"
                :icon="Check"
                @click="changeStatus(row, 'ENABLED')"
              >
                启用
              </el-button>
              <el-button
                v-if="row.status === 'ENABLED'"
                type="warning"
                size="small"
                :icon="Close"
                @click="changeStatus(row, 'DISABLED')"
              >
                停用
              </el-button>
              <el-button
                type="info"
                size="small"
                :icon="Delete"
                @click="changeStatus(row, 'RETIRED')"
              >
                注销
              </el-button>
            </el-button-group>
          </template>
        </el-table-column>

        <template #empty>
          <el-empty description="当前还没有自习室记录" :image-size="120">
            <el-button type="primary" @click="openCreateDialog">立即创建</el-button>
          </el-empty>
        </template>
      </el-table>
    </el-card>

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="editingId ? '编辑自习室' : '新增自习室'"
      width="600px"
    >
      <el-form :model="form" label-width="100px">
        <el-form-item label="名称" required>
          <el-input v-model="form.name" placeholder="请输入自习室名称" />
        </el-form-item>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="校区" required>
              <el-input v-model="form.campus" placeholder="主校区" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="楼栋" required>
              <el-input v-model="form.building" placeholder="教学楼C" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-row :gutter="20">
          <el-col :span="12">
            <el-form-item label="房间号" required>
              <el-input v-model="form.roomNo" placeholder="301" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="开放范围" required>
              <el-select v-model="form.openScope" style="width: 100%;">
                <el-option label="全部开放" value="ALL" />
                <el-option label="院系限制" value="DEPARTMENT" />
              </el-select>
            </el-form-item>
          </el-col>
        </el-row>

        <el-form-item label="院系 ID" v-if="form.openScope === 'DEPARTMENT'">
          <el-input-number
            v-model="form.ownerDepartmentId"
            :min="1"
            placeholder="请输入院系ID"
            style="width: 100%;"
          />
        </el-form-item>

        <el-form-item label="状态" required>
          <el-radio-group v-model="form.status">
            <el-radio value="ENABLED">启用</el-radio>
            <el-radio value="DISABLED">停用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="submit">
          {{ editingId ? '更新' : '创建' }}
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.admin-toolbar {
  display: grid;
  grid-template-columns: minmax(240px, 2fr) repeat(3, minmax(140px, 1fr)) auto;
  gap: 12px;
  margin-bottom: 16px;
}

@media (max-width: 960px) {
  .admin-toolbar {
    grid-template-columns: 1fr;
  }
}
</style>
