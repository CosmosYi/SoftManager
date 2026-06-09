import { existsSync, readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, relative, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

const srcDir = dirname(fileURLToPath(import.meta.url))

function codeFiles(root: string): string[] {
  return readdirSync(root).flatMap((entry) => {
    const path = resolve(root, entry)
    if (statSync(path).isDirectory()) {
      return codeFiles(path)
    }
    return /\.(ts|vue)$/.test(path) ? [path] : []
  })
}

function resolveImport(importer: string, specifier: string): string {
  const base = resolve(dirname(importer), specifier)
  const candidates = [base, `${base}.ts`, `${base}.vue`, resolve(base, 'index.ts')]
  return candidates.find((candidate) => existsSync(candidate)) ?? base
}

describe('frontend architecture layout', () => {
  it('organizes app code into app modules and shared layers', () => {
    const expectedPaths = [
      'app/main.ts',
      'app/App.vue',
      'app/router/index.ts',
      'app/navigation/index.ts',
      'app/layout/AppShell.vue',
      'app/layout/MobileNav.vue',
      'modules/auth/api.ts',
      'modules/auth/pages/LoginPage.vue',
      'modules/student/api.ts',
      'modules/student/pages/StudentDashboardPage.vue',
      'modules/admin/api.ts',
      'modules/admin/pages/AdminRoomsPage.vue',
      'modules/assistant/api.ts',
      'shared/api/http.ts',
      'shared/api/system.ts',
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

  it('does not keep legacy compatibility directories', () => {
    const unexpectedPaths = [
      'api',
      'api.ts',
      'components',
      'composables',
      'stores',
      'types',
      'views',
      'App.vue',
      'main.ts',
      'navigation.ts',
      'router.ts',
    ]

    const existingPaths = unexpectedPaths.filter((path) => existsSync(resolve(srcDir, path)))

    expect(existingPaths).toEqual([])
  })

  it('keeps modules shared and features off legacy compatibility imports', () => {
    const scannedRoots = ['modules', 'shared', 'features'].map((path) => resolve(srcDir, path))
    const legacyTargets = [
      resolve(srcDir, 'api.ts'),
      resolve(srcDir, 'api'),
      resolve(srcDir, 'stores'),
      resolve(srcDir, 'types'),
    ]

    const violations = scannedRoots.flatMap((root) =>
      codeFiles(root).flatMap((file) => {
        const content = readFileSync(file, 'utf8')
        const imports = [...content.matchAll(/from ['"]([^'"]+)['"]/g)]
        return imports
          .filter((match) => match[1].startsWith('.'))
          .map((match) => resolveImport(file, match[1]))
          .filter((target) =>
            legacyTargets.some((legacyTarget) => target === legacyTarget || target.startsWith(`${legacyTarget}/`)),
          )
          .map((target) => `${relative(srcDir, file)} -> ${relative(srcDir, target)}`)
      }),
    )

    expect(violations).toEqual([])
  })

  it('keeps shared and features independent from app and module layers', () => {
    const scannedRoots = ['shared', 'features'].map((path) => resolve(srcDir, path)).filter(existsSync)
    const forbiddenTargets = [resolve(srcDir, 'app'), resolve(srcDir, 'modules')]

    const violations = scannedRoots.flatMap((root) =>
      codeFiles(root).flatMap((file) => {
        const content = readFileSync(file, 'utf8')
        const imports = [...content.matchAll(/from ['"]([^'"]+)['"]/g)]
        return imports
          .filter((match) => match[1].startsWith('.'))
          .map((match) => resolveImport(file, match[1]))
          .filter((target) => forbiddenTargets.some((forbidden) => target.startsWith(`${forbidden}/`)))
          .map((target) => `${relative(srcDir, file)} -> ${relative(srcDir, target)}`)
      }),
    )

    expect(violations).toEqual([])
  })
})
