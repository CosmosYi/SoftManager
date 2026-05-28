import { describe, expect, it } from 'vitest'

import { validateRoomForm, validateUserCreateForm } from './formValidation'

describe('admin form validation', () => {
  it('rejects unsafe room content and oversize names', () => {
    expect(
      validateRoomForm({
        name: '<script>alert(1)</script>',
        campus: '主校区',
        building: '教学楼A',
        roomNo: '101',
        openScope: 'ALL',
        status: 'ENABLED',
        openStart: '07:00',
        openEnd: '22:00',
      }),
    ).toContain('名称包含不安全内容')

    expect(
      validateRoomForm({
        name: 'A'.repeat(129),
        campus: '主校区',
        building: '教学楼A',
        roomNo: '101',
        openScope: 'ALL',
        status: 'ENABLED',
        openStart: '07:00',
        openEnd: '22:00',
      }),
    ).toContain('名称长度不能超过 128')
  })

  it('rejects weak user form input', () => {
    expect(
      validateUserCreateForm({
        username: 'ab',
        password: '123',
        departmentId: 1,
        roles: [],
        realName: '',
        userType: 'STUDENT',
        status: 'ENABLED',
      }),
    ).toEqual(['用户名长度不能少于 3', '初始密码长度不能少于 6 位', '姓名不能为空', '至少指定一个角色'])
  })
})
