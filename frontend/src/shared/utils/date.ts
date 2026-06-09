function pad(value: number): string {
  return String(value).padStart(2, '0')
}

export function addDays(date: Date, days: number): Date {
  const next = new Date(date)
  next.setDate(next.getDate() + days)
  return next
}

export function formatDateInput(date: Date): string {
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`
}

export function formatDateTimeLocalInput(date: Date): string {
  return `${formatDateInput(date)}T${pad(date.getHours())}:${pad(date.getMinutes())}`
}
