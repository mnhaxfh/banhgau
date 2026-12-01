import { expect, test } from '@playwright/test'

test('privacy and terms are readable without a hosted account', async ({ page }) => {
  await page.route('**/api/config', route => route.fulfill({
    json: { cloud: true, supabase_url: 'https://banhgau.example', publishable_key: 'test-publishable-key' },
  }))

  await page.goto('/')
  await expect(page.getByRole('button', { name: 'Đăng nhập bằng Google' })).toBeVisible()
  await page.getByRole('link', { name: 'Quyền riêng tư', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Quyền riêng tư', exact: true })).toBeVisible()

  await page.goto('/dieu-khoan')
  await expect(page.getByRole('heading', { name: 'Điều khoản sử dụng', exact: true })).toBeVisible()
  await page.getByRole('link', { name: 'Về trang Bánh Gấu' }).click()
  await expect(page.getByRole('button', { name: 'Đăng nhập bằng Google' })).toBeVisible()
})
