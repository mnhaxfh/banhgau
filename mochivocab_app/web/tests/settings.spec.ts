import { expect, test } from '@playwright/test'

test('all five review stages support minutes, hours and days', async ({ page, request }) => {
  const settings = await request.get('/api/settings')
  const original = await settings.json()
  await page.setViewportSize({ width: 360, height: 780 })
  await page.goto('/cai-dat')

  try {
    const firstValues = [1, 1, 2, 4, 5]
    const firstUnits = ['day', 'minute', 'hour', 'day', 'minute']
    for (let stage = 1; stage <= 5; stage++) {
      const selector = page.getByRole('combobox', { name: `Đơn vị Mốc ${stage}`, exact: true })
      await expect(selector.locator('option')).toHaveText(['phút', 'giờ', 'ngày'])
      await selector.selectOption(firstUnits[stage - 1])
      const value = page.getByRole('spinbutton', { name: new RegExp(`^Mốc ${stage} ·`) })
      if (stage === 2) await expect(value).toHaveValue('1')
      await value.fill(String(firstValues[stage - 1]))
    }
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360)

    const stageTwo = page.getByRole('spinbutton', { name: /^Mốc 2 ·/ })
    for (const invalid of ['0', '1.5', '43201']) {
      await stageTwo.fill(invalid)
      expect(await stageTwo.evaluate(element => (element as HTMLInputElement).validity.valid)).toBe(false)
    }
    await stageTwo.fill('1')
    await page.getByRole('button', { name: 'Lưu cài đặt' }).click()
    await expect(page.getByText('Đã lưu cài đặt.')).toBeVisible()
    await page.reload()
    for (let stage = 1; stage <= 5; stage++) {
      await expect(page.getByRole('combobox', { name: `Đơn vị Mốc ${stage}`, exact: true })).toHaveValue(firstUnits[stage - 1])
      await expect(page.getByRole('spinbutton', { name: new RegExp(`^Mốc ${stage} ·`) })).toHaveValue(String(firstValues[stage - 1]))
    }
  } finally {
    expect((await request.put('/api/settings', { data: original })).ok()).toBe(true)
  }
})
