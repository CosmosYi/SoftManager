export const MAX_ADVANCE_RESERVATION_DAYS = 1

function localDateOnly(date: Date) {
  return new Date(date.getFullYear(), date.getMonth(), date.getDate())
}

function formatLocalDate(date: Date) {
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${year}-${month}-${day}`
}

export function todayString(now = new Date()) {
  return formatLocalDate(now)
}

export function maxReservationDateString(now = new Date()) {
  const maxDate = localDateOnly(now)
  maxDate.setDate(maxDate.getDate() + MAX_ADVANCE_RESERVATION_DAYS)
  return formatLocalDate(maxDate)
}

export function isReservationDateDisabled(candidate: Date, now = new Date()) {
  const candidateDate = localDateOnly(candidate).getTime()
  const minDate = localDateOnly(now).getTime()
  const maxDate = localDateOnly(now)
  maxDate.setDate(maxDate.getDate() + MAX_ADVANCE_RESERVATION_DAYS)
  return candidateDate < minDate || candidateDate > maxDate.getTime()
}
