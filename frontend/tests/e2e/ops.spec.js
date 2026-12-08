import { test, expect } from '@playwright/test'

if (!/localhost|127\.0\.0\.1/.test(process.env.OPS_URL || 'http://localhost:8000')) throw new Error('e2e tests run against the local dev bench only')

async function signIn(page, next = '/ops') {
  await page.goto('/login?redirect-to=' + encodeURIComponent(next))
  await page.fill('#login_email', 'raine@example.com')
  await page.fill('#login_password', 'dev-password-1')
  await page.getByRole('button', { name: 'Continue' }).click()
  await page.waitForURL('**' + next + '**')
}

test('signing in at /ops lands on the home page with the jobs and the Monday check', async ({ page }) => {
  await signIn(page)
  await expect(page.getByRole('heading', { name: 'Wombshine operations' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'We packed boxes' })).toBeVisible()
  await expect(page.getByText('Ready to sell')).toBeVisible()
  await expect(page.getByTestId('to-erpnext')).toHaveAttribute('href', '/desk')
})

test('pack a mixed box on a phone, see the pick list, then print its label', async ({ page, context }) => {
  await signIn(page, '/ops/pack')
  await expect(page.getByText('Pick list')).toBeVisible()
  await page.getByRole('button', { name: '6 Rosemary Tide' }).click()
  await expect(page.getByText('Six truffles, 1 card a box.')).toBeVisible()
  await page.getByRole('button', { name: /We packed 1 box/ }).click()
  await expect(page.getByTestId('done')).toBeVisible()
  await expect(page.getByText('Packed 1 boxes')).toBeVisible()
  const [labels] = await Promise.all([context.waitForEvent('page'), page.getByRole('link', { name: 'Print labels' }).click()])
  await labels.waitForLoadState()
  await expect(labels.locator('.label')).toHaveCount(1)
  await expect(labels.locator('.label .name')).toHaveText('Period Care Package')
})

test('a box with the wrong number of truffles cannot be recorded', async ({ page }) => {
  await signIn(page, '/ops/pack')
  await page.getByRole('button', { name: 'More Rosemary Tide Truffle' }).click()
  await expect(page.getByRole('button', { name: /We packed/ })).toBeDisabled()
})

test('after posting, then undo from Recent', async ({ page }) => {
  await signIn(page, '/ops/posted')
  await page.getByRole('button', { name: 'More Period Care Package' }).click()
  await page.getByRole('button', { name: 'Record what was posted' }).click()
  await expect(page.getByTestId('done')).toBeVisible()
  await page.goto('/ops/recent')
  page.once('dialog', (d) => d.accept())
  await page.getByRole('button', { name: 'Undo' }).first().click()
  await expect(page.getByText('undone').first()).toBeVisible()
})

test('the ERPNext desk offers the ops app in its app switcher, one click away', async ({ page }) => {
  await signIn(page, '/desk')
  await expect(page.getByText('Operations', { exact: true }).first()).toBeVisible()
})
