export type ParameterFieldKind = 'number' | 'boolean' | 'text'

export type ParameterFieldMeta = {
  key: string
  label: string
  description: string
  group: string
  kind: ParameterFieldKind
}

export type ParameterGroup = {
  key: string
  title: string
  fields: ParameterFieldMeta[]
}

const catalog: ParameterFieldMeta[] = [
  {
    key: 'max_reservation_hours',
    label: '最大预约时长',
    description: '限制单次预约允许的最大小时数。',
    group: 'reservation',
    kind: 'number',
  },
  {
    key: 'remind_before_minutes',
    label: '预约前提醒',
    description: '距离预约开始前多少分钟生成提醒通知。',
    group: 'notification',
    kind: 'number',
  },
  {
    key: 'late_remind_minutes',
    label: '迟到提醒',
    description: '预约开始后多少分钟仍未签到时生成迟到提醒。',
    group: 'notification',
    kind: 'number',
  },
  {
    key: 'auto_cancel_minutes',
    label: '自动取消窗口',
    description: '预约开始后多少分钟未签到则自动取消并记违约。',
    group: 'attendance',
    kind: 'number',
  },
  {
    key: 'agent_auto_reserve_enabled',
    label: '启用 Agent 自动预约',
    description: '控制 Agent 自动预约能力是否开放。',
    group: 'agent',
    kind: 'boolean',
  },
  {
    key: 'agent_auto_reserve_auto_confirm_enabled',
    label: '允许自动确认下单',
    description: '满足条件时，Agent 是否允许直接下单而不再等待确认。',
    group: 'agent',
    kind: 'boolean',
  },
]

const groupTitles: Record<string, string> = {
  reservation: '预约规则',
  notification: '通知提醒',
  attendance: '签到与违约',
  agent: 'Agent 功能',
  misc: '其他参数',
}

export function getParameterMeta(key: string): ParameterFieldMeta {
  return (
    catalog.find((item) => item.key === key) ?? {
      key,
      label: key,
      description: '未登记到参数目录中的扩展参数。',
      group: 'misc',
      kind: 'text',
    }
  )
}

export function groupParameterEntries(parameters: Record<string, string>): ParameterGroup[] {
  const grouped = new Map<string, ParameterFieldMeta[]>()

  Object.keys(parameters)
    .sort()
    .forEach((key) => {
      const meta = getParameterMeta(key)
      const current = grouped.get(meta.group) ?? []
      current.push(meta)
      grouped.set(meta.group, current)
    })

  return Array.from(grouped.entries()).map(([key, fields]) => ({
    key,
    title: groupTitles[key] ?? key,
    fields,
  }))
}

export function isBooleanParameter(meta: ParameterFieldMeta): boolean {
  return meta.kind === 'boolean'
}
