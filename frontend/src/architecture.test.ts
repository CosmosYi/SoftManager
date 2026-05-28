import { existsSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

const srcDir = dirname(fileURLToPath(import.meta.url))

describe('frontend architecture layout', () => {
  it('organizes app code into app modules and shared layers', () => {
    const expectedPaths = [
      'app/main.ts',
      'app/App.vue',
      'app/router/index.ts',
      'app/navigation/index.ts',
      'modules/auth/api.ts',
      'modules/auth/pages/LoginPage.vue',
      'modules/student/api.ts',
      'modules/student/pages/StudentDashboardPage.vue',
      'modules/admin/api.ts',
      'modules/admin/pages/AdminRoomsPage.vue',
      'modules/assistant/api.ts',
      'shared/api/http.ts',
      'shared/components/layout/AppShell.vue',
      'shared/components/layout/MobileNav.vue',
      'shared/components/common/PageHeader.vue',
      'shared/components/common/FeedbackBanner.vue',
      'shared/components/seat/SeatMap.vue',
      'shared/components/stats/StatsDashboard.vue',
      'shared/composables/useSystemClock.ts',
      'shared/types/api.ts',
    ]

    const missingPaths = expectedPaths.filter((path) => !existsSync(resolve(srcDir, path)))

    expect(missingPaths).toEqual([])
  })
})
