<script setup lang="ts">
import { computed } from 'vue'
import { use } from 'echarts/core'
import { CircleCheck, OfficeBuilding, User, TrendCharts, WarningFilled } from '@element-plus/icons-vue'
import { CanvasRenderer } from 'echarts/renderers'
import { PieChart, BarChart, LineChart } from 'echarts/charts'
import {
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent
} from 'echarts/components'
import VChart from 'vue-echarts'

use([
  CanvasRenderer,
  PieChart,
  BarChart,
  LineChart,
  TitleComponent,
  TooltipComponent,
  LegendComponent,
  GridComponent
])

interface StatsData {
  totalSeats: number
  occupiedSeats: number
  availableSeats: number
  reservationRate: number
  signInRate: number
  violationRate: number
  dailyReservations: Array<{ date: string; count: number }>
  roomUsage: Array<{ name: string; value: number }>
}

const props = defineProps<{
  data: StatsData
}>()

const seatUsageOption = computed(() => ({
  title: {
    text: '座位使用率',
    left: 'center',
    textStyle: { fontSize: 16, fontWeight: 600 }
  },
  tooltip: {
    trigger: 'item',
    formatter: '{b}: {c} ({d}%)'
  },
  legend: {
    bottom: '5%',
    left: 'center'
  },
  series: [
    {
      type: 'pie',
      radius: ['40%', '70%'],
      avoidLabelOverlap: false,
      itemStyle: {
        borderRadius: 10,
        borderColor: '#fff',
        borderWidth: 2
      },
      label: {
        show: false,
        position: 'center'
      },
      emphasis: {
        label: {
          show: true,
          fontSize: 20,
          fontWeight: 'bold'
        }
      },
      data: [
        { value: props.data.occupiedSeats, name: '使用中', itemStyle: { color: '#3b82f6' } },
        { value: props.data.availableSeats, name: '空闲', itemStyle: { color: '#10b981' } }
      ]
    }
  ]
}))

const reservationTrendOption = computed(() => ({
  title: {
    text: '预约趋势',
    left: 'center',
    textStyle: { fontSize: 16, fontWeight: 600 }
  },
  tooltip: {
    trigger: 'axis'
  },
  xAxis: {
    type: 'category',
    data: props.data.dailyReservations.map(d => d.date),
    axisLabel: {
      rotate: 45
    }
  },
  yAxis: {
    type: 'value',
    name: '预约数量'
  },
  series: [
    {
      data: props.data.dailyReservations.map(d => d.count),
      type: 'line',
      smooth: true,
      areaStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: 'rgba(59, 130, 246, 0.3)' },
            { offset: 1, color: 'rgba(59, 130, 246, 0.05)' }
          ]
        }
      },
      itemStyle: { color: '#3b82f6' }
    }
  ],
  grid: {
    left: '3%',
    right: '4%',
    bottom: '15%',
    containLabel: true
  }
}))

const roomUsageOption = computed(() => ({
  title: {
    text: '自习室使用情况',
    left: 'center',
    textStyle: { fontSize: 16, fontWeight: 600 }
  },
  tooltip: {
    trigger: 'axis',
    axisPointer: {
      type: 'shadow'
    }
  },
  xAxis: {
    type: 'category',
    data: props.data.roomUsage.map(r => r.name),
    axisLabel: {
      rotate: 45
    }
  },
  yAxis: {
    type: 'value',
    name: '预约次数'
  },
  series: [
    {
      data: props.data.roomUsage.map(r => r.value),
      type: 'bar',
      itemStyle: {
        color: {
          type: 'linear',
          x: 0,
          y: 0,
          x2: 0,
          y2: 1,
          colorStops: [
            { offset: 0, color: '#3b82f6' },
            { offset: 1, color: '#60a5fa' }
          ]
        },
        borderRadius: [8, 8, 0, 0]
      }
    }
  ],
  grid: {
    left: '3%',
    right: '4%',
    bottom: '15%',
    containLabel: true
  }
}))
</script>

<template>
  <div class="stats-dashboard">
    <el-row :gutter="20">
      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <el-statistic title="总座位数" :value="data.totalSeats">
            <template #prefix>
              <el-icon color="#3b82f6"><OfficeBuilding /></el-icon>
            </template>
          </el-statistic>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <el-statistic title="使用中" :value="data.occupiedSeats">
            <template #prefix>
              <el-icon color="#f59e0b"><User /></el-icon>
            </template>
          </el-statistic>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <el-statistic title="预约率" :value="data.reservationRate" suffix="%">
            <template #prefix>
              <el-icon color="#10b981"><TrendCharts /></el-icon>
            </template>
          </el-statistic>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <el-statistic title="违约率" :value="data.violationRate" suffix="%">
            <template #prefix>
              <el-icon color="#ef4444"><WarningFilled /></el-icon>
            </template>
          </el-statistic>
        </el-card>
      </el-col>

      <el-col :xs="24" :sm="12" :md="6">
        <el-card shadow="hover" class="stat-card">
          <el-statistic title="签到率" :value="data.signInRate" suffix="%">
            <template #prefix>
              <el-icon color="#0ea5e9"><CircleCheck /></el-icon>
            </template>
          </el-statistic>
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :xs="24" :md="12">
        <el-card shadow="never">
          <v-chart class="chart" :option="seatUsageOption" autoresize />
        </el-card>
      </el-col>

      <el-col :xs="24" :md="12">
        <el-card shadow="never">
          <v-chart class="chart" :option="reservationTrendOption" autoresize />
        </el-card>
      </el-col>
    </el-row>

    <el-row :gutter="20" style="margin-top: 20px;">
      <el-col :span="24">
        <el-card shadow="never">
          <v-chart class="chart-large" :option="roomUsageOption" autoresize />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<style scoped>
.stats-dashboard {
  padding: 0;
}

.stat-card {
  transition: all 0.3s ease;
}

.stat-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 12px 24px rgba(0, 0, 0, 0.1);
}

.chart {
  height: 350px;
  width: 100%;
}

.chart-large {
  height: 400px;
  width: 100%;
}
</style>
